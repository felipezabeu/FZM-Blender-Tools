"""Optional shared chrome for existing Builder fixtures in the project."""

import bpy
from bpy.props import EnumProperty, FloatProperty

MARKER = 'fzm_shared_chrome_v1'
MATERIAL_NAME = 'FZM | Shared Chrome'

# Identify the material by both the finish and the specific Builder library.
# The two Besso Chrome datablocks deliberately have the same display name.
FINISHES = {
    '22_Chuveiro_New_Life.blend': {'New Life | Chrome'},
    '26_Shower_Glass_Kit_Besso.blend': {'Besso • Chrome'},
    '30_Acessorios_Besso_Individuais.blend': {'Besso • Chrome'},
    'New Life - Freestanding Tub Filler.blend': {'Chrome'},
    'New Life - Freestanding Tub.blend': {'New Life | Chrome Drain'},
    '08_Shower_Base_Parametrica.blend': {'Tile Edge • Chrome', 'Ralo • Cromo visual'},
    'FZM Toilet.blend': {'chrome metal'},
    'Toilet - Modern Flat Sides and Standard Toilet.blend': {'chrome metal'},
    'Toilet - Modern Flat Sides and Glacier Bay.blend': {'Chrome • Flush Button'},
}


def _source_material(mat):
    if not mat or not mat.library:
        return False
    path = mat.library.filepath.replace(chr(92), '/').rsplit('/', 1)[-1]
    return any((path == source or path.startswith(source + '.')) and mat.name in names
               for source, names in FINISHES.items())


def _shared_material():
    return next((m for m in bpy.data.materials if not m.library and m.get(MARKER)), None)


def _make_material():
    mat = bpy.data.materials.new(MATERIAL_NAME)
    mat[MARKER] = True
    mat.use_nodes = True
    mat.diffuse_color = (.78, .80, .83, 1.)
    shader = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value = mat.diffuse_color
    return mat


def _modifier(obj):
    return next((m for m in obj.modifiers if m.type == 'NODES'
                 and m.node_group and m.node_group.get(MARKER)), None)


def _new_tree(shared, originals):
    tree = bpy.data.node_groups.new('FZM | Shared Chrome Overrides', 'GeometryNodeTree')
    tree[MARKER] = True
    tree.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    tree.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    source = tree.nodes.new('NodeGroupInput')
    source.location.x = -200
    realize = tree.nodes.new('GeometryNodeRealizeInstances')
    tree.links.new(source.outputs['Geometry'], realize.inputs['Geometry'])
    chain = realize.outputs['Geometry']
    for i, material in enumerate(originals, 1):
        node = tree.nodes.new('GeometryNodeReplaceMaterial')
        node.location.x = i * 190
        node.inputs['Old'].default_value = material
        node.inputs['New'].default_value = shared
        tree.links.new(chain, node.inputs['Geometry'])
        chain = node.outputs['Geometry']
    target = tree.nodes.new('NodeGroupOutput')
    target.location.x = (len(originals) + 1) * 190
    tree.links.new(chain, target.inputs['Geometry'])
    return tree


def _editable_scene_meshes(context):
    return [o for o in context.scene.objects if o.type == 'MESH' and not o.library
            and not o.override_library and o.name in context.view_layer.objects]


class HOME_BUILDER_OT_shared_chrome(bpy.types.Operator):
    bl_idname = 'home_builder.shared_chrome'
    bl_label = 'Shared Chrome'
    bl_description = 'Use one adjustable chrome material for supported Builder fixtures in this project'
    bl_options = {'INTERNAL', 'UNDO'}

    action: EnumProperty(name='Action', items=[
        ('APPLY', 'Apply / Update', 'Use a single, brighter chrome on supported fixtures'),
        ('RESTORE', 'Restore Originals', 'Remove the Shared Chrome overrides without changing the asset library'),
    ])
    roughness: FloatProperty(name='Roughness', default=.20, min=.03, max=.55)
    metallic: FloatProperty(name='Metallic', default=.85, min=.5, max=1.)

    def invoke(self, context, event):
        shared = _shared_material()
        if shared and shared.use_nodes:
            shader = next((n for n in shared.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if shader:
                self.roughness = shader.inputs['Roughness'].default_value
                self.metallic = shader.inputs['Metallic'].default_value
        return context.window_manager.invoke_props_dialog(self, width=410)

    def draw(self, context):
        self.layout.prop(self, 'action')
        if self.action == 'APPLY':
            self.layout.prop(self, 'roughness', slider=True)
            self.layout.prop(self, 'metallic', slider=True)
            self.layout.label(text='Chrome only. Glass and other finishes stay unchanged.')

    def execute(self, context):
        meshes = _editable_scene_meshes(context)
        if self.action == 'RESTORE':
            removed = 0
            for obj in meshes:
                mod = _modifier(obj)
                if mod:
                    obj.modifiers.remove(mod)
                    removed += 1
            self.report({'INFO'}, f'Restored original chrome on {removed} object(s)')
            return {'FINISHED'}

        originals = sorted((m for m in bpy.data.materials if _source_material(m)),
                           key=lambda m: (m.library.filepath, m.name))
        depsgraph = context.evaluated_depsgraph_get()
        original_set = set(originals)
        targets = []
        for obj in meshes:
            existing = _modifier(obj)
            if existing or any(slot.material and slot.material.original in original_set
                               for slot in obj.evaluated_get(depsgraph).material_slots):
                targets.append(obj)
        if not targets:
            self.report({'WARNING'}, 'No supported Builder chrome found in this view layer')
            return {'CANCELLED'}
        shared = _shared_material() or _make_material()
        shared.use_nodes = True
        shader = next((n for n in shared.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if shader is None:
            self.report({'WARNING'}, 'Shared Chrome has a custom shader; restore it before applying this preset')
            return {'CANCELLED'}
        shader.inputs['Roughness'].default_value = self.roughness
        shader.inputs['Metallic'].default_value = self.metallic
        tree = _new_tree(shared, originals)
        old_groups = set()
        for obj in targets:
            mod = _modifier(obj)
            if mod is None:
                mod = obj.modifiers.new('FZM | Shared Chrome', 'NODES')
            elif mod.node_group:
                old_groups.add(mod.node_group)
            mod.node_group = tree
        for old in old_groups:
            if old.users == 0:
                bpy.data.node_groups.remove(old)
        self.report({'INFO'}, f'Applied Shared Chrome to {len(targets)} object(s)')
        return {'FINISHED'}


def register():
    bpy.utils.register_class(HOME_BUILDER_OT_shared_chrome)


def unregister():
    bpy.utils.unregister_class(HOME_BUILDER_OT_shared_chrome)
