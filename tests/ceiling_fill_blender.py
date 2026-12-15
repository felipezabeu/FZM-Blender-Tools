"""Render and lifecycle smoke test for ceiling fill (Blender 5.1+).

Run from the repository root with FZM_TEST_TEMP set to an output directory:
  blender -b -t 4 --python-exit-code 3 --python tests/ceiling_fill_blender.py
Set FZM_TEST_ENGINE=BLENDER_EEVEE to check the Eevee path.
"""
import os, sys
from pathlib import Path
from math import isclose, pi
import bpy, addon_utils
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

root = Path.cwd()
sys.path.insert(0,str(root/'extensions'))
addon_utils.enable('fzm_builder', default_set=True)
from fzm_builder.operators import room_lights as rl
assert hasattr(bpy.ops.home_builder_walls,'update_room_lights')
out = Path(os.environ['FZM_TEST_TEMP'])
out.mkdir(parents=True, exist_ok=True)
ctx = bpy.context
scene = ctx.scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

def box(name, loc, dims, color=(.7,.7,.7)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    ob=ctx.object
    ob.name=name
    ob.dimensions=dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*color,1)
    ob.data.materials.append(mat)
    return ob

ceiling=box('Ceiling', (0,0,2.4884), (3,3,.1))
ceiling['IS_CEILING_BP']=True
box('Floor', (0,0,-.05), (3,3,.1))
box('Back', (0,1.55,1.22), (3,.1,2.44))
box('Left', (-1.55,0,1.22), (.1,3,2.44))
box('Right', (1.55,0,1.22), (.1,3,2.44))
def select(*obs):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in obs: ob.select_set(True)
    ctx.view_layer.objects.active=obs[0] if obs else None
    ctx.view_layer.update()
select(ceiling)
bpy.ops.home_builder_walls.add_room_lights(light_spacing=3.0, color_preset='3000')
spot,=rl.targets(ctx,'ALL')
mesh,=rl._managed_parts(spot)
assert isclose(spot.data.spot_size,pi,abs_tol=.0001)
assert isclose(spot.location.z,2.4384-rl.POT_DROP,abs_tol=.00001)
assert isclose(mesh.matrix_world.translation.z,2.4384-rl.POT_MESH_GAP,abs_tol=.00001)
assert mesh.hide_select
assert spot[rl.LIGHT_LUMENS] == 6000
first_fill, = [ch for ch in spot.children if ch.get(rl.CEILING_FILL)]
assert isclose(first_fill.data.energy, spot.data.energy * .35, rel_tol=.0001)
assert spot.light_linking.blocker_collection
spot.location.z=2.4384
select(spot)
assert bpy.ops.home_builder_walls.update_room_lights(scope='SELECTED',beam_preset='WIDE',ceiling_fill='ON')=={'FINISHED'}
ctx.view_layer.update()
fill, = [ch for ch in spot.children if ch.get(rl.CEILING_FILL)]
assert fill.hide_select and not rl.is_light(fill)
assert isclose(spot.location.z,2.4384-rl.POT_DROP,abs_tol=.00001)
assert max((mesh.matrix_world@v.co).z for v in mesh.data.vertices)<2.4384
assert (fill.matrix_world.to_3x3() @ Vector((0,0,-1))).z>.99
assert fill.data.use_temperature and fill.data.temperature==3000.
assert isclose(fill.data.energy,spot.data.energy*rl.FILL_FRACTION,rel_tol=.0001)
assert bpy.ops.home_builder_walls.update_room_lights(scope='SELECTED',ceiling_fill='ON')=={'FINISHED'}
assert len(spot.children)==2
spot.location.x += .22
ctx.view_layer.update()
assert isclose(fill.matrix_world.translation.x,spot.location.x,abs_tol=.00001)
bpy.ops.home_builder_walls.update_room_lights(scope='SELECTED',color_preset='4000',brightness_lumens=1200)
assert fill.data.temperature==4000.
assert isclose(fill.data.energy,spot.data.energy*rl.FILL_FRACTION,rel_tol=.0001)
assert len(rl.targets(ctx,'ALL'))==1
# Preserve a manually tuned fill ratio when only brightness changes.
fill.data.energy=spot.data.energy*.15
bpy.ops.home_builder_walls.update_room_lights(scope='SELECTED',brightness_lumens=1800)
assert isclose(fill.data.energy,spot.data.energy*.15,rel_tol=.0001)
# Render at 5% to retain the original soft-fill benchmark.
bpy.ops.home_builder_walls.update_room_lights(scope='SELECTED',brightness_lumens=1200,
                                               ceiling_fill='ON',ceiling_fill_strength=5)
assert isclose(fill.data.energy,spot.data.energy*.05,rel_tol=.0001)


camera_data=bpy.data.cameras.new('Room test')
camera=bpy.data.objects.new('Room test',camera_data)
scene.collection.objects.link(camera)
camera.location=(.5,-2.8,1.33)
camera.rotation_euler=(Vector((0.,.65,1.25))-camera.location).to_track_quat('-Z','Y').to_euler()
camera_data.lens=23
scene.camera=camera
scene.render.resolution_x=192
scene.render.resolution_y=144
scene.render.resolution_percentage=100
scene.world.color=(.01,.01,.01)
scene.view_settings.view_transform='Standard'
scene.render.image_settings.file_format='OPEN_EXR'
scene.cycles.samples=24
scene.cycles.use_denoising=True
scene.render.engine=os.environ.get('FZM_TEST_ENGINE','CYCLES')
room_samples={'ceiling':[(0,-.12,2.4383),(.45,.2,2.4383),(-.35,.3,2.4383)],'floor':[(.2,-.35,.0001),(-.35,.1,.0001),(.5,.45,.0001)]}
measure={}
for state in ('off','on'):
    fill.hide_render=state=='off'
    scene.render.filepath=str(out/f'{state}.exr')
    bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(scene.render.filepath)
    px=im.pixels[:]
    w,h=im.size
    levels={}
    for name,points in room_samples.items():
        values=[]
        for point in points:
            coord=world_to_camera_view(scene,camera,Vector(point))
            x,y=int(coord.x*w),int(coord.y*h)
            assert 2<x<w-2 and 2<y<h-2,(name,x,y)
            for y2 in range(y-2,y+3):
                for x2 in range(x-2,x+3):
                    ix=4*(y2*w+x2)
                    values.append(sum(px[ix:ix+3])/3)
        levels[name]=sum(values)/len(values)
    measure[state]=levels
    bpy.data.images.remove(im)
print('Luminance:',measure,flush=True)
assert measure['on']['ceiling']>measure['off']['ceiling']*1.25,measure
assert measure['on']['floor']<measure['off']['floor']*1.15,measure

select(spot)
assert bpy.ops.home_builder_walls.update_room_lights(scope='SELECTED',ceiling_fill='OFF')=={'FINISHED'}
assert not [ch for ch in spot.children if ch.get(rl.CEILING_FILL)]
assert bpy.ops.home_builder_walls.update_room_lights(scope='SELECTED',ceiling_fill='ON')=={'FINISHED'}
assert bpy.ops.home_builder_walls.update_room_lights(scope='SELECTED',fixture_type='SURFACE_DISK')=={'FINISHED'}
assert not [ch for ch in spot.children if ch.get(rl.CEILING_FILL)]
assert spot.data.type=='AREA'
assert bpy.ops.home_builder_walls.update_room_lights(scope='SELECTED',fixture_type='POT_4',ceiling_fill='ON')=={'FINISHED'}
assert len(spot.children)==2
assert bpy.ops.home_builder_walls.delete_room_lights(scope='SELECTED')=={'FINISHED'}
assert not any(ch.get(rl.CEILING_FILL) or rl.is_light(ch) for ch in scene.objects)
print('ROOM LIGHTS DEFAULTS, TUNING AND RENDER PASSED')
