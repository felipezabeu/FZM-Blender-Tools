import bpy,math,sys
from collections import Counter
assert '--' in sys.argv, 'Pass original and review .blend files after --.'
orig,new=sys.argv[-2:]
def obj():return bpy.data.objects['Shower Area']
def put(identifier,val):
    a=obj();m=a.modifiers[0];sock=m.node_group.interface.items_tree
    if isinstance(val,str):
        # These names occur twice; use exact stable socket IDs.
        s=next(x for x in sock if x.item_type=='SOCKET' and x.identifier==identifier)
        was=s.default_value;s.default_value=val
        tmp=a.modifiers.new('temporary enum value','NODES');tmp.node_group=m.node_group
        val=tmp[identifier];a.modifiers.remove(tmp);s.default_value=was
    m[identifier]=val;a.update_tag();bpy.context.view_layer.update()
def by_name(name):return next(i.identifier for i in obj().modifiers[0].node_group.interface.items_tree if i.item_type=='SOCKET' and i.name==name)
def eval_data():
    a=obj();e=a.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
    counts=Counter(m.materials[p.material_index].name if p.material_index<len(m.materials) and m.materials[p.material_index] else '' for p in m.polygons)
    return e,m,counts
def snapshot():
    e,m,counts=eval_data();out=(len(m.vertices),len(m.polygons),dict(counts));e.to_mesh_clear();return out
def load(path):
    bpy.ops.wm.open_mainfile(filepath=path,use_scripts=False);bpy.context.view_layer.update()
def old_presets():
    names=[i.name for i in obj().modifiers[0].node_group.nodes['Menu Switch.031'].enum_items][:23]
    vals=[]
    put('Socket_83','Presets')
    put(by_name('Superfície'),'Tile')
    for name in names:
        put('Socket_84',name);vals.append(snapshot())
    return vals
load(orig);old_default=snapshot();old=old_presets()
load(new);assert snapshot()==old_default
assert old_presets()==old
print('Default + all 23 previous presets: identical mesh counts and materials.',flush=True)
for label,w,h,shape in [('Antonella White Onyx Honed (12 × 24 in)',.6096,.3048,0.),('La Marca Statuario Nuovo Honed Hex (2 in)',.0508,.0508,2.)]:
    put('Socket_84',label)
    put(by_name('Ativar nicho 1'),True)
    put(by_name('Fundo do nicho 1'),'Igual ao piso do box')
    e,m,counts=eval_data()
    material='Floor | '+label
    assert counts[material]>0,counts
    floor_faces=[p for p in m.polygons if m.materials[p.material_index] and m.materials[p.material_index].name==material]
    assert floor_faces
    # Attribute readback on face vertices for both floor and niche-floor flagged corners.
    attrs=m.attributes
    def near(a,b):return abs(a-b)<1e-4
    for p in floor_faces:
        for i in p.vertices:
            assert near(attrs['tile_x'].data[i].value,w),(label,'width',attrs['tile_x'].data[i].value)
            assert near(attrs['tile_y'].data[i].value,h),(label,'height',attrs['tile_y'].data[i].value)
            assert near(attrs['mosaico_forma'].data[i].value,shape),(label,'shape',attrs['mosaico_forma'].data[i].value)
            if shape==2:assert near(attrs['mosaico_dim'].data[i].value,.0508)
    niche_flags=attrs['fzm_niche_floor_pattern']
    niche_faces=[p for p in floor_faces if any(niche_flags.data[l].value>.5 for l in p.loop_indices)]
    assert niche_faces, (label,'missing floor-style niche')
    mat=bpy.data.materials[material];assert all(t.image.packed_file for t in mat.node_tree.nodes if t.type=='TEX_IMAGE')
    print('NATIVE',label,'faces',len(floor_faces),'niche back faces',len(niche_faces),'size',w,h,'shape',shape,flush=True)
    e.to_mesh_clear()
print('PASS: original settings and 23 presets unchanged, both new presets and matching niche backs; images packed.',flush=True)
