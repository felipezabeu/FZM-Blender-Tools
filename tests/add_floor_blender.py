"""Exercise Add Floor through Blender with a mixed-direction concave perimeter."""
import math
import sys
from importlib import import_module

import bpy
from mathutils import Vector

context = bpy.context
pkg = next(k for k in context.preferences.addons.keys() if k.endswith('.fzm_builder'))
types = import_module(pkg + '.hb_types')
outline = import_module(pkg + '.operators.floor_outline')
regions = import_module(pkg + '.operators.floor_regions')
for obj in list(context.scene.objects):
    bpy.data.objects.remove(obj, do_unlink=True)

def wall(a, b):
    d = Vector(b) - Vector(a)
    w = types.GeoNodeWall()
    w.create('Wall')
    w.set_input('Length', d.length)
    w.set_input('Thickness', 0.1)
    w.set_input('Height', 2.5)
    w.obj.location = (*a, 0)
    w.obj.rotation_euler.z = math.atan2(d.y, d.x)
    return w.obj

def floors():
    return [o for o in context.scene.objects if o.get('IS_FLOOR_BP')]

corners = [(0, 0), (0, 4), (2, 4), (2, 2), (5, 2), (5, 0)]
walls = [wall(a, b) for a, b in zip(corners, corners[1:])]
closing = wall(corners[0], corners[-1])  # Reversed relative to the loop.
mode = sys.argv[-1]
bpy.ops.object.select_all(action='DESELECT')
if mode == 'selected':
    for obj in [*walls, closing]:
        obj.select_set(True)
elif mode == 'open':
    bpy.data.objects.remove(closing, do_unlink=True)
    assert bpy.ops.home_builder_walls.add_floor() == {'CANCELLED'}
    assert not floors(), 'Open chains must not produce bounding boxes.'
    print('PASS', mode)
    sys.exit(0)
assert bpy.ops.home_builder_walls.add_floor() == {'FINISHED'}
floor, = floors()
ring, *_ = outline.floor_divider.top_outline(floor.data)
assert len(ring) == 6
assert regions.inside(ring, Vector((1, 3)))
assert regions.inside(ring, Vector((4, 1)))
assert not regions.inside(ring, Vector((4, 3))), 'The notch must stay empty.'
assert len(floor[outline.HOSTS]) == 6
old_mesh = floor.data
assert bpy.ops.home_builder_walls.add_floor() == {'CANCELLED'}
assert floors() == [floor] and floor.data == old_mesh
print('PASS', mode)
