import bpy
from mathutils import Matrix
from copy import copy

from .o_object_manager import ObjectManager, check_is_collection_instance
from .o_modelset import ModelSetManager, ModelSet
from .o_mesh import MeshExporter
from .o_transform import bpy_to_c_matrix

from ..register.property_groups.mesh_properties import MESH_DATA_TYPES
from ..register.property_groups.level_model_properties import SAIO_LevelModel
from ..register.property_groups.scene_properties import SAIO_Scene
from ..register.property_groups.level_properties import SAIO_Level

from ..external import util, enums, CLevelModel, CNode, CMeshConversionInfo, CLevel
from ..utility import general

class LevelExporter:

    _context: bpy.types.Context
    _object_manager: ObjectManager
    _model_set_manager: ModelSetManager
    _mesh_converter: MeshExporter

    _rotation_mode: str
    _force_sort: bool
    _correct_names: bool

    _level_model_objects: list[tuple[bpy.types.Object, bpy.types.Object | None]]
    _model_sets: list[ModelSet]

    _meshes: list[CMeshConversionInfo]
    _level_models: list[CLevelModel]
    _visual_model_count: int

    def __init__(
            self,
            context: bpy.types.Context, 
            object_manager: ObjectManager, 
            model_set_manager: ModelSetManager,
            mesh_converter: MeshExporter,
            rotation_mode: str,
            force_sort: bool,
            correct_names: bool):

        self._context = context
        self._object_manager = object_manager
        self._model_set_manager = model_set_manager
        self._mesh_converter = mesh_converter

        self._rotation_mode = rotation_mode
        self._force_sort = force_sort
        self._correct_names = correct_names

    def _collect_model_objects(self):
        for root, objects in self._object_manager.object_trees.items():

            if check_is_collection_instance(root):
                trees = self._object_manager.collection_trees[root.instance_collection]
                instance_object = root
            else:
                trees = { root: objects }
                instance_object = None
                
            for root, objects in trees.items():
                geometry_type = SAIO_LevelModel.evaluate_geometry_type(root)
                if geometry_type[0] == 'ANIMATED':
                    continue

                tree_objects = [root, *objects]
                for obj in tree_objects:
                    if obj.type in MESH_DATA_TYPES:
                        self._level_model_objects.append((obj, instance_object))

        if self._force_sort:
            self._level_model_objects.sort(key=lambda x: x[1].name + "_" + x[0].name if x[1] is not None else x[0].name)

    def _correct_name(self, name: str):
        if not self._correct_names:
            return name
        else:
            return general.remove_digit_prefix(name)

    def _setup_level_models(self):
        is_basic = self._context.scene.saio_scene.internal_file_format in {'BASIC', 'BASICDX'}

        if not is_basic:
            visual_level_models: list[CLevelModel] = []
            collision_level_models: list[CLevelModel] = []

        for obj, instance_obj in self._level_model_objects:
            model_set = self._model_set_manager.obj_mesh_mapping.get(obj)

            try:
                index = self._model_sets.index(model_set)
            except ValueError:
                index = len(self._model_sets)
                self._model_sets.append(model_set)

            name = self._correct_name(obj.name)
            transform = obj.matrix_world

            if instance_obj is not None:
                name = self._correct_name(instance_obj.name) + '__' + name
                transform = instance_obj.matrix_world @ transform

            level_model: SAIO_LevelModel = obj.saio_level_model
            saio_node = obj.saio_node

            c_level_model = CLevelModel(
                node=CNode(
                    label=self._correct_name(obj.name),
                    parent_index=-1,
                    transform=bpy_to_c_matrix(transform),
                    no_animate = saio_node.no_animate,                      
                    no_morph = saio_node.no_morph,                          
                    clip = saio_node.clip,                                  
                    cache_rotation = saio_node.cache_rotation,              
                    apply_cached_rotation = saio_node.apply_cached_rotation,                    
                ),
                mesh_index=index,
                blockbit=level_model.blockbit,
            )

            if is_basic:
                c_level_model.surface_attributes = level_model.sa1_surface_attributes
                self._level_models.append(c_level_model)
            else:
                if level_model.sa2_collision_surface_attribute_0:
                    c_level_model.surface_attributes = level_model.sa2_collision_surface_attributes
                    collision_level_models.append(c_level_model)

                if level_model.sa2_visual_surface_attribute_31 or not level_model.sa2_collision_surface_attribute_0:
                    if level_model.sa2_collision_surface_attribute_0:
                        c_level_model = copy(c_level_model)
                    c_level_model.surface_attributes = level_model.sa2_visual_surface_attributes
                    visual_level_models.append(c_level_model)

        if not is_basic:
            self._level_models.extend(visual_level_models)
            self._level_models.extend(collision_level_models)
            self._visual_model_count = len(visual_level_models)
        else:
            self._visual_model_count = 0

    def _convert_model_sets(self):
        matrix = Matrix.Identity(4)
        for model_set in self._model_sets:
            self._meshes.append(self._mesh_converter.convert(model_set, matrix, None))

    def convert(self):
        self._level_model_objects = []
        self._model_sets = []
        self._meshes = []
        self._level_models = []

        self._collect_model_objects()
        self._setup_level_models()
        self._convert_model_sets()

        saio_scene: SAIO_Scene = self._context.scene.saio_scene
        level: SAIO_Level = saio_scene.level

        return CLevel(
            name=level.name,
            author=saio_scene.author,
            description=saio_scene.description,
            format=enums.FORMAT.index(saio_scene.internal_file_format),
            rotation_mode=enums.ROTATION_MODE.index(self._rotation_mode),
            
            models=util.as_array(self._level_models, CLevelModel),
            models_size=len(self._level_models),
            visual_count=self._visual_model_count,
            
            meshes=util.as_array(self._meshes, CMeshConversionInfo),
            meshes_size=len(self._meshes),

            draw_distance=level.draw_distance,
            texture_file_name=level.tex_file_name,
            texture_list_address=level.tex_list_pointer
        )

