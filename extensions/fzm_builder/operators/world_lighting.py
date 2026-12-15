"""Scene-local Soft Daylight rig: ambient world plus a broad exterior sun."""

import math

import bpy
from mathutils import Vector

RIG = 'FZM_SOFT_DAYLIGHT_V1'
ACTIVE = 'FZM_SOFT_DAYLIGHT_ACTIVE'
PREVIOUS_WORLD = 'FZM_SOFT_DAYLIGHT_PREVIOUS_WORLD'
PREVIOUS_FILM = 'FZM_SOFT_DAYLIGHT_PREVIOUS_FILM'
STRENGTH = 'FZM_SOFT_DAYLIGHT_STRENGTH'
LABEL = 'FZM | Soft Daylight'


def _scene_suns(scene):
    return [obj for obj in scene.objects if obj.type == 'LIGHT' and obj.get(RIG)]


def enable(scene, strength):
    if not scene.get(ACTIVE):
        scene[ACTIVE] = True
        if scene.world:
            scene[PREVIOUS_WORLD] = scene.world
        scene[PREVIOUS_FILM] = scene.render.film_transparent
    scene[STRENGTH] = strength
    world = scene.world
    if not world or not world.get(RIG) or world.users > 1:
        world = bpy.data.worlds.new(LABEL)
        world[RIG] = True
        scene.world = world
    world.use_nodes = True
    tree = world.node_tree
    tree.nodes.clear()
    background = tree.nodes.new('ShaderNodeBackground')
    background.inputs['Color'].default_value = (.88, .93, 1., 1.)
    background.inputs['Strength'].default_value = .22 * strength
    output = tree.nodes.new('ShaderNodeOutputWorld')
    output.location.x = 220
    tree.links.new(background.outputs['Background'], output.inputs['Surface'])
    scene.render.film_transparent = True

    # The explicit direct light gives the open model useful illumination even
    # in viewport engines that do not compute a diffuse world bounce by default.
    for obj in _scene_suns(scene):
        if len(obj.users_scene) > 1 and obj.name in scene.collection.objects:
            scene.collection.objects.unlink(obj)
    sun = next((o for o in _scene_suns(scene) if len(o.users_scene) == 1), None)
    if sun is None:
        data = bpy.data.lights.new(LABEL, 'SUN')
        sun = bpy.data.objects.new(LABEL, data)
        scene.collection.objects.link(sun)
        sun[RIG] = True
    elif sun.data.users > 1:
        sun.data = sun.data.copy()
    sun.rotation_euler = Vector((.45, .30, -1.)).to_track_quat('-Z', 'Y').to_euler()
    sun.data.energy = .65 * strength
    sun.data.angle = math.radians(28.)
    sun.data.color = (.98, .99, 1.)


def restore(scene):
    if not scene.get(ACTIVE):
        return False
    world = scene.world
    if world is not None and world.get(RIG):
        scene.world = scene.get(PREVIOUS_WORLD)
        if world.users == 0:
            bpy.data.worlds.remove(world)
    scene.render.film_transparent = bool(scene.get(PREVIOUS_FILM))
    for obj in _scene_suns(scene):
        if len(obj.users_scene) > 1:
            # Unlink only from this scene; don't change another scene's light.
            if obj.name in scene.collection.objects:
                scene.collection.objects.unlink(obj)
            continue
        data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if data.users == 0:
            bpy.data.lights.remove(data)
    for key in (ACTIVE, PREVIOUS_WORLD, PREVIOUS_FILM, STRENGTH):
        if key in scene:
            del scene[key]
    return True
