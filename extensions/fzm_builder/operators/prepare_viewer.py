"""Prepare for Viewer: opt-in draft settings only; never modifies the model or publishes."""
import bpy, json, re, tempfile, zipfile
from bpy.props import StringProperty, BoolProperty, CollectionProperty, PointerProperty, EnumProperty
from bpy_extras.io_utils import ExportHelper
from pathlib import Path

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
    return out

def semantic(name):
    return re.sub(r'[^a-z0-9]+','-',name.lower()).strip('-')

class FZM_PG_viewer_layout(bpy.types.PropertyGroup):
    name: StringProperty()
    exposed: BoolProperty(name="Include")
class FZM_PG_viewer_prefs(bpy.types.PropertyGroup):
    layouts: CollectionProperty(type=FZM_PG_viewer_layout)
    primary: StringProperty(name="Default layout")
    chrome: BoolProperty(name="Chrome")
    gold: BoolProperty(name="Brushed Gold")
    fixture_scope: EnumProperty(name="Apply to", items=[
        ('SUPPORTED', 'All compatible fixtures', 'Only supported metallic material slots'),
        ('SELECTED', 'Only chosen objects', 'Capture specific objects selected in the model'),
    ], default='SUPPORTED')
    targets_json: StringProperty(options={'HIDDEN'})
    wall_enabled: BoolProperty(name="Approve wall colours")
    wall_hex: StringProperty(name="Colour hex codes",description="Comma-separated #RRGGBB values explicitly approved for walls")

def draft(context):
    p=context.scene.fzm_viewer_prefs
    available=layouts(context.view_layer)
    approved=[{'id':semantic(item.name),'label':item.name} for item in p.layouts if item.exposed and item.name in available]
    if not approved: raise ValueError('Select at least one layout')
    if p.primary not in {item['label'] for item in approved}: raise ValueError('Default layout must be included')
    switches={'chrome':p.chrome,'brushed-gold':p.gold}
    approved_finishes=[{'id':i,'label':n} for i,n in finishes(context.scene) if switches[i]]
    options={'finish':approved_finishes} if approved_finishes else {}
    if p.wall_enabled:
        values=[v.strip().upper() for v in p.wall_hex.split(',') if v.strip()]
        if not values or not all(re.fullmatch(r'#[A-F0-9]{6}',v) for v in values):
            raise ValueError('Enter approved wall colours as comma-separated #RRGGBB values')
        options['wall-colour']=[{'id':'wall-'+v[1:].lower(),'label':v,'hex':v} for v in dict.fromkeys(values)]
    result={'schemaVersion':1,'status':'draft','defaultLayout':semantic(p.primary),'layouts':approved,'approved':options}
    if approved_finishes:
        scope={'scope':'compatible'}
        if p.fixture_scope=='SELECTED':
            chosen=[name for name in json.loads(p.targets_json or '[]') if name in context.scene.objects]
            if not chosen:
                raise ValueError('Choose at least one fixture object, or use All compatible fixtures')
            scope={'scope':'selected','objects':chosen}
        result['finishTargets']=scope
    return result

class FZM_OT_prepare_viewer(bpy.types.Operator):
    bl_idname="fzm.prepare_viewer"
    bl_label="Prepare for Viewer"
    bl_options={'REGISTER','UNDO'}
    def invoke(self, context, event):
        p=context.scene.fzm_viewer_prefs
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
            for key,label in options: box.prop(p,"chrome" if key=="chrome" else "gold",text=label)
            box.prop(p,'fixture_scope')
            if p.fixture_scope=='SELECTED':
                picked=json.loads(p.targets_json or '[]')
                box.operator('fzm.viewer_capture_targets',text='Use selected objects',icon='RESTRICT_SELECT_OFF')
                box.label(text=f'{len(picked)} object(s) chosen')
                for name in picked[:4]:
                    box.label(text=name)
        root.prop(p,"wall_enabled")
        if p.wall_enabled: root.prop(p,"wall_hex")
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
                finally:
                    for obj,was_hidden in hidden: obj.hide_set(was_hidden,view_layer=layer)
                    layer.update()
        finally:
            for name,was_excluded in exclusions.items(): collections[name].exclude=was_excluded
            layer.update()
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
CLS=(FZM_PG_viewer_layout,FZM_PG_viewer_prefs,FZM_OT_prepare_viewer,FZM_OT_viewer_make_default,FZM_OT_viewer_capture_targets,FZM_OT_export_viewer_draft,FZM_OT_export_viewer_package)
def register():
    for c in CLS: bpy.utils.register_class(c)
    bpy.types.Scene.fzm_viewer_prefs=PointerProperty(type=FZM_PG_viewer_prefs)
def unregister():
    del bpy.types.Scene.fzm_viewer_prefs
    for c in reversed(CLS): bpy.utils.unregister_class(c)
