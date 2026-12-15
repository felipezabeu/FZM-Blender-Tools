"""Prepare for Viewer: opt-in draft settings only; never modifies the model or publishes."""
import bpy, json, re, tempfile, zipfile
from bpy.props import StringProperty, BoolProperty, CollectionProperty, PointerProperty, EnumProperty
from bpy_extras.io_utils import ExportHelper
from pathlib import Path

from .. import paint_favorites
from . import viewer_trim, viewer_doors

def layouts(layer):
    found = {}
    def visit(node):
        if re.fullmatch(r'Layout\s+[\w-]+', node.name, re.I):
            found[node.name] = node
        for child in node.children: visit(child)
    visit(layer.layer_collection)
    return found

def finishes(scene):
    # Project materials, including linked databases; do not invent choices.
    names = {re.sub(r'\.\d{3}$','',m.name).casefold() for m in bpy.data.materials if m.users}
    out = []
    if any(('chrome' in n or 'cromado' in n) and 'black' not in n and 'brushed' not in n for n in names):
        out.append(('chrome','Chrome'))
    if any('brushed gold' in n for n in names):
        out.append(('brushed-gold','Brushed Gold'))
    if any('matte black' in n or 'preto fosco' in n for n in names):
        out.append(('matte-black','Matte Black'))
    return out

def semantic(name):
    return re.sub(r'[^a-z0-9]+','-',name.lower()).strip('-')

class FZM_PG_viewer_layout(bpy.types.PropertyGroup):
    name: StringProperty()
    exposed: BoolProperty(name="Include")
class FZM_PG_viewer_model_colour(bpy.types.PropertyGroup):
    name: StringProperty()
    hex_value: StringProperty()
    exposed: BoolProperty(name="Include")


class FZM_PG_viewer_prefs(bpy.types.PropertyGroup):
    layouts: CollectionProperty(type=FZM_PG_viewer_layout)
    primary: StringProperty(name="Default layout")
    chrome: BoolProperty(name="Chrome")
    gold: BoolProperty(name="Brushed Gold")
    black: BoolProperty(name="Matte Black")
    shower_target: PointerProperty(name="Shower object",type=bpy.types.Object,poll=lambda self,obj: bool(_shower_control(obj)))
    shower_round: BoolProperty(name="Round / Redondo")
    shower_square: BoolProperty(name="Square / Quadrado")
    fixture_scope: EnumProperty(name="Apply to", items=[
        ('SUPPORTED', 'All compatible fixtures', 'Only supported metallic material slots'),
        ('SELECTED', 'Only chosen objects', 'Capture specific objects selected in the model'),
    ], default='SUPPORTED')
    targets_json: StringProperty(options={'HIDDEN'})
    baseboard_style: BoolProperty(name="Allow baseboard style changes")
    door_style: BoolProperty(name="Allow door style changes")
    casing_style: BoolProperty(name="Allow casing style changes")
    model_colours: CollectionProperty(type=FZM_PG_viewer_model_colour)
    wall_enabled: BoolProperty(name="Approve wall colours")
    wall_hex: StringProperty(name="Custom colours",description="Separate #RRGGBB or Name=#RRGGBB entries with commas")


for _key, _code, _name, _hex in paint_favorites.FAVORITES:
    FZM_PG_viewer_prefs.__annotations__['wall_bm_' + _key] = BoolProperty(
        name=_name, description=f'{_code} · digital reference {_hex}', default=False,
    )


def collect_model_colours(context):
    """Read active paint slots on visible surfaces, not every stored datablock."""
    favorite_hex={h for _,_,_,h in paint_favorites.FAVORITES}
    dep=context.evaluated_depsgraph_get()
    found={}
    for obj in context.view_layer.objects:
        if obj.type!='MESH' or not obj.visible_get(view_layer=context.view_layer):
            continue
        # Paint assigned by the Builder is tagged, including room-face overrides.
        for slot in obj.evaluated_get(dep).material_slots:
            material=slot.material
            if not material: continue
            values=material.get('fzm_paint_srgb')
            if values and len(values)==3:
                h='#'+''.join(f'{min(255,max(0,round(i*255))):02X}' for i in values)
            elif (match:=re.match(r'^FZM Paint (#[0-9A-Fa-f]{6})(?:\.\d+)?$',material.name)):
                h=match[1].upper()
            else:
                continue
            tag=material.get('fzm_paint_code')
            name=material.get('fzm_paint_name')
            if h not in favorite_hex:
                found.setdefault(h,' · '.join(v for v in (name,tag) if v) if name else h)
    return found


def refresh_model_colours(context, props):
    old={v.hex_value:v.exposed for v in props.model_colours}
    props.model_colours.clear()
    for h,label in sorted(collect_model_colours(context).items()):
        row=props.model_colours.add()
        row.name=label
        row.hex_value=h
        row.exposed=old.get(h,False)


def wall_choices(p):
    options = {row['hex']: row for key, *_ in paint_favorites.FAVORITES
               if getattr(p, 'wall_bm_' + key)
               for row in (paint_favorites.choice(key),)}
    for row in p.model_colours:
        if row.exposed and re.fullmatch(r'#[A-F0-9]{6}',row.hex_value):
            options.setdefault(row.hex_value,{'id':'wall-'+row.hex_value[1:].lower(),
                                             'label':row.name,'hex':row.hex_value})
    for raw in p.wall_hex.split(','):
        item = raw.strip()
        if not item:
            continue
        label, sep, value = item.rpartition('=')
        value = value.strip().upper()
        label = label.strip() if sep else value
        if not re.fullmatch(r'#[A-F0-9]{6}', value) or not label or len(label) > 80:
            raise ValueError('Enter custom colours as #RRGGBB or Name=#RRGGBB, separated by commas')
        options.setdefault(value, {'id':'wall-'+value[1:].lower(), 'label':label, 'hex':value})
    if not options:
        raise ValueError('Select at least one wall colour or enter a custom HEX')
    if len(options) > 24:
        raise ValueError('Choose up to 24 wall colours per project')
    return list(options.values())


def draft(context):
    p=context.scene.fzm_viewer_prefs
    available=layouts(context.view_layer)
    approved=[{'id':semantic(item.name),'label':item.name} for item in p.layouts if item.exposed and item.name in available]
    if not approved: raise ValueError('Select at least one layout')
    if p.primary not in {item['label'] for item in approved}: raise ValueError('Default layout must be included')
    switches={'chrome':p.chrome,'brushed-gold':p.gold,'matte-black':p.black}
    approved_finishes=[{'id':i,'label':n} for i,n in finishes(context.scene) if switches[i]]
    options={'finish':approved_finishes} if approved_finishes else {}
    if p.wall_enabled:
        options['wall-colour']=wall_choices(p)
    result={'schemaVersion':1,'status':'draft','defaultLayout':semantic(p.primary),'layouts':approved,'approved':options}
    if approved_finishes:
        scope={'scope':'compatible'}
        if p.fixture_scope=='SELECTED':
            chosen=[name for name in json.loads(p.targets_json or '[]') if name in context.scene.objects]
            if not chosen:
                raise ValueError('Choose at least one fixture object, or use All compatible fixtures')
            scope={'scope':'selected','objects':chosen}
        result['finishTargets']=scope
    style_groups=[{'category':c,'layouts':{}} for c,enabled in (
        ('baseboard-style',p.baseboard_style),('door-style',p.door_style),('casing-style',p.casing_style),
    ) if enabled]
    if style_groups:
        result['styleGroups']=style_groups
    if p.shower_round or p.shower_square:
        target=p.shower_target
        if not target or target.name not in context.scene.objects or not _shower_control(target):
            raise ValueError('Choose the New Life shower object to approve its models')
        requested={'round':p.shower_round,'square':p.shower_square}
        result['approved']['shower-model']=[{'id':k,'label':label} for k,label in SHOWER_CHOICES if requested[k]]
        result['geometryTargets']=[{'id':'shower','category':'shower-model','sourceObject':target.name,'layouts':{}}]
    return result

SHOWER_CHOICES=(('round','Redondo'),('square','Quadrado'))

def _shower_control(obj):
    if not obj or obj.type!='MESH' or obj.library or obj.override_library:
        return None
    try:
        key=json.loads(obj.get('Controles','{}'))['Modelo']
        values=json.loads(obj.get('Seletores','{}'))['Modelo']
    except (TypeError,ValueError,KeyError):
        return None
    if not isinstance(values,list) or len(values)!=2 or len(set(values))!=2 or not all(type(v) is int for v in values):
        return None
    for mod in obj.modifiers:
        if mod.type!='NODES' or not mod.node_group or not mod.node_group.name.startswith('Chuveiro New Life | Configuração'):
            continue
        if key not in mod: continue
        if any(n.bl_idname=='GeometryNodeMenuSwitch' and [x.name for x in n.enum_items]==['Redondo','Quadrado'] for n in mod.node_group.nodes):
            return mod,key,values
    return None

class FZM_OT_prepare_viewer(bpy.types.Operator):
    bl_idname="fzm.prepare_viewer"
    bl_label="Prepare for Viewer"
    bl_options={'REGISTER','UNDO'}
    def invoke(self, context, event):
        p=context.scene.fzm_viewer_prefs
        refresh_model_colours(context,p)
        known={item.name for item in p.layouts}
        for name in layouts(context.view_layer):
            if name not in known: p.layouts.add().name=name
        return context.window_manager.invoke_props_dialog(self,width=400)
    def draw(self,context):
        p=context.scene.fzm_viewer_prefs
        root=self.layout.column()
        root.label(text="Only checked layouts and finishes will be approved.")
        available=layouts(context.view_layer)
        for item in p.layouts:
            if item.name not in available: continue
            row=root.row()
            label=item.name+(" (hidden in Blender)" if available[item.name].exclude else "")
            row.prop(item,"exposed",text=label)
            op=row.operator("fzm.viewer_make_default",text="Default",depress=p.primary==item.name)
            op.layout_name=item.name
        options=finishes(context.scene)
        if options:
            box=root.box();box.label(text="Approved fixture finishes")
            for key,label in options: box.prop(p,{"chrome":"chrome","brushed-gold":"gold","matte-black":"black"}[key],text=label)
            box.prop(p,'fixture_scope')
            if p.fixture_scope=='SELECTED':
                picked=json.loads(p.targets_json or '[]')
                box.operator('fzm.viewer_capture_targets',text='Use selected objects',icon='RESTRICT_SELECT_OFF')
                box.label(text=f'{len(picked)} object(s) chosen')
                for name in picked[:4]:
                    box.label(text=name)
        if any(_shower_control(obj) for obj in context.scene.objects):
            shower=root.box()
            shower.label(text="Approved shower model options")
            shower.prop(p,'shower_target')
            shower.prop(p,'shower_round')
            shower.prop(p,'shower_square')
        root.prop(p,"wall_enabled")
        if p.wall_enabled:
            walls=root.box()
            walls.label(text='Benjamin Moore favorites')
            grid=walls.grid_flow(columns=2, even_columns=True, align=True)
            for key, code, name, _ in paint_favorites.FAVORITES:
                grid.prop(p, 'wall_bm_' + key, text=name)
            if p.model_colours:
                from_model=walls.column(align=True)
                from_model.label(text='Paint already used in the visible model')
                for item in p.model_colours:
                    from_model.prop(item,'exposed',text=item.name)
            walls.prop(p, 'wall_hex')
            walls.label(text='Example: #E6DED4, Warm Grey=#D7D4CE')
        style=root.box()
        style.label(text='Global style controls')
        style.prop(p,'baseboard_style')
        style.prop(p,'door_style')
        style.prop(p,'casing_style')
        self.layout.label(text="Save the scene to keep selections; export the draft separately.")
    def execute(self,context):
        try: draft(context)
        except ValueError as e: self.report({'ERROR'},str(e));return {'CANCELLED'}
        self.report({'INFO'},"Viewer draft saved in this scene; nothing was published")
        return {'FINISHED'}

class FZM_OT_viewer_make_default(bpy.types.Operator):
    bl_idname="fzm.viewer_make_default"
    bl_label="Set Viewer Default Layout"
    layout_name:StringProperty()
    def execute(self,context):
        p=context.scene.fzm_viewer_prefs
        for row in p.layouts:
            if row.name==self.layout_name and row.name in layouts(context.view_layer):
                row.exposed=True
                p.primary=row.name
                return {'FINISHED'}
        return {'CANCELLED'}

class FZM_OT_viewer_capture_targets(bpy.types.Operator):
    bl_idname="fzm.viewer_capture_targets"
    bl_label="Capture Selected Viewer Objects"
    bl_options={'UNDO'}
    def execute(self, context):
        names=sorted({o.name for o in context.selected_objects if o.type=='MESH' and not _helper(o)})
        if not names:
            self.report({'WARNING'},'Select the fixture objects in the viewport first')
            return {'CANCELLED'}
        context.scene.fzm_viewer_prefs.targets_json=json.dumps(names,ensure_ascii=False)
        self.report({'INFO'},f'Captured {len(names)} viewer object(s)')
        return {'FINISHED'}

class FZM_OT_export_viewer_draft(bpy.types.Operator,ExportHelper):
    bl_idname="fzm.export_viewer_draft"
    bl_label="Export Viewer Draft"
    filename_ext=".json"
    filter_glob: StringProperty(default="*.json",options={'HIDDEN'})
    def execute(self,context):
        try: data=draft(context)
        except ValueError as e:self.report({'ERROR'},str(e));return {'CANCELLED'}
        Path(self.filepath).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        return {'FINISHED'}

def _helper(obj):
    return (obj.type in {'LIGHT','CAMERA'} or bool(obj.get('IS_2D_ANNOTATION'))
            or bool(obj.get('IS_DETAIL_TEXT'))
            or obj.name in {'Door Text','Window Text','Door Swing Annotation'})

def _export_shower(context, base, data, layout_id):
    entry,=data['geometryTargets']
    obj=context.scene.objects[entry['sourceObject']]
    layer=context.view_layer
    if obj.name not in layer.objects or not obj.visible_get(view_layer=layer):
        return
    mod,socket,values=_shower_control(obj)
    previous=mod[socket]
    if previous not in values:
        raise ValueError('The chosen shower has no supported current model')
    active=layer.objects.active
    selected=[o for o in layer.objects if o.select_get(view_layer=layer)]
    output={'default':SHOWER_CHOICES[values.index(previous)][0],'options':[]}
    try:
        for other in selected: other.select_set(False,view_layer=layer)
        obj.select_set(True,view_layer=layer)
        layer.objects.active=obj
        approved={choice['id'] for choice in data['approved']['shower-model']}
        for (option,label),value in zip(SHOWER_CHOICES,values):
            if option not in approved:continue
            mod[socket]=value
            obj.update_tag()
            layer.update()
            relative=f'variants/shower/{layout_id}/{option}.glb'
            target=base/relative
            target.parent.mkdir(parents=True,exist_ok=True)
            status=bpy.ops.export_scene.gltf(filepath=str(target),export_format='GLB',
                use_selection=True,use_visible=True,export_apply=True,export_lights=False,export_cameras=False)
            if status!={'FINISHED'} or not target.is_file():
                raise RuntimeError('Could not export isolated shower: '+label)
            output['options'].append({'id':option,'label':label,'model':relative})
    finally:
        mod[socket]=previous
        obj.update_tag()
        obj.select_set(False,view_layer=layer)
        for other in selected: other.select_set(True,view_layer=layer)
        layer.objects.active=active
        layer.update()
    entry['layouts'][layout_id]=output

def export_package(context, destination):
    data=draft(context)
    layer=context.view_layer
    collections=layouts(layer)
    exclusions={name:node.exclude for name,node in collections.items()}
    with tempfile.TemporaryDirectory(prefix='fzm-viewer-') as tmp:
        base=Path(tmp)
        try:
            for item in data['layouts']:
                name=item['label']
                for candidate,node in collections.items():
                    node.exclude=(candidate!=name)
                layer.update()
                hidden=[(obj,obj.hide_get(view_layer=layer)) for obj in layer.objects if _helper(obj)]
                try:
                    for obj,_ in hidden: obj.hide_set(True,view_layer=layer)
                    layer.update()
                    item['model']='models/'+item['id']+'.glb'
                    target=base/item['model']
                    target.parent.mkdir(exist_ok=True)
                    status=bpy.ops.export_scene.gltf(filepath=str(target),export_format='GLB',
                        use_visible=True,export_apply=True,export_lights=False,export_cameras=False)
                    if status!={'FINISHED'} or not target.is_file():
                        raise RuntimeError('Could not export '+name)
                    if data.get('geometryTargets'):
                        _export_shower(context,base,data,item['id'])
                    for style in data.get('styleGroups',[]):
                        category=style['category']
                        adapter=viewer_doors if category=='door-style' else viewer_trim
                        result=adapter.export_group(context,base,category,item['id'])
                        if result['sourceObjects'] and result['options']:
                            style['layouts'][item['id']]=result
                finally:
                    for obj,was_hidden in hidden: obj.hide_set(was_hidden,view_layer=layer)
                    layer.update()
        finally:
            for name,was_excluded in exclusions.items(): collections[name].exclude=was_excluded
            layer.update()
        if data.get('geometryTargets') and not data['geometryTargets'][0]['layouts']:
            raise ValueError('The approved shower is hidden in every approved layout')
        for style in data.get('styleGroups',[]):
            if not style['layouts']:
                raise ValueError('No compatible '+style['category']+' objects in the approved layouts')
        (base/'project.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        with zipfile.ZipFile(destination,'w',compression=zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(base.rglob('*')):
                if path.is_file(): archive.write(path,path.relative_to(base).as_posix())
    return data

class FZM_OT_export_viewer_package(bpy.types.Operator,ExportHelper):
    bl_idname="fzm.export_viewer_package"
    bl_label="Export Viewer Package"
    filename_ext=".zip"
    filter_glob: StringProperty(default="*.zip",options={'HIDDEN'})
    def execute(self,context):
        try: export_package(context,self.filepath)
        except (ValueError,RuntimeError,OSError) as e:
            self.report({'ERROR'},str(e));return {'CANCELLED'}
        self.report({'INFO'},'Exported preview package; nothing was published')
        return {'FINISHED'}

def draw_buttons(panel, context):
    panel.layout.operator("fzm.prepare_viewer",icon='EXPORT')
    panel.layout.operator("fzm.export_viewer_package",icon='FILE')
CLS=(FZM_PG_viewer_layout,FZM_PG_viewer_model_colour,FZM_PG_viewer_prefs,FZM_OT_prepare_viewer,FZM_OT_viewer_make_default,FZM_OT_viewer_capture_targets,FZM_OT_export_viewer_draft,FZM_OT_export_viewer_package)
def register():
    for c in CLS: bpy.utils.register_class(c)
    bpy.types.Scene.fzm_viewer_prefs=PointerProperty(type=FZM_PG_viewer_prefs)
def unregister():
    del bpy.types.Scene.fzm_viewer_prefs
    for c in reversed(CLS): bpy.utils.unregister_class(c)
