"""Use existing v4 Builder leaf styles for the viewer, preserving door pose and finishes."""
import re
from pathlib import Path
import bpy

STYLES=((0.0,'flat-white','Flat White'),(1.0,'shaker-1','Shaker 1 Panel'),(3.0,'white-six-panel','White Six Panel'))


def _targets(context):
    layer=context.view_layer
    out=[]
    for obj in layer.objects:
        if obj.type!='MESH' or not obj.visible_get(view_layer=layer) or obj.library or obj.override_library:
            continue
        if not (obj.get('FZM_HINGED_3D_VISUAL') or obj.get('FZM_NATIVE_DOOR_VISUAL')):
            continue
        for mod in obj.modifiers:
            if mod.type!='NODES' or not mod.node_group or not mod.node_group.name.startswith('FZM Hinged Door Leaf v4'):
                continue
            socket=mod.node_group.interface.items_tree.get('Leaf Style')
            if socket and socket.identifier in mod and isinstance(mod[socket.identifier],(int,float)):
                out.append((obj,mod,socket.identifier))
                break
    return sorted(out,key=lambda item:item[0].name)


def available(context, category):
    return [{'id':key,'label':label} for _,key,label in STYLES] if category=='door-style' and _targets(context) else []


def export_group(context,base,category,layout_id):
    if not re.fullmatch('[a-z0-9-]+',layout_id):
        raise ValueError('Invalid layout ID')
    targets=_targets(context) if category=='door-style' else []
    result={'sourceObjects':[o.name for o,_,_ in targets],'options':[]}
    if not targets:
        return result
    layer=context.view_layer
    active=layer.objects.active
    selected=[o for o in layer.objects if o.select_get(view_layer=layer)]
    initial=[(o,m,k,m[k]) for o,m,k in targets]
    clones=[]
    def clean():
        while clones:
            ob,mesh=clones.pop()
            bpy.data.objects.remove(ob,do_unlink=True)
            if mesh.users==0:
                bpy.data.meshes.remove(mesh)
    try:
        for o in selected:
            o.select_set(False,view_layer=layer)
        for value,key,label in STYLES:
            for o,m,k in targets:
                m[k]=value
                o.update_tag()
            layer.update()
            deps=context.evaluated_depsgraph_get()
            for o,_,_ in targets:
                evaluated=o.evaluated_get(deps)
                mesh=bpy.data.meshes.new_from_object(evaluated,preserve_all_data_layers=True,depsgraph=deps)
                clone=bpy.data.objects.new('Door Style | '+o.name,mesh)
                clones.append((clone,mesh))
                context.scene.collection.objects.link(clone)
                clone.matrix_world=evaluated.matrix_world.copy()
            layer.update()
            for clone,_ in clones:
                clone.select_set(True,view_layer=layer)
            layer.objects.active=clones[0][0]
            model=f'variants/trim/{layout_id}/door-style-{key}.glb'
            path=Path(base)/model
            path.parent.mkdir(parents=True,exist_ok=True)
            status=bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,
                use_visible=True,export_apply=False,export_lights=False,export_cameras=False)
            if status!={'FINISHED'} or not path.is_file():
                raise RuntimeError('Unable to export '+label)
            result['options'].append({'id':key,'label':label,'model':model})
            clean()
    finally:
        clean()
        for o,m,k,value in initial:
            m[k]=value
            o.update_tag()
        for o in selected:
            o.select_set(True,view_layer=layer)
        layer.objects.active=active
        layer.update()
    return result
