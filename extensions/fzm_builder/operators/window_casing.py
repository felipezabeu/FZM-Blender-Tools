"""Four-sided architectural casing for the existing parametric window opening."""
from math import isfinite
import bpy
from .. import hb_utils
from . import finishes, native_doors, trim_profiles

MARKER = 'FZM_WINDOW_CASING'
PROFILE_ITEMS = (
    ('NONE', 'None', 'No decorative casing'),
    ('FLAT', 'Flat', 'Flat door casing section'),
    ('COLONIAL', 'Colonial', 'Colonial door casing section'),
    ('STEP_BEVEL', 'Step Bevel', 'Step bevel door casing section'),
)
SIDES = {'BOTH': (-1, 1), 'NEGATIVE': (-1,), 'POSITIVE': (1,)}


def options(cage):
    casing = next((o for o in cage.children if o.get(MARKER)), None) if cage else None
    defaults = {'profile': 'NONE', 'width': .064, 'projection': .016, 'side': 'BOTH'}
    return {k: casing.get(k, v) for k, v in defaults.items()} if casing else defaults


def geometry(section, width, height, depth, trim_width, projection, side='BOTH'):
    verts, faces = [], []
    size = len(section)
    for sign in SIDES[side]:
        start = len(verts)
        rings = [[] for _ in range(4)]
        for across, out in section:
            u = across * trim_width
            y = (0 if sign < 0 else depth) + sign * (out * projection - .001)
            for ring, point in zip(rings, ((-u,y,-u),(-u,y,height+u),(width+u,y,height+u),(width+u,y,-u))):
                ring.append(point)
        for ring in rings:
            verts.extend(ring)
        for j in range(4):
            a, b = start+j*size, start+((j+1)%4)*size
            for i in range(size):
                nxt=(i+1)%size
                faces.append((a+i,a+nxt,b+nxt,b+i))
    return verts, faces


def sync(cage, profile='NONE', width=.064, projection=.016, *, side='BOTH', material=None, context=None):
    context = context or bpy.context
    if not cage or not cage.get('IS_WINDOW_BP') or cage.library or cage.override_library:
        raise ValueError('Choose a local FZM window opening.')
    old = [o for o in cage.children if o.get(MARKER)]
    if profile == 'NONE':
        for obj in old:
            finishes.remove_finish(obj)
        return None
    if profile not in trim_profiles.CASING_PROFILES or side not in SIDES:
        raise ValueError('Unsupported window casing profile or side.')
    if not all(isfinite(v) and v > 0 for v in (width, projection)):
        raise ValueError('Use a finite positive width and thickness.')
    settings = options(cage)
    if old and material is None and settings == dict(profile=profile,width=width,projection=projection,side=side):
        return old[0]
    wrapping, dims = finishes._cage_dimensions(cage)
    collections = finishes.casing_collections(context, cage)
    if material is None and old and old[0].material_slots:
        material = old[0].material_slots[0].material
    if material is None:
        material = native_doors.material('white')
    section = trim_profiles.CASING_PROFILES[profile]
    verts, faces = geometry(section, *dims, width, projection, side)
    mesh = finishes.create_mesh('Window Casing', verts, faces)
    obj = bpy.data.objects.new('Window Casing', mesh)
    try:
        for collection in collections:
            collection.objects.link(obj)
        obj.parent = cage
        obj[MARKER] = True
        obj['profile'], obj['width'], obj['projection'], obj['side'] = profile,width,projection,side
        obj.lock_location = obj.lock_rotation = obj.lock_scale = (True,True,True)
        obj.hide_select = True
        mesh.materials.append(material)
        obj.shape_key_add(name='Basis')
        for i, (name, dim) in enumerate(zip(('Dim X','Dim Z','Dim Y'),dims)):
            changed = list(dims)
            changed[i] += 1
            coords, _ = geometry(section, *changed, width, projection, side)
            key = obj.shape_key_add(name=name)
            for point, coordinate in zip(key.data,coords):
                point.co = coordinate
            key.slider_min = -10
            key.slider_max = 10
            curve = key.driver_add('value')
            hb_utils.add_driver_variables(curve,[wrapping.var_input(name,'dimension')])
            curve.driver.expression = f'dimension - {dim!r}'
    except Exception:
        finishes.remove_finish(obj)
        raise
    for previous in old:
        finishes.remove_finish(previous)
    return obj
