"""Shared placement, viewport fixture and lifecycle for Builder room lights."""

import math

import bpy
from mathutils import Matrix, Vector

ROOM_LIGHT = 'IS_ROOM_LIGHT'
FIXTURE_MESH = 'FZM_ROOM_LIGHT_FIXTURE_MESH'
LIGHT_KIND = 'FZM_ROOM_LIGHT_KIND'
LIGHT_TEMP = 'FZM_ROOM_LIGHT_TEMPERATURE'
POT_SHIFT = 'FZM_ROOM_LIGHT_POT_SHIFT'
LEGACY_OFFSET = 'FZM_ROOM_LIGHT_CEILING_OFFSET'
POT = 'POT_4'
POINT = 'POINT'
SURFACE = 'SURFACE_DISK'
PART_KIND = 'FZM_ROOM_LIGHT_PART_KIND'
SHADOW_FILTER = 'FZM_ROOM_LIGHT_SHADOW_FILTER'
ORIGINAL_BLOCKERS = 'FZM_ROOM_LIGHT_ORIGINAL_BLOCKERS'
LIGHT_LUMENS = 'FZM_ROOM_LIGHT_NOMINAL_LUMENS'
LIGHT_BEAM = 'FZM_ROOM_LIGHT_BEAM'
CEILING_FILL = 'FZM_ROOM_LIGHT_CEILING_FILL'
POT_MESH_GAP = .002
POT_REFIT_LIMIT = .065
FILL_FRACTION = .35
FILL_LAST_RATIO = "FZM_ROOM_LIGHT_CEILING_FILL_RATIO"
TEMPERATURES = [(str(k), f'{k} K', '') for k in (2700, 3000, 3500, 4000, 5000, 6000)]
BEAM_ITEMS = [
    ('WIDE', 'Wide', '180° coverage with a soft edge'),
    ('MEDIUM', 'Medium', 'General accent lighting'),
    ('NARROW', 'Narrow', 'Focused accent lighting'),
]
_BEAMS = {'WIDE': (180., .72), 'MEDIUM': (75., .63), 'NARROW': (45., .50)}
NOMINAL_LUMENS = {POT: 6000, SURFACE: 1600}
SURFACE_DROP = .040
SURFACE_SIZE = .280


PRESETS = [
    (POT, '4″ Recessed Pot Light', 'Downward spot with visible 4-inch trim and lens'),
    (SURFACE, 'Round Flush Mount', 'Flat, round ceiling fixture with diffused downward light'),
    (POINT, 'Custom Point', 'Omnidirectional Blender point light with no fixture mesh'),
]
POT_POWER = 12.0
POT_RADIUS = .040
POINT_POWER = 200.0
POINT_RADIUS = .1
# The spot emits below the lens rather than through an opaque trim mesh.
# Its direction is along local -Z.
POT_DROP = .009


def is_light(obj):
    return bool(obj and obj.type == 'LIGHT' and obj.get(ROOM_LIGHT)
                and not (obj.library or obj.override_library))


def light_from(obj):
    if is_light(obj):
        return obj
    if obj and obj.type == 'MESH' and obj.get(FIXTURE_MESH) and is_light(obj.parent):
        return obj.parent
    return None


def selected(context):
    return sorted({light for obj in context.selected_objects if (light := light_from(obj))},
                  key=lambda light: light.name)


def targets(context, scope):
    if scope != 'ALL':
        lights = selected(context)
        if lights or scope == 'SELECTED':
            return lights
    return sorted((obj for obj in context.scene.objects if is_light(obj)), key=lambda obj: obj.name)


def is_pot(obj):
    return obj.get(LIGHT_KIND) == POT and obj.data.type == 'SPOT'


def kelvin_to_rgb(temperature):
    """Preserve existing Builder approximation for compatible color updates."""
    temp = temperature / 100.0
    red = 255 if temp <= 66 else 329.698727446 * (temp - 60) ** -0.1332047592
    green = (99.4708025861 * math.log(temp) - 161.1195681661 if temp <= 66
             else 288.1221695283 * (temp - 60) ** -0.0755148492)
    blue = (255 if temp >= 66 else 0 if temp <= 19 else
            138.5177312231 * math.log(temp - 10) - 305.0447927307)
    return tuple(max(0., min(255., value)) / 255. for value in (red, green, blue))


def temperature_for(obj):
    # Existing files had RGB only. If the color was manually changed and is
    # not near our Kelvin curve, avoid guessing an unusual default.
    if getattr(obj.data, 'use_temperature', False):
        return float(obj.data.temperature)
    if LIGHT_TEMP in obj:
        return float(obj[LIGHT_TEMP])
    actual = tuple(obj.data.color)
    def error(k):
        return sum((channel - ref) ** 2 for channel, ref in zip(actual, kelvin_to_rgb(k)))
    candidate = min(range(2000, 6501, 25), key=error)
    return float(candidate if error(candidate) < .01 else 3000)


def _fixture_material(label, rgb, roughness, emission=0.):
    marker = 'fzm_room_light_material_v1'
    name = f'FZM Pot Light | {label}'
    material = bpy.data.materials.get(name)
    if material and material.get(marker) == label:
        return material
    material = bpy.data.materials.new(name)
    material[marker] = label
    material.diffuse_color = (*rgb, 1.)
    material.use_nodes = True
    shader = material.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*rgb, 1.)
    shader.inputs['Roughness'].default_value = roughness
    if emission:
        shader.inputs['Emission Color'].default_value = (*rgb, 1.)
        shader.inputs['Emission Strength'].default_value = emission
    return material


def _fixture_mesh():
    name = 'FZM 4-inch Pot Light Trim and Passive Lens'
    mesh = bpy.data.meshes.get(name)
    if mesh and mesh.get(PART_KIND) == POT:
        return mesh

    # Nominal 4″ opening; the flange is wider so it covers the edge of the cut.
    # Model the front surfaces at or below the ceiling rather than cutting the
    # room mesh: keeps export simple, no destructive boolean or coplanar faces.
    count = 40
    profile = ((.0635, -.00025), (.0628, -.0026), (.0508, -.00315),
               (.0473, -.00072), (.0432, -.00072))
    verts = [(r * math.cos(math.tau * i / count), r * math.sin(math.tau * i / count), z)
             for r, z in profile for i in range(count)]
    faces, slots = [], []
    for ring in range(len(profile) - 1):
        for i in range(count):
            j = (i + 1) % count
            faces.append((ring * count + j, ring * count + i,
                          (ring + 1) * count + i, (ring + 1) * count + j))
            slots.append(int(ring >= 2))
    faces.append(tuple(reversed(range((len(profile) - 1) * count, len(profile) * count))))
    slots.append(2)

    mesh = bpy.data.meshes.new(name)
    mesh[FIXTURE_MESH] = 1
    mesh[PART_KIND] = POT
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(_fixture_material('Trim', (.82, .81, .77), .32))
    mesh.materials.append(_fixture_material('Recess', (.19, .18, .16), .55))
    mesh.materials.append(_fixture_material('Frosted Passive Lens', (.84, .83, .79), .38))
    for polygon, slot in zip(mesh.polygons, slots):
        polygon.material_index = slot
    mesh.update()
    return mesh


def _surface_mesh():
    name = 'FZM Round Flush Mount | Body and Diffuser'
    mesh = bpy.data.meshes.get(name)
    if mesh and mesh.get(PART_KIND) == SURFACE:
        return mesh
    count = 48
    profile = ((.160, -.0004), (.160, -.019), (.153, -.028), (.143, -.034))
    verts = [(radius * math.cos(math.tau * i / count),
              radius * math.sin(math.tau * i / count), z)
             for radius, z in profile for i in range(count)]
    faces = []
    for r in range(len(profile) - 1):
        for i in range(count):
            j = (i + 1) % count
            faces.append((r * count + j, r * count + i,
                          (r + 1) * count + i, (r + 1) * count + j))
    faces.append(tuple(reversed(range((len(profile) - 1) * count, len(profile) * count))))
    mesh = bpy.data.meshes.new(name)
    mesh[PART_KIND] = SURFACE
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(_fixture_material('Flush Mount Body', (.76, .75, .72), .38))
    mesh.materials.append(_fixture_material('Flush Mount Diffuser', (.84, .83, .80), .55))
    mesh.polygons[-1].material_index = 1
    mesh.update()
    return mesh


def _kind(obj):
    if is_pot(obj):
        return POT
    if obj.get(LIGHT_KIND) == SURFACE and obj.data.type == 'AREA':
        return SURFACE
    return POINT


def _drop(kind):
    return {POT: POT_DROP, SURFACE: SURFACE_DROP}.get(kind, 0.)


def lumen_render_power(lumens):
    # Modeling preset anchored to the existing Builder 650 lm reference.
    # This is neither electrical wattage nor photometric certification.
    return max(0., float(lumens)) * (POT_POWER / 650.)


def _managed_parts(light):
    return [obj for obj in light.children if obj.type == 'MESH' and obj.get(FIXTURE_MESH)]


def _protect_emitter(light, part):
    # Only the body of this fixture is excluded from its own shadow map.
    # Walls, furniture, and other fixtures retain their ordinary shadows.
    link = light.light_linking
    group = link.blocker_collection
    if not group or not group.get(SHADOW_FILTER) or group.users > 1:
        existing = light.get(ORIGINAL_BLOCKERS) if group and group.get(SHADOW_FILTER) else group
        if existing:
            light[ORIGINAL_BLOCKERS] = existing
            group = existing.copy()
            group.name = f'{light.name} | Trim Shadow Filter'
        else:
            group = bpy.data.collections.new(f'{light.name} | Trim Shadow Filter')
        group[SHADOW_FILTER] = True
        link.blocker_collection = group
    if part.name not in group.objects:
        group.objects.link(part)
    for linked, entry in zip(group.objects, group.collection_objects):
        if linked == part:
            entry.light_linking.link_state = 'EXCLUDE'
            break


def _clear_shadow_filter(light):
    group = light.light_linking.blocker_collection
    if group and group.get(SHADOW_FILTER):
        light.light_linking.blocker_collection = light.get(ORIGINAL_BLOCKERS)
        if ORIGINAL_BLOCKERS in light:
            del light[ORIGINAL_BLOCKERS]
        if group.users == 0:
            bpy.data.collections.remove(group)


def remove_fixture(light):
    _clear_shadow_filter(light)
    for obj in _managed_parts(light):
        mesh = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)


def ensure_fixture(light, collection, kind=POT):
    part = next((obj for obj in _managed_parts(light)
                 if obj.get(PART_KIND, POT) == kind), None)
    if (part and kind == POT and not part.data.library and part.data.get(FIXTURE_MESH) == 1
            and part.data.get(PART_KIND) != POT):
        # Update a previously generated, emissive Builder lens without moving
        # its fixture. An original/custom mesh with no Builder tag is untouched.
        old_mesh = part.data
        part.data = _fixture_mesh()
        if old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)
    if part is None:
        remove_fixture(light)
        label, mesh = (('4-inch Pot Light | Trim and Lens', _fixture_mesh()) if kind == POT
                       else ('Round Flush Mount | Body and Diffuser', _surface_mesh()))
        part = bpy.data.objects.new(label, mesh)
        collection.objects.link(part)
        part[FIXTURE_MESH] = True
        part[PART_KIND] = kind
        part.parent = light
        part.location.z = _drop(kind) - (POT_MESH_GAP if kind == POT else 0.)
        part.color = (.9, .88, .83, 1.)
        _protect_emitter(light, part)
    # Existing trim already follows its parent. Do not reset saved local offsets.
    # Hide only the second selection target, not the viewport or render geometry.
    if bpy.context.view_layer and part.name in bpy.context.view_layer.objects:
        part.select_set(False)
    part.hide_select = True
    return part


def protect_saved_fixtures(objects):
    # Old scenes keep all transforms and light settings. Only the second
    # viewport selection target is removed for an existing managed pair.
    layer = bpy.context.view_layer
    for part in objects:
        if (part.type == 'MESH' and part.get(FIXTURE_MESH)
                and not (part.library or part.override_library) and is_light(part.parent)):
            if layer and part.name in layer.objects:
                part.select_set(False)
            part.hide_select = True


def _collection(scene):
    name = f'{scene.name} - Lights'
    collection = bpy.data.collections.get(name)
    if collection is None:
        collection = bpy.data.collections.new(name)
    if name not in scene.collection.children:
        scene.collection.children.link(collection)
    return collection


def _apply_values(obj, temperature, power=None, radius=None, *, lumens=None, beam=None):
    data = obj.data
    if data.users > 1 and any(v is not None for v in (temperature, power, radius, lumens, beam)):
        data = obj.data = data.copy()
    if temperature is not None:
        obj[LIGHT_TEMP] = temperature
        if hasattr(data, 'use_temperature'):
            data.color = (1., 1., 1.)
            data.use_temperature = True
            data.temperature = temperature
        else:
            data.color = kelvin_to_rgb(temperature)
    if lumens is not None:
        obj[LIGHT_LUMENS] = int(lumens)
        data.energy = lumen_render_power(lumens)
    elif power is not None:
        data.energy = power
        if LIGHT_LUMENS in obj:
            del obj[LIGHT_LUMENS]
    if radius is not None and hasattr(data, 'shadow_soft_size'):
        data.shadow_soft_size = radius
    if beam in _BEAMS and data.type == 'SPOT':
        degrees, feather = _BEAMS[beam]
        obj[LIGHT_BEAM] = beam
        data.spot_size = math.radians(degrees)
        data.spot_blend = feather



def _new_data(kind):
    label, light_type = {POT: ('4-inch Pot Light', 'SPOT'),
                         SURFACE: ('Round Flush Mount', 'AREA'),
                         POINT: ('Room Light', 'POINT')}[kind]
    data = bpy.data.lights.new(label, light_type)
    if kind == SURFACE:
        data.shape = 'DISK'
        data.size = SURFACE_SIZE
    if hasattr(data, 'normalize'):
        data.normalize = True
    return data


def create(scene, at, kind, temperature, power, radius, offset, *, lumens=None, beam='WIDE', fill=False, fill_ratio=FILL_FRACTION):
    data = _new_data(kind)
    obj = bpy.data.objects.new(data.name, data)
    col = _collection(scene)
    col.objects.link(obj)
    obj.location = at
    obj[ROOM_LIGHT] = True
    obj[LIGHT_KIND] = kind
    obj[LEGACY_OFFSET] = offset
    drop = _drop(kind)
    if drop:
        obj.location.z -= drop
        obj[POT_SHIFT] = offset - drop
        ensure_fixture(obj, col, kind)
    else:
        obj.location.z -= offset
    _apply_values(obj, temperature, power, radius, lumens=lumens, beam=beam)
    if kind == POT and fill:
        _set_ceiling_fill(scene, obj, 'ON', fill_ratio)
    return obj


def ceiling_candidates(context, *, selected_first=False):
    def is_ceiling(obj):
        return obj.type == 'MESH' and obj.get('IS_CEILING_BP') and obj.visible_get(view_layer=context.view_layer)
    if selected_first:
        preferred = [obj for obj in context.selected_objects if is_ceiling(obj)]
        if preferred:
            return preferred
    return [obj for obj in context.view_layer.objects if is_ceiling(obj)]


class Ceiling:
    def __init__(self, obj, depsgraph):
        self.obj = obj.evaluated_get(depsgraph)
        self.matrix = self.obj.matrix_world.copy()
        self.inverse = self.matrix.inverted_safe()
        corners = [self.matrix @ Vector(co) for co in self.obj.bound_box]
        self.lower = tuple(min(co[i] for co in corners) for i in range(3))
        self.upper = tuple(max(co[i] for co in corners) for i in range(3))
        self.local_z = self.inverse.to_3x3() @ Vector((0., 0., 1.))

    def level_at(self, x, y):
        if not (self.lower[0] <= x <= self.upper[0] and self.lower[1] <= y <= self.upper[1]):
            return None
        start = self.inverse @ Vector((x, y, self.lower[2] - .05))
        # Test the real evaluated surface; concave outlines and nested-room
        # holes don't receive lights outside their actual ceiling.
        hit, pos, _, _ = self.obj.ray_cast(start, self.local_z)
        return (self.matrix @ pos).z if hit else None


def sample_ceilings(context, *, selected_first=False):
    depsgraph = context.evaluated_depsgraph_get()
    return [Ceiling(obj, depsgraph) for obj in ceiling_candidates(context, selected_first=selected_first)]


def nearby_ceiling(ceilings, world):
    options = [z for surface in ceilings if (z := surface.level_at(world.x, world.y)) is not None
               and -.015 <= z - world.z <= .45]
    return min(options, key=lambda z: abs(z - world.z)) if options else None


def _remove_ceiling_fill(obj):
    for child in list(obj.children):
        if child.type == 'LIGHT' and child.get(CEILING_FILL):
            data = child.data
            _clear_shadow_filter(child)
            bpy.data.objects.remove(child, do_unlink=True)
            if data.users == 0:
                bpy.data.lights.remove(data)


def _existing_fill_ratio(obj):
    helper = next((child for child in obj.children if child.type == 'LIGHT'
                   and child.get(CEILING_FILL)), None)
    if helper is None:
        return None
    if obj.data.energy > 1e-8:
        # The current ratio is authoritative, including any manual calibration.
        return helper.data.energy / obj.data.energy
    return float(helper.get(FILL_LAST_RATIO, .05))


def _set_ceiling_fill(scene, obj, mode, ratio):
    if mode == 'OFF':
        _remove_ceiling_fill(obj)
        return
    helper = next((child for child in obj.children if child.type == 'LIGHT'
                   and child.get(CEILING_FILL)), None)
    if helper is None and mode == 'ON':
        data = bpy.data.lights.new('Ceiling Fill (Preview)', 'AREA')
        data.shape = 'DISK'
        data.size = .52
        helper = bpy.data.objects.new(data.name, data)
        (next(iter(obj.users_collection), None) or _collection(scene)).objects.link(helper)
        helper[CEILING_FILL] = True
        helper.parent = obj
        helper.location.z = -.50
        helper.rotation_euler.x = math.pi
        helper.hide_select = True
    if helper is None:
        return
    # Keep the preview fill visually tied to its spot without changing that spot's output.
    if helper.data.users > 1:
        helper.data = helper.data.copy()
    source = obj.data
    if ratio is not None:
        helper.data.energy = source.energy * ratio
        helper[FILL_LAST_RATIO] = ratio
    helper.data.color = source.color
    if hasattr(source, 'use_temperature'):
        helper.data.use_temperature = source.use_temperature
        helper.data.temperature = source.temperature
    for part in _managed_parts(obj):
        _protect_emitter(helper, part)


def _refit_pot(obj, ceilings):
    part = next((p for p in _managed_parts(obj) if p.data.get(PART_KIND) == POT), None)
    world = obj.matrix_world.copy()
    # Never re-seat a manually tilted/scaled fixture or a custom mesh.
    if not part or (world.to_3x3() @ Vector((0., 0., 1.)) - Vector((0., 0., 1.))).length > .001:
        return
    x, y, z = world.translation
    levels = [level for surface in ceilings if (level := surface.level_at(x, y)) is not None
              and abs(level - z) <= POT_REFIT_LIMIT]
    if levels:
        level = min(levels, key=lambda value: abs(value - z))
        world.translation.z = level - POT_DROP
        obj.matrix_world = world
        part.location.z = POT_DROP - POT_MESH_GAP


def update(scene, obj, mode, temperature, power, radius, ceilings, *, lumens=None, beam=None,
           fill='KEEP', fit=False, fill_ratio=FILL_FRACTION):
    old_kind = _kind(obj)
    if fill == 'KEEP':
        fill_ratio = _existing_fill_ratio(obj) if old_kind == POT else None
    if mode != 'KEEP' and mode != old_kind:
        old = obj.data
        replacement = _new_data(mode)
        replacement.color = old.color
        if getattr(old, 'use_temperature', False):
            replacement.use_temperature = True
            replacement.temperature = old.temperature
        old_drop, new_drop = _drop(old_kind), _drop(mode)
        world = obj.matrix_world.copy()
        old_z = world.translation.z
        if new_drop:
            z = old_z + old_drop if old_drop else nearby_ceiling(ceilings, world.translation)
            if z is None:
                z = old_z + float(obj.get(LEGACY_OFFSET, .0254))
            offset = (old_drop + float(obj.get(POT_SHIFT, 0.)) if old_drop else z - old_z)
            world.translation.z = z - new_drop
            world = Matrix.Translation(world.translation)
            obj[POT_SHIFT] = offset - new_drop
            ensure_fixture(obj, next(iter(obj.users_collection), None) or _collection(scene), mode)
            if lumens is None and power is None:
                lumens = NOMINAL_LUMENS[mode]
            if mode == POT and beam is None:
                beam = 'WIDE'
        else:
            world.translation.z -= float(obj.get(POT_SHIFT, 0.))
            if POT_SHIFT in obj:
                del obj[POT_SHIFT]
            remove_fixture(obj)
            if power is None and lumens is None:
                power = POINT_POWER
        if mode != POT:
            _remove_ceiling_fill(obj)
            if LIGHT_BEAM in obj:
                del obj[LIGHT_BEAM]
        obj.matrix_world = world
        obj.data = replacement
        if old.users == 0:
            bpy.data.lights.remove(old)
        obj[LIGHT_KIND] = mode
        if radius is None:
            radius = POT_RADIUS if mode == POT else POINT_RADIUS
    elif old_kind in (POT, SURFACE):
        part = ensure_fixture(obj, next(iter(obj.users_collection), None) or _collection(scene), old_kind)
        _protect_emitter(obj, part)
    _apply_values(obj, temperature, power, radius, lumens=lumens, beam=beam)
    if is_pot(obj):
        if fit:
            _refit_pot(obj, ceilings)
        _set_ceiling_fill(scene, obj, fill, fill_ratio)


def remove(obj):
    _remove_ceiling_fill(obj)
    remove_fixture(obj)
    for child in list(obj.children):
        matrix = child.matrix_world.copy()
        child.parent = None
        child.matrix_world = matrix
    data = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    if data.users == 0:
        bpy.data.lights.remove(data)
