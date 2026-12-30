import sys,types,pathlib,importlib,math,bpy
base=pathlib.Path(__file__).resolve().parents[1]/'extensions'/'fzm_builder'
assert '--' in sys.argv, 'Pass output .blend after --.'
out=pathlib.Path(sys.argv[-1]).resolve()
assert out != pathlib.Path(bpy.data.filepath).resolve(), 'Use a separate review copy.'
for name,path in [('fzm_builder',base),('fzm_builder.operators',base/'operators')]:
    mod=types.ModuleType(name);mod.__path__=[str(path)];sys.modules[name]=mod
cat=importlib.import_module('fzm_builder.operators.tile_catalog')
floor=importlib.import_module('fzm_builder.operators.floor_finish')
shader=importlib.import_module('fzm_builder.operators.tile_shader')
g=bpy.data.node_groups['Shower Area | Base, paredes e nichos']
menu=g.nodes['Menu Switch.031']
orig_menu=[i.name for i in menu.enum_items]
assert len(orig_menu)==23 and menu.label=='Produto · catálogo FZM'
assert g.nodes['Index Switch.045'].label=='Formato fixo do produto'
# New materials receive the existing native geometry's coordinates (including niche back).
def make_native(key):
    row=cat.PRODUCT_TILES[key]
    material=shader.tile_material(floor.create_material(cat.finish_entry(key)),shader.TileSpec(grout=.002,color=(.75,.75,.75,1)))
    material.name='Floor | '+row['name'];material.use_fake_user=True
    nodes=material.node_tree.nodes;links=material.node_tree.links
    layout=next(n for n in nodes if n.label=='FZM metric tile joints')
    co=nodes.new('ShaderNodeAttribute');co.attribute_name='co_local';co.label='Shower floor / niche back coordinates in metres'
    links.new(co.outputs['Vector'],layout.inputs['Surface UV (m)'])
    grout=nodes.new('ShaderNodeAttribute');grout.attribute_name='rejunte'
    def pitch(dim,factor=1):
        add=nodes.new('ShaderNodeMath');add.operation='ADD';add.inputs[0].default_value=dim;links.new(grout.outputs['Fac'],add.inputs[1])
        if factor==1:return add.outputs[0]
        mult=nodes.new('ShaderNodeMath');mult.operation='MULTIPLY';links.new(add.outputs[0],mult.inputs[0]);mult.inputs[1].default_value=factor;return mult.outputs[0]
    w,h=cat.product_size(key)
    links.new(pitch(w),layout.inputs['Pitch U'])
    links.new(pitch(w,math.sqrt(3)) if row.get('shape')=='HEX' else pitch(h),layout.inputs['Pitch V'])
    return material
for i,key in enumerate(['TILESHOPPE_ANTONELLA_WHITE_ONYX','TILESHOPPE_LA_MARCA_STATUARIO_HEX'],start=23):
    row=cat.PRODUCT_TILES[key];menu.enum_items.new(row['name']);menu.inputs[row['name']].default_value=i
    w,h=cat.product_size(key)
    for n,val in [(g.nodes['Index Switch.039'],w),(g.nodes['Index Switch.041'],h),(g.nodes['Index Switch.043'],make_native(key))]:
        assert len(n.index_switch_items)==i
        n.index_switch_items.new();n.inputs[str(i)].default_value=val
# Only new hex product fixes the native shape/size attributes; original custom and 23 presets remain identical.
shape=g.nodes.new('GeometryNodeIndexSwitch');shape.data_type='FLOAT';shape.label='Floor product tile shape'
while len(shape.index_switch_items)<25:shape.index_switch_items.new()
for i in range(25):shape.inputs[str(i)].default_value=2.0 if i==24 else 0.0
g.links.new(menu.outputs[0],shape.inputs['Index']);g.links.new(shape.outputs[0],g.nodes['Index Switch.045'].inputs['1'])
eq=g.nodes.new('FunctionNodeCompare');eq.data_type='INT';eq.operation='EQUAL';eq.label='Selected product is the 2-inch hex'
# Socket names repeat across data types; use enabled int sockets.
a,b=[i for i in eq.inputs if i.enabled and i.name in ['A','B']];g.links.new(menu.outputs[0],a);b.default_value=24
andn=g.nodes.new('FunctionNodeBooleanMath');andn.operation='AND';andn.label='Only when using floor presets'
g.links.new(eq.outputs[0],andn.inputs[0]);g.links.new(g.nodes['Menu Switch.030'].outputs[0],andn.inputs[1])
dim=g.nodes.new('GeometryNodeSwitch');dim.input_type='FLOAT';dim.label='2-inch mosaic nominal size'
g.links.new(andn.outputs[0],dim.inputs['Switch']);g.links.new(g.nodes['Math.071'].outputs[0],dim.inputs['False']);dim.inputs['True'].default_value=.0508
for name in ['Store Named Attribute.007','Store Named Attribute.065','Store Named Attribute.075']:g.links.new(dim.outputs[0],g.nodes[name].inputs['Value'])
assert [i.name for i in menu.enum_items][:23]==orig_menu
# Save a separate review copy before manipulating settings.
asset=bpy.data.objects['Shower Area'];assert asset.asset_data
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
print('SAVED_NATIVE',len(menu.enum_items),flush=True)
