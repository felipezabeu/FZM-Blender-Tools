"""Smoke-test Setup World Lighting and render the open model with no background."""

import os
import sys
from pathlib import Path

import addon_utils
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path.cwd() / 'extensions'))
addon_utils.enable('fzm_builder', default_set=True)
from fzm_builder.operators import world_lighting as wl

c = bpy.context
s = c.scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
s.world.use_nodes = True
s.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = 0.
old = s.world
s.render.film_transparent = False
op = bpy.ops.home_builder_walls.setup_world_lighting
bpy.ops.mesh.primitive_plane_add(size=5.)
bpy.ops.mesh.primitive_cube_add(size=1., location=(0.,0.,.5))
bpy.ops.object.camera_add(location=(5.,-6.,4.))
s.camera = c.object
s.camera.rotation_euler = (-s.camera.location).to_track_quat('-Z','Y').to_euler()
s.camera.data.lens = 34

lamp_data = bpy.data.lights.new('Existing room spot','SPOT')
lamp = bpy.data.objects.new('Existing room spot', lamp_data)
s.collection.objects.link(lamp)
lamp_data.energy = 17.
lamp.location.z = -3.
assert op() == {'FINISHED'}
assert s.render.film_transparent
assert s.world.get(wl.RIG) and old != s.world and not bpy.data.images.get('studio.exr')
sun, = wl._scene_suns(s)
assert abs(sun.data.energy - .65) < .0001 and sun.data.type == 'SUN'
assert (sun.rotation_euler.to_matrix() @ Vector((0, 0, -1))).z < -.8
assert lamp.data.energy == 17.

out = Path(os.environ['FZM_TEST_TEMP']).resolve()
out.mkdir(parents=True, exist_ok=True)
s.render.engine = 'CYCLES'
s.cycles.samples = 12
s.render.resolution_x = 80
s.render.resolution_y = 64
s.render.resolution_percentage = 100
s.render.image_settings.file_format = 'OPEN_EXR'
s.render.image_settings.color_mode = 'RGBA'
results = []
for strength in (.2, 1.):
    assert op(lighting_type='SOFT', daylight_strength=strength) == {'FINISHED'}
    assert wl._scene_suns(s) == [sun]
    path = str(out/f'soft-{strength}.exr')
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path)
    pixel = im.pixels[:]
    solids = [sum(pixel[i:i+3])/3 for i in range(0,len(pixel),4) if pixel[i+3]>.99]
    assert solids and any(pixel[i] < .01 for i in range(3,len(pixel),4))
    results.append(sum(solids)/len(solids))
    bpy.data.images.remove(im)
assert results[1] > results[0] * 2, results
assert op(lighting_type='RESTORE') == {'FINISHED'}
assert s.world == old and not s.render.film_transparent and not wl._scene_suns(s)
assert lamp.data.energy == 17.
assert op(lighting_type='SOFT') == {'FINISHED'}
assert op(lighting_type='SKY', sky_type='MULTIPLE_SCATTERING') == {'FINISHED'}
assert not s.render.film_transparent and not wl._scene_suns(s) and s.world != old
print('SOFT DAYLIGHT INTENSITY, TRANSPARENT BACKGROUND, NO DUPLICATES, AND RESTORE PASSED',results)
