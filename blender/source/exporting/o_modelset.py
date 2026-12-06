import bpy
from mathutils import Vector
from ..register.property_groups.mesh_properties import MESH_DATA_TYPES

def _get_export_modifiers(obj: bpy.types.Object):
    result = set()

    for modifier in obj.modifiers:

        if not modifier.show_viewport:
            continue

        if modifier.type == 'NODES' and modifier.node_group is not None:
            for socket in modifier.node_group.interface.items_tree:
                if isinstance(socket, bpy.types.NodeTreeInterfaceSocketGeometry) and socket.in_out == 'OUTPUT' and socket.position == 0:
                    if "SAIO_EXPORT_IGNORE" in socket.description.split(";"):
                        continue
                    break

        result.add(modifier)

    return result

class ModelSet:

    obj: bpy.types.Object
    is_object_mesh: bool
    armature_deform_object: bpy.types.Object | None

    _disabled_modifiers: list[bpy.types.Modifier]
    _edge_split_modifier: bpy.types.EdgeSplitModifier | None
    _triangulate_modifier: bpy.types.TriangulateModifier | None

    evaluated_object: bpy.types.Object | None
    evaluated_mesh: bpy.types.Mesh | None
    evaluated_shape_positions: list[list[Vector]] | None

    def __init__(self, obj: bpy.types.Object, is_object_mesh: bool):

        self.obj = obj
        self.is_object_mesh = is_object_mesh
        self.armature_deform_object = None

        self._disabled_modifiers = []
        self._edge_split_modifier = None
        self._triangulate_modifier = None

        self.evaluated_object = None
        self.evaluated_mesh = None
        self.evaluated_shape_positions = None

    def prepare_modifiers(self, apply_modifiers: bool):
        
        export_modifiers = _get_export_modifiers(self.obj)

        for modifier in self.obj.modifiers:

            if not modifier.show_viewport:
                continue

            if (self.armature_deform_object is not None
                    and modifier.type == 'ARMATURE'
                    and modifier.object == self.armature_deform_object):
                continue

            if modifier not in export_modifiers or not apply_modifiers:
                self._disabled_modifiers.append(modifier)
                modifier.show_viewport = False

        # add edge split modifier
        self._edge_split_modifier = self.obj.modifiers.new("ExportEdgeSplit", 'EDGE_SPLIT')
        self._edge_split_modifier.use_edge_angle = False
        self._edge_split_modifier.use_edge_sharp = True

        # add triangulate modifier
        self._triangulate_modifier = self.obj.modifiers.new("ExportTriangulate", 'TRIANGULATE')
        self._triangulate_modifier.quad_method = 'FIXED'
        self._triangulate_modifier.ngon_method = 'CLIP'
        self._triangulate_modifier.min_vertices = 5
        self._triangulate_modifier.keep_custom_normals = True

    def _evaluate_shapekeys(self, depsgraph: bpy.types.Depsgraph, eval_shapekeys: bool):

        if not hasattr(self.evaluated_object.data, "shape_keys") or self.evaluated_object.data.shape_keys is None:
            return

        self.evaluated_object.show_only_shape_key = True

        if eval_shapekeys:
            self.evaluated_shape_positions = []
            for i in range(1, len(self.evaluated_object.data.shape_keys.key_blocks)):
                self.evaluated_object.active_shape_key_index = i

                self.evaluated_shape_positions.append(
                    [v.co.copy() for v in self.evaluated_object.to_mesh(
                        preserve_all_data_layers=True,
                        depsgraph=depsgraph).vertices]
                )
                self.evaluated_object.to_mesh_clear()

        self.evaluated_object.active_shape_key_index = 0

    def evaluate(self, depsgraph: bpy.types.Depsgraph, eval_shapekeys: bool):
        self.evaluated_object = self.obj.evaluated_get(depsgraph)

        self._evaluate_shapekeys(depsgraph, eval_shapekeys)

        self.evaluated_mesh = self.evaluated_object.to_mesh(
            preserve_all_data_layers=True,
            depsgraph=depsgraph)

    def cleanup_modifiers(self):
        if self._edge_split_modifier is not None:
            self.obj.modifiers.remove(self._edge_split_modifier)
            self._edge_split_modifier = None

        if self._triangulate_modifier is not None:
            self.obj.modifiers.remove(self._triangulate_modifier)
            self._triangulate_modifier = None

        for modifier in self._disabled_modifiers:
            modifier.show_viewport = True


class ModelSetManager:

    eval_depsgraph: bpy.types.Depsgraph | None

    _apply_modifiers: bool
    _apply_pose: bool
    _eval_morphs: bool

    _registered_objects: set[bpy.types.Object]
    _registered_armatures: dict[bpy.types.Armature, str]
    model_set_lut: dict[bpy.types.Object | bpy.types.Mesh, ModelSet]
    obj_mesh_mapping: dict[bpy.types.Object, ModelSet]

    def __init__(
            self,
            apply_modifiers: bool,
            apply_pose: bool,
            eval_morphs: bool):

        self.eval_depsgraph = None

        self._apply_modifiers = apply_modifiers
        self._apply_pose = apply_pose
        self._eval_morphs = eval_morphs

        self._registered_objects = set()
        self._registered_armatures = {}
        self.model_set_lut = {}
        self.obj_mesh_mapping = {}

    def register_objects(self, objects: list[bpy.types.Object]):
        for obj in objects:
            if obj.type == 'ARMATURE':
                if obj.data not in self._registered_armatures:
                    self._registered_armatures[obj.data] = obj.data.pose_position
                continue

            if obj.type not in MESH_DATA_TYPES or obj in self.obj_mesh_mapping:
                continue

            lut_key = None
            model_set = None
            export_modifiers = _get_export_modifiers(obj)

            child = obj
            parent = child.parent
            while parent is not None and parent.type != 'ARMATURE':
                child = parent
                parent = child.parent

            has_armature_deform = (
                parent is not None 
                and (
                    any([m.type == 'ARMATURE' and m.object == parent for m in export_modifiers])
                    or (obj == child and obj.parent_type == 'ARMATURE')
                )
            )

            if has_armature_deform or (len(export_modifiers) > 0 and self._apply_modifiers):
                lut_key = obj

            else:
                lut_key = obj.data

                if lut_key in self.model_set_lut:
                    model_set = self.model_set_lut[obj.data]

            if model_set is None:
                model_set = ModelSet(obj, isinstance(lut_key, bpy.types.Object))
                model_set.armature_deform_object = parent if has_armature_deform else None
                self.model_set_lut[lut_key] = model_set

            self.obj_mesh_mapping[obj] = model_set

        self._registered_objects.update(objects)

    def evaluate_begin(self, context: bpy.types.Context):

        model_meshes = self.model_set_lut.values()

        if not self._apply_pose:
            for armature in self._registered_armatures.keys():
                armature.pose_position = 'REST'

        for mesh in model_meshes:
            mesh.prepare_modifiers(self._apply_modifiers)

        self.depsgraph = context.evaluated_depsgraph_get()

        for mesh in model_meshes:
            mesh.evaluate(self.depsgraph, self._eval_morphs)

    def evaluate_end(self):
        for mesh in self.model_set_lut.values():
            mesh.cleanup_modifiers()

        if not self._apply_pose:
            for armature, pose in self._registered_armatures.items():
                armature.pose_position = pose

        self.depsgraph = None
