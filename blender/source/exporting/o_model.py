import bpy
from mathutils import Matrix
from typing import Callable

from . import o_transform
from .o_modelset import ModelSetManager
from .o_mesh import MeshExporter

from ..register.property_groups.mesh_properties import MESH_DATA_TYPES
from ..external import util, CModel, CNode, CMatrix, CMeshConversionInfo
from ..exceptions import SAIOUserException
from ..utility import general

class ModelNode:
    node: CNode
    source: bpy.types.Object | bpy.types.PoseBone | None
    model_matrix: Matrix

    def __init__(
            self,
            node: CNode,
            source: bpy.types.Object | bpy.types.PoseBone | None,
            model_matrix: Matrix):

        self.node = node
        self.source = source
        self.model_matrix = model_matrix

class ModelData:

    root_node_count: int

    armature_object: bpy.types.Object | None
    nodes: list[ModelNode]

    source_to_index: dict[bpy.types.Object | bpy.types.PoseBone, int]
    source_name_to_index: dict[str, int]

    armature_mesh_objects: list[bpy.types.Object]
    bone_mesh_objects: dict[str, list[bpy.types.Object]]

    def __init__(self):
        self.root_node_count = 0

        self.armature_object = None
        self.nodes = []

        self.source_to_index = {}
        self.source_name_to_index = {}

        self.armature_mesh_objects = []
        self.bone_mesh_objects = {}

    def create_node(
            self, 
            source: bpy.types.Object | bpy.types.PoseBone | None, 
            name: str,
            base_matrix: Matrix,
            apply_base_matrix: bool,
            parent_index: int,
            bone_matrix_convert: Callable[[Matrix], CMatrix]):

        if parent_index == -1:
            self.root_node_count += 1

        matrix_convert = o_transform.bpy_to_c_matrix

        if source is None:
            source_name = None
            matrix = Matrix.Identity(4)
            saio_node = None
        else:
            source_name = source.name
            if isinstance(source, bpy.types.Object):
                matrix = source.matrix_world.copy()
                saio_node = source.saio_node
            else:
                matrix = source.matrix.copy()
                matrix_convert = bone_matrix_convert
                saio_node = source.bone.saio_node

        model_matrix = base_matrix @ matrix

        index = len(self.nodes)
        self.source_to_index[source] = index
        self.source_name_to_index[source_name] = index

        node = CNode(
            label = name,
            parent_index = parent_index,
            transform = matrix_convert(model_matrix if apply_base_matrix else matrix)
        )

        if saio_node is not None:
            node.no_animate = saio_node.no_animate
            node.no_morph = saio_node.no_morph
            node.clip = saio_node.clip
            node.cache_rotation = saio_node.cache_rotation
            node.apply_cached_rotation = saio_node.apply_cached_rotation

        self.nodes.append(ModelNode(
            node,
            source,
            model_matrix
        ))

        return index

    def add_armature_mesh(self, obj: bpy.types.Object):
        if (any([m.show_viewport and m.type == 'ARMATURE' and m.object == self.armature_object for m in obj.modifiers]) 
                or obj.parent == self.armature_object and obj.parent_type == 'ARMATURE'):
            self.armature_mesh_objects.append(obj)
            return
        
        root_parent = obj
        while obj.parent is not self.armature_object:
            root_parent = obj.parent

        bone_name = None
        if root_parent.parent_type == 'BONE':
            bone_name = root_parent.parent_bone if len(root_parent.parent_bone) > 0 else None

        if bone_name is None:
            if self.root_node_count > 1:
                raise SAIOUserException("Multiple root nodes, cannot determine fallback root node for unweighted mesh!")
            bone_name = self.nodes[0].source.name

        objects = self.bone_mesh_objects.get(bone_name, None)
        if objects is None:
            objects = []
            self.bone_mesh_objects[bone_name] = objects

        objects.append(obj)

    def convert_mesh_data(
            self,
            model_set_manager: ModelSetManager,
            mesh_converter: MeshExporter) -> CModel:

        meshes = []

        if self.armature_object is None:
            for index, node in enumerate(self.nodes):
                if node.source.type not in MESH_DATA_TYPES:
                    continue

                model_set = model_set_manager.obj_mesh_mapping[node.source]
                mesh = mesh_converter.convert(model_set, node.model_matrix, None)
                mesh.attached_node_index = index

                meshes.append(mesh)
        else:

            bone_name_list = [(n.source.name, n.model_matrix) for n in self.nodes]

            for armature_mesh_object in self.armature_mesh_objects:
                model_matrix = armature_mesh_object.matrix_world
                model_set = model_set_manager.obj_mesh_mapping[armature_mesh_object]

                mesh = mesh_converter.convert(model_set, model_matrix, bone_name_list)
                meshes.append(mesh)

            for bone_name, bone_mesh_objects in self.bone_mesh_objects.items():
                index = self.source_name_to_index[bone_name]

                for mesh_object in bone_mesh_objects:
                    model_matrix = self.nodes[index].model_matrix.inverted_safe() @ mesh_object.matrix_world
                    model_set = model_set_manager.obj_mesh_mapping[mesh_object]

                    mesh = mesh_converter.convert(model_set, model_matrix, None)
                    mesh.attached_node_index = index
                    meshes.append(mesh)
        
        return CModel(
            nodes=util.as_array([n.node for n in self.nodes], CNode),
            nodes_size=len(self.nodes),
            meshes=util.as_array(meshes, CMeshConversionInfo),
            meshes_size=len(meshes)
        )
        
class ModelAssembler:

    _apply_armature_position: bool
    _auto_root: bool
    _bone_orientation: str
    _force_sort: bool
    _correct_names: bool

    _bone_matrix_convert: Callable[[Matrix], CMatrix]

    _root_nodes: list[bpy.types.Object]
    _object_hierarchy: dict[bpy.types.Object, list[bpy.types.Object]]
    _base_matrix: Matrix

    _output: ModelData | None

    def __init__(
            self,
            apply_armature_position: bool,
            auto_root: bool,
            bone_orientation: str,
            force_sort: bool,
            correct_names: bool):

        self._apply_armature_position = apply_armature_position
        self._auto_root = auto_root
        self._bone_orientation = bone_orientation
        self._force_sort = force_sort
        self._correct_names = correct_names

        if bone_orientation == 'XZ':
            self._bone_matrix_convert = o_transform.bpy_bone_xz_to_c_matrix
        else:
            self._bone_matrix_convert = o_transform.bpy_to_c_matrix

        self._root_nodes = []
        self._object_hierarchy = {}
        self._base_matrix = Matrix.Identity(4)

        self._output = None

    ################################################################
    # Node Utility functions

    def _correct_name(self, name: str):
        '''Corrects a name to its export counterpart'''

        if not self._correct_names:
            return name
        else:
            return general.remove_digit_prefix(name)

    def _create_root_node(self):
        return self._output.create_node(
            None,
            "root",
            self._base_matrix,
            self._apply_armature_position,
            -1,
            self._bone_matrix_convert
        )

    def _create_node(self, source: bpy.types.Object | bpy.types.Bone, parent_index: int):
        return self._output.create_node(
            source,
            self._correct_name(source.name),
            self._base_matrix,
            self._apply_armature_position,
            parent_index,
            self._bone_matrix_convert
        )

    ################################################################
    # Object hierarchy setup

    def _evaluate_object_hierarchy(self, objects: set[bpy.types.Object]):
        self._root_nodes.clear()
        self._object_hierarchy.clear()

        for obj in objects:

            parent = obj.parent
            while parent is not None and parent not in objects:
                parent = parent.parent

            if parent is not None:
                if parent not in self._object_hierarchy:
                    self._object_hierarchy[parent] = [obj]
                else:
                    self._object_hierarchy[parent].append(obj)
            else:
                self._root_nodes.append(obj)

            if obj not in self._object_hierarchy:
                self._object_hierarchy[obj] = []

        if self._force_sort:
            for child_list in self._object_hierarchy.values():
                child_list.sort(key=lambda x: x.name.lower())

            self._root_nodes.sort(key=lambda x: x.name.lower())

    ################################################################
    # Objects to nodes

    def _create_node_from_object(self, obj: bpy.types.Object, parent_index: int):
        index = self._create_node(obj, parent_index)
        for child in self._object_hierarchy[obj]:
            self._create_node_from_object(child, index)

    ################################################################
    # Armature to nodes

    def _create_node_from_bone(self, bone: bpy.types.PoseBone, parent_index: int):

        index = self._create_node(bone, parent_index)

        children: list[bpy.types.PoseBone] = list(bone.children)

        if self._force_sort:
            children.sort(key=lambda x: x.name.lower())

        for child in children:
            self._create_node_from_bone(child, index)

    def _add_armature_meshes(self, obj: bpy.types.Object):
        if obj.type in MESH_DATA_TYPES:
            self._output.add_armature_mesh(obj)

        for child in self._object_hierarchy[obj]:
            self._add_armature_meshes(child)

    def _convert_armature(self, obj: bpy.types.Object):

        if len(obj.data.bones) == 0:
            raise SAIOUserException("Armature has no bones")

        self._output.armature_object = obj

        root_bones = [bone for bone in obj.pose.bones if bone.parent is None]

        parent_index = -1
        if len(root_bones) > 1 and self._auto_root:
            parent_index = self._create_root_node()

        for bone in root_bones:
            self._create_node_from_bone(bone, parent_index)

        self._add_armature_meshes(obj)

    ################################################################

    def assemble(self, objects: set[bpy.types.Object], instance_object: bpy.types.Object | None) -> ModelData:
        self._output = ModelData()

        self._evaluate_object_hierarchy(objects)

        if instance_object is not None:
            self._base_matrix = instance_object.matrix_world.copy()
        else:
            self._base_matrix = Matrix.Identity(4)

        if len(self._root_nodes) == 1:
            root = self._root_nodes[0]
            if root.type == 'ARMATURE':
                self._base_matrix = self._base_matrix @ root.matrix_world
                self._convert_armature(root)
            else:
                self._create_node_from_object(root, -1)

        elif self._auto_root:
            self._create_root_node()
            for root in self._root_nodes:
                self._create_node_from_object(root, 0)

        else:
            for root in self._root_nodes:
                self._create_node_from_object(root, -1)

        return self._output