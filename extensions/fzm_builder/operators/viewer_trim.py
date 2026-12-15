"""Export existing Builder trim styles without editing the saved model."""
from pathlib import Path
import bpy
from . import finishes as f, trim_profiles

CATEGORIES={'baseboard-style','casing-style'}
STYLES=(('FLAT','flat','Flat'),('COLONIAL','colonial','Colonial'),('STEP_BEVEL','step-bevel','Step Bevel'))

def _targets(context, category):
    if category not in CATEGORIES: raise ValueError('Unknown trim category')
    tags=(f.CASING,) if category=='casing-style' else (f.BASEBOARD,f.WALL_BASEBOARD)
    return sorted((o for o in context.view_layer.objects if o.type=='MESH' and o.visible_get()
                   and any(o.get(tag) for tag in tags)),key=lambda o:o.name)

def _supported(o):
    return not (o.library or o.override_library) and bool(o.parent) and len({s.material for s in o.material_slots})<=1

def available(context, category):
    targets=_targets(context,category)
    return [{'id':i,'label':label} for _,i,label in STYLES] if targets and all(map(_supported,targets)) else []

def _profile_mesh(context,obj,category,profile):
    parent=obj.parent
    if category=='casing-style':
        _, dims=f._cage_dimensions(parent)
        v,faces=f.casing_vertices(trim_profiles.CASING_PROFILES[profile],
                                   *dims,float(obj['width']),float(obj['projection']))
    else:
        h,t=float(obj['height']),float(obj['thickness'])
        if obj.get(f.WALL_BASEBOARD):
            v,faces=f.wall_baseboard_geometry(context,parent,obj['side'],obj['returns'],profile,h,t)
        else:
            refs=f._wall_refs(obj,context.scene)
            mode=obj.get('wall_source') or ('SELECTED' if refs else 'AUTO')
            if mode=='AUTO':
                v,faces,_=f.automatic_baseboard_geometry(context,parent,profile,h,t)
            else:
                v,faces=f.baseboard_geometry(context,parent,refs,profile,h,t)
    if not faces: raise ValueError('Missing trim geometry: '+obj.name)
    mesh=f.create_mesh('FZM Viewer Trim',v,faces)
    material=next((s.material for s in obj.material_slots if s.material),None)
    if material: mesh.materials.append(material)
    return mesh

def export_group(context, base, category, layout_id):
    """Export all visible tagged pieces in this layout; caller controls layout selection."""
    targets=_targets(context,category)
    if not targets: return {'sourceObjects':[],'options':[]}
    if not all(map(_supported,targets)): raise ValueError('Unsupported '+category+' meshes or materials.')
    if not layout_id or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in layout_id):
        raise ValueError('Invalid layout ID')
    layer=context.view_layer
    active=layer.objects.active
    selected=[o for o in layer.objects if o.select_get(view_layer=layer)]
    originals=[(o,o.data,o.hide_select) for o in targets]
    options=[]
    try:
        for o in selected: o.select_set(False,view_layer=layer)
        for o in targets:
            o.hide_select=False
            o.select_set(True,view_layer=layer)
        layer.objects.active=targets[0]
        for profile,key,label in STYLES:
            made=[]
            try:
                for o,_,_ in originals: made.append((o,_profile_mesh(context,o,category,profile)))
                for o,mesh in made: o.data=mesh
                layer.update()
                rel=f'variants/trim/{layout_id}/{category}-{key}.glb'
                destination=Path(base)/rel
                destination.parent.mkdir(parents=True,exist_ok=True)
                result=bpy.ops.export_scene.gltf(filepath=str(destination),export_format='GLB',
                    use_selection=True,use_visible=True,export_apply=True,export_lights=False,export_cameras=False)
                if result!={'FINISHED'} or not destination.is_file():
                    raise RuntimeError('Could not export '+category+' '+label)
                options.append({'id':key,'label':label,'model':rel})
            finally:
                for o,mesh,_ in originals: o.data=mesh
                for _,mesh in made:
                    if not mesh.users: bpy.data.meshes.remove(mesh)
                layer.update()
    finally:
        for o,_,hide in originals:
            o.select_set(False,view_layer=layer)
            o.hide_select=hide
        for o in selected: o.select_set(True,view_layer=layer)
        layer.objects.active=active
        layer.update()
    return {'sourceObjects':[o.name for o in targets],'options':options}
