"""Check the supplier-sized finish through the real Blender material and finish operators."""
import bpy
from importlib import import_module
from math import isclose
mod=next(k for k in bpy.context.preferences.addons.keys() if k.rsplit('.',1)[-1]=='fzm_builder')
def load(name): return import_module(f'{mod}.operators.{name}')
cat, floor, shader, wall = map(load, ('tile_catalog','floor_finish','tile_shader','shower_area'))
assert len(cat.PRODUCT_TILES) == 25
HEX = "TILESHOPPE_LA_MARCA_STATUARIO_HEX"
ONYX = "TILESHOPPE_ANTONELLA_WHITE_ONYX"
assert cat.PRODUCT_TILES[HEX]["sku"] == "SPMS-68457"
assert cat.PRODUCT_TILES[ONYX]["sku"] == "1224-68401"
assert len([k for k in cat.PRODUCT_TILES if k.startswith('ARTISAN_')]) == 18
assert all(row['sku'] and row['source'].startswith('https://') for row in cat.PRODUCT_TILES.values())
def test_mat(mat, size):
    assert tuple(round(x,5) for x in mat[cat.PRODUCT_SIZE]) == tuple(round(x,5) for x in size)
    layout=next(n for n in mat.node_tree.nodes if n.label=='FZM metric tile joints')
    assert isclose(layout.inputs['Tile Width'].default_value,size[0],rel_tol=1e-6)
    assert isclose(layout.inputs['Tile Height'].default_value,size[1],rel_tol=1e-6)
    image=next(n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE')
    assert image.image.packed_file
    if mat.get(cat.PRODUCT_SHAPE) == 'HEX':
        assert 'HEX' in layout.node_tree.name
        assert image.inputs['Vector'].links[0].from_node.type == 'COMBXYZ'
        assert any(n.type == 'TEX_WHITE_NOISE' for n in mat.node_tree.nodes)
    else:
        assert image.inputs['Vector'].links[0].from_socket.name=='Tile UV'
for key in cat.PRODUCT_TILES:
    base=floor.create_material(cat.finish_entry(key))
    size=cat.product_size(key)
    image=next(n for n in base.node_tree.nodes if n.type=='TEX_IMAGE')
    assert image.image.packed_file
    assert isclose(base['fzm_image_repeat_m'][0],size[0],rel_tol=1e-6)
    spec=shader.TileSpec(pattern='HALF',width=.42,height=.28,grout=.004)
    test_mat(shader.tile_material(base,spec),size)
    test_mat(shader.tile_material(wall._base_finish('Test',(1,1,1,1),'',finish=key),spec),size)
g=floor.create_material(cat.finish_entry('GREY_PORCELAIN'))
gen=shader.tile_material(g,shader.TileSpec(width=.42,height=.28))
assert cat.PRODUCT_SIZE not in gen
assert isclose(next(n for n in gen.node_tree.nodes if n.label=='FZM metric tile joints').inputs['Tile Width'].default_value,.42,rel_tol=1e-6)
print('Verified 25 packed wall/floor tile presets, per-piece UVs, supplier dimensions, and generic dimensions.')

def wall_object(name, x, y, angle):
    wall = import_module(f'{mod}.hb_types').GeoNodeWall()
    wall.create(name)
    for k,v in {'Length':1.2,'Height':2.5,'Thickness':.1}.items():
        wall.set_input(k,v)
    wall.obj.location=(x,y,0)
    wall.obj.rotation_euler.z=angle
    return wall.obj

from math import pi
C=bpy.context
a=wall_object('Catalog test A',0,0,0)
b=wall_object('Catalog test B',1.2,0,pi/2)
C.view_layer.update()
key='ARTISAN_VERONA_BEIGE'
settings=shader.TileSpec(width=.42,height=.28,grout=.004)
area=wall.create_or_update(C,[a,b],(2.,2.,2.),0,settings,(1,1,1,1),'',finish=key)
spec=area[wall.OPTIONS]['tile']
assert isclose(spec['width'],.199898,rel_tol=1e-6) and isclose(spec['height'],.199898,rel_tol=1e-6)
assert spec['grout']==.004
for obj in area.children:
    if obj.get(wall.PART): test_mat(obj.material_slots[0].material,cat.product_size(key))
print('Verified actual wall panels and their saved rough size.')

# An explicit catalog override on the back of a rectangular-wall niche
# retains a correctly scaled hex mosaic and its packed atlas.
fixtures = load('shower_fixtures')
panel = next(o for o in area.children if o.get(wall.PART))
niche = fixtures.create_or_update(C,panel,fixtures.FixtureSpec(
    'NICHE',.25,.7,.35,.25,.04,override=True,accent_preset=HEX))
visual = niche
assert visual.get(fixtures.VISUAL)
accent = next(m for m in visual.data.materials if m and m.get(cat.PRODUCT_SHAPE)=='HEX')
test_mat(accent,cat.product_size(HEX))
assert niche.parent[fixtures.FIXTURE_OPTIONS]['accent_preset']==HEX
print('Verified separate niche-back hex preset on rectangular wall layout.')
# Mosaic selection on a bare generated floor activates its proper layout.
floor_tiles = load('floor_tiles')
bpy.ops.mesh.primitive_plane_add(size=1)
obj = C.object
obj['IS_FLOOR_BP'] = True
obj.data.uv_layers.active.name='UVMap'
floor_tiles.apply_floor_base_finish(obj,floor.create_material(cat.finish_entry(HEX)))
assert floor_tiles.get_spec(obj).shape=='HEX'
test_mat(obj.material_slots[0].material,cat.product_size(HEX))
floor_tiles.apply_floor_base_finish(obj,floor.create_material(cat.finish_entry(ONYX)))
assert floor_tiles.get_spec(obj).shape=='RECTANGLE'
test_mat(obj.material_slots[0].material,cat.product_size(ONYX))
print('Verified direct floor finish selection and switching between hex and rectangular tiles.')
