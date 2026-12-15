"""Optional lightweight glazing for a parametric window opening.

The existing cage remains the wall cutter and the owner of the dimensions.
Drivers keep one modeled frame and pane in that opening across edits and reloads.
"""
from math import isfinite

import bpy

from .. import hb_types
from .native_doors import Assembly


VISUAL = 'FZM_WINDOW_3D_VISUAL'
OLD_DISPLAY = 'FZM_WINDOW_OLD_DISPLAY'
OLD_IN_FRONT = 'FZM_WINDOW_OLD_IN_FRONT'
STYLE = 'FZM_WINDOW_STYLE'
DIVISION = 'FZM_WINDOW_DIVISION'
STYLES = ('PICTURE', 'DOUBLE_SLIDER', 'AWNING', 'DOUBLE_HUNG')
DIVISIONS = ('NONE', 'VERTICAL', 'HORIZONTAL')

def window_style(window):
    style = window.get(STYLE, 'PICTURE')
    return style if style in STYLES else 'PICTURE'

def window_division(window):
    division = window.get(DIVISION, 'NONE')
    return division if division in DIVISIONS else 'NONE'



def cage_for(obj):
    if obj is not None and obj.get(VISUAL):
        obj = obj.parent
    return obj if obj is not None and obj.get('IS_WINDOW_BP') else None


def visual_for(window):
    return next((child for child in window.children if child.get(VISUAL)), None)


def size_error(width, height, depth):
    if not all(isfinite(n) and n > 0 for n in (width, height, depth)):
        return 'Use positive, finite window opening dimensions and wall depth.'
    return None


def _material(role):
    if role == 'glass-clear-v2':
        box_glass = next((m for m in bpy.data.materials
                          if m.name == 'Besso • Vidro transparente' and m.node_tree and not m.is_missing), None)
        if box_glass:
            return box_glass
    mat = next((m for m in bpy.data.materials if m.get('fzm_window_3d_material') == role), None)
    if mat is not None:
        return mat
    glass = role == 'glass-clear-v2'
    dark = role == 'hardware'
    mat = bpy.data.materials.new('FZM Window | Clear Glass' if glass else ('FZM Window | Hardware' if dark else 'FZM Window | White Frame'))
    mat['fzm_window_3d_material'] = role
    mat.use_nodes = True
    # Thin, lightly tinted presentation glazing; see through it in Eevee
    # without requiring ray-tracing or changing the user's scene settings.
    color = (.923, .953, .960, .065) if glass else ((.30,.32,.34,1.) if dark else (.83, .83, .80, 1.))
    mat.diffuse_color = color
    bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (*color[:3], 1.)
    bsdf.inputs['Roughness'].default_value = .10 if glass else .36
    if glass:
        bsdf.inputs['Alpha'].default_value = color[3]
        # Match the Besso glass look/opacity, using an export-friendly
        # Principled alpha rather than copying a linked library shader tree.
        bsdf.inputs['IOR'].default_value = 1.47
        mat.surface_render_method = 'BLENDED'
    return mat


def _group(style, division):
    glazing = _material('glass-clear-v2')
    glass_kind = 'Box Glass' if glazing.name == 'Besso • Vidro transparente' else 'Clear Glass'
    name = f'FZM Window Frame and Glass v2 | {style} | {division} | {glass_kind}'
    existing = bpy.data.node_groups.get(name)
    if existing is not None and existing.get('fzm_window_3d_group') == 2:
        return existing
    group = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    group['fzm_window_3d_group'] = 2
    group.is_modifier = True
    group.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    group.interface.new_socket(name='Geometry', in_out='INPUT',
                               socket_type='NodeSocketGeometry').hide_in_modifier = True
    for name, default in (('Width', 1.22), ('Height', .91), ('Depth', .14)):
        socket = group.interface.new_socket(name=name, in_out='INPUT', socket_type='NodeSocketFloat')
        socket.default_value = default
        socket.min_value = 0.
        socket.hide_in_modifier = True

    a = Assembly(group)
    a.materials.update(frame=_material('frame'), glass=_material('glass-clear-v2'), hardware=_material('hardware'))
    w, h, d = (a.inputs.outputs[k] for k in ('Width','Height','Depth'))
    short = a.calc('MINIMUM', w, h)
    inset = a.calc('MINIMUM', .002, a.mul(short, .025))
    rail = a.calc('MINIMUM', .045, a.mul(short, .21))
    inner_margin = a.add(inset, rail)
    outer_w, outer_h = (a.sub(n, a.mul(inset, 2.)) for n in (w, h))
    pane_w, pane_h = (a.sub(n, a.mul(inner_margin, 2.)) for n in (w, h))
    frame_d = a.calc('MINIMUM', .09, a.mul(d, .88))
    pane_d = a.calc('MINIMUM', .006, a.mul(frame_d, .42))
    cx, cy, cz = (a.mul(n, .5) for n in (w, d, h))
    rail_mid = a.add(inset, a.mul(rail, .5))
    side = [
        a.box((rail, frame_d, outer_h), (x, cy, cz), 'frame')
        for x in (rail_mid, a.sub(w, rail_mid))
    ]
    top_bottom = [
        a.box((pane_w, frame_d, rail), (cx, cy, z), 'frame')
        for z in (rail_mid, a.sub(h, rail_mid))
    ]
    sash_rail = a.calc('MINIMUM', .028, a.mul(short, .11))
    sash_d = a.mul(frame_d, .31)
    half_sash = a.mul(sash_rail, .5)
    pieces = [*side,*top_bottom]

    def sash(sx, sy, sz, sw, sh, rails=True):
        iw = a.sub(sw, a.mul(sash_rail, 2.)) if rails else sw
        ih = a.sub(sh, a.mul(sash_rail, 2.)) if rails else sh
        if rails:
            dx, dz = (a.mul(a.sub(n,sash_rail), .5) for n in (sw,sh))
            for x in (a.sub(sx,dx),a.add(sx,dx)):
                pieces.append(a.box((sash_rail,sash_d,sh),(x,sy,sz),'frame'))
            for z in (a.sub(sz,dz),a.add(sz,dz)):
                pieces.append(a.box((iw,sash_d,sash_rail),(sx,sy,z),'frame'))
        pieces.append(a.box((iw,pane_d,ih),(sx,sy,sz),'glass'))
        return iw,ih

    if style == 'DOUBLE_SLIDER':
        leaf = a.add(a.mul(pane_w,.5),half_sash)
        span = a.mul(a.sub(pane_w,leaf),.5)
        gap = a.mul(frame_d,.20)
        for x,y in ((a.sub(cx,span),a.sub(cy,gap)),(a.add(cx,span),a.add(cy,gap))):
            sash(x,y,cz,leaf,pane_h)
        pieces.append(a.box((a.mul(sash_rail,.25),a.mul(sash_d,.35),a.mul(sash_rail,2.)),
                            (a.sub(cx,half_sash),a.sub(cy,a.mul(frame_d,.41)),cz),'hardware'))
    elif style == 'DOUBLE_HUNG':
        leaf = a.add(a.mul(pane_h,.5),half_sash)
        span = a.mul(a.sub(pane_h,leaf),.5)
        gap = a.mul(frame_d,.20)
        for z,y in ((a.sub(cz,span),a.sub(cy,gap)),(a.add(cz,span),a.add(cy,gap))):
            sash(cx,y,z,pane_w,leaf)
        pieces.append(a.box((a.mul(sash_rail,1.6),a.mul(sash_d,.35),a.mul(sash_rail,.29)),
                            (cx,a.sub(cy,a.mul(frame_d,.41)),a.sub(cz,half_sash)),'hardware'))
    else:
        awning = style == 'AWNING'
        sy = a.sub(cy,a.mul(frame_d,.12)) if awning else cy
        iw,ih = sash(cx,sy,cz,pane_w,pane_h,rails=awning)
        if division == 'VERTICAL':
            pieces.append(a.box((a.mul(sash_rail,.55), sash_d, ih),(cx,sy,cz),'frame'))
        elif division == 'HORIZONTAL':
            pieces.append(a.box((iw,sash_d,a.mul(sash_rail,.55)),(cx,sy,cz),'frame'))
        if awning:
            hz = a.add(cz,a.mul(a.sub(pane_h,sash_rail),.5))
            handle_z = a.sub(cz,a.mul(a.sub(pane_h,sash_rail),.5))
            for x in (a.sub(cx,a.mul(pane_w,.31)),a.add(cx,a.mul(pane_w,.31))):
                pieces.append(a.box((a.mul(sash_rail,1.2),a.mul(sash_d,.5),a.mul(sash_rail,.27)),
                                    (x,a.add(sy,half_sash),hz),'hardware'))
            pieces.append(a.box((a.mul(sash_rail,1.8),a.mul(sash_d,.45),a.mul(sash_rail,.30)),
                                (cx,a.sub(cy,a.mul(frame_d,.39)),handle_z),'hardware'))
    # Guard direct socket edits too, not just the prompts.
    valid = a.mul(a.mul(a.calc('GREATER_THAN', w, 0.), a.calc('GREATER_THAN', h, 0.)),
                  a.calc('GREATER_THAN', d, 0.))
    safe = group.nodes.new('GeometryNodeSwitch')
    safe.input_type = 'GEOMETRY'
    a.wire(valid, safe.inputs['Switch'])
    a.wire(a.join(*pieces), safe.inputs['True'])
    a.wire(safe.outputs[0], a.output.inputs['Geometry'])
    return group


def _remove_visual(obj):
    mesh = obj.data
    for child in list(obj.children):
        pose = child.matrix_world.copy()
        child.parent = None
        child.matrix_world = pose
    bpy.data.objects.remove(obj, do_unlink=True)
    if not mesh.users:
        bpy.data.meshes.remove(mesh)


def set_visual(window, enabled, style=None, division=None):
    if style is not None and style not in STYLES:
        raise ValueError('Unsupported window style')
    if division is not None and division not in DIVISIONS:
        raise ValueError('Unsupported window division')
    explicit = style is not None or division is not None
    style = style if style is not None else window_style(window)
    division = division if division is not None else window_division(window)
    if style in {'DOUBLE_SLIDER','DOUBLE_HUNG'}:
        division = 'NONE'
    obj = visual_for(window)
    if not enabled:
        if obj is not None:
            _remove_visual(obj)
            window.display_type = window.get(OLD_DISPLAY, 'WIRE')
            window.show_in_front = bool(window.get(OLD_IN_FRONT, False))
            for key in (OLD_DISPLAY, OLD_IN_FRONT):
                if key in window:
                    del window[key]
        return None

    if obj is None:
        cage = hb_types.GeoNodeCage(window)
        collection = next(iter(window.users_collection), bpy.context.collection)
        group = _group(style, division)
        obj = bpy.data.objects.new('Window | Frame and Glass', bpy.data.meshes.new('FZM Window Input'))
        try:
            collection.objects.link(obj)
            obj.parent = window
            obj[VISUAL] = True
            obj['MENU_ID'] = 'HOME_BUILDER_MT_window_commands'
            obj.lock_location = obj.lock_rotation = obj.lock_scale = (True, True, True)
            mod = obj.modifiers.new('FZM Window Frame and Glass', 'NODES')
            mod.node_group = group
            obj.home_builder.mod_name = mod.name
            model = hb_types.GeoNodeObject(obj)
            for key, cage_key in (('Width','Dim X'), ('Height','Dim Z'), ('Depth','Dim Y')):
                model.driver_input(key, 'size', [cage.var_input(cage_key, 'size')])
        except Exception:
            _remove_visual(obj)
            raise
        window[OLD_DISPLAY] = window.display_type
        window[OLD_IN_FRONT] = window.show_in_front
    elif explicit:
        mod = next((m for m in obj.modifiers if m.type == 'NODES' and m.node_group
                    and m.node_group.get('fzm_window_3d_group')), None)
        if mod is None:
            raise ValueError('No supported Builder window modifier to update')
        replacement = _group(style, division)
        if mod.node_group != replacement:
            mod.node_group = replacement  # v1 and v2 retain identical dimension sockets.
    if explicit:
        window[STYLE] = style
        window[DIVISION] = division
    # The cutter remains a usable Boolean target and cannot cover the glazing.
    window.display_type = 'WIRE'
    window.show_in_front = False
    return obj
