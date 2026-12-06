import bpy
from mathutils import Matrix, Vector
from ctypes import c_float, c_int, pointer, POINTER


from . import o_material
from .o_modelset import ModelSet

from ..exceptions import SAIOUserException
from ..register.property_groups.mesh_properties import SAIO_Mesh
from ..external import SAIONET, util, enums, CMeshConversionInfo, CVertex, CVector3, CMaterial, CCorner, CVector2, CVector4
from ..utility.math_utils import get_normal_matrix
from ..utility.texture_manager import TexlistManager

DIFFUSE_DEFAULT = CVector4(1,1,1,1)
SPECULAR_DEFAULT= CVector4(0,0,0,1)

class MeshExporter:
    _context: bpy.types.Context
    _texlist_manager: TexlistManager

    _model_set: ModelSet
    _model_matrix: Matrix
    _node_list: list[tuple[str, Matrix]] | None

    _weight_group_indices: list[int]

    _result: CMeshConversionInfo

    def __init__(
            self,
            context: bpy.types.Context):

        self._context = context

        self._texlist_manager = TexlistManager()
        self._texlist_manager.evaluate_texlists(self._context.scene)

        self._model_set = None
        self._model_matrix = None
        self._node_list = None

        self._result = None

    def _setup_result(
            self,
            model_set: ModelSet,
            is_weighted: bool):
        
        result = CMeshConversionInfo()
        result.mesh.label = self._model_set.obj.name if self._model_set.is_object_mesh else self._model_set.obj.data.name

        saio_mesh: SAIO_Mesh = model_set.evaluated_mesh.saio_mesh

        if saio_mesh.color_mode == 'INCLUDE':
            result.has_diffuse_colors = True
            result.has_specular_colors = True
        elif saio_mesh.color_mode == 'AUTO':
            diffuse_candidates = [ca for ca in model_set.evaluated_mesh.color_attributes if ca.name.lower() != 'specular']
            result.has_diffuse_colors = len(diffuse_candidates) > 0
            result.has_specular_colors = len(diffuse_candidates) < len(model_set.evaluated_mesh.color_attributes)
        else:
            result.has_diffuse_colors = False
            result.has_specular_colors = False

        if saio_mesh.normals_mode == 'INCLUDE':
            result.has_normals = True
        elif saio_mesh.normals_mode == 'AUTO':
            result.has_normals = not result.has_diffuse_colors and not result.has_specular_colors
        else:
            result.has_normals = False

        result.no_bounds = saio_mesh.no_bounds

        if saio_mesh.override_chunk_output:
            chunk_vertex_type = saio_mesh.chunk_vertex_type
            binary_weights = saio_mesh.force_binary_weights
            result.volume_mesh = saio_mesh.volume_mesh
        else:
            saio_scene = self._context.scene.saio_scene
            chunk_vertex_type = saio_scene.chunk_vertex_type
            binary_weights = saio_scene.force_binary_weights
            result.volume_mesh = saio_scene.volume_mesh

        # this decision tree is horrible, but necessary. Don't give it too much thought,
        # this is like trying to pick the correct target from 4 to lock onto...
        if chunk_vertex_type == 'AUTO':
            if result.volume_mesh:
                chunk_vertex_type = 'BLANK'
            elif not result.has_normals:
                if result.has_specular_colors:
                    chunk_vertex_type = 'DIFF_SPEC_5'
                elif result.has_diffuse_colors:
                    chunk_vertex_type = 'DIFFUSE'
                else:
                    chunk_vertex_type = 'BLANK'
            else:
                if result.has_specular_colors:
                    if saio_mesh.normals_mode == 'INCLUDE':
                        chunk_vertex_type = 'NORMAL_DIFF_SPEC_5'
                    else:
                        chunk_vertex_type = 'DIFF_SPEC_5'
                elif result.has_diffuse_colors:
                    if saio_mesh.normals_mode == 'INCLUDE':
                        chunk_vertex_type = 'NORMAL_DIFFUSE'
                    else:
                        chunk_vertex_type = 'DIFF_SPEC_5'
                else:
                    chunk_vertex_type = 'NORMAL'

        result.chunk_vertex_type = enums.CHUNK_VERTEX_TYPE.index(chunk_vertex_type)
        if is_weighted and not binary_weights:
            try:
                # Types that support weights have two entries, where the second occurence
                # is the type value that supports weights, so we try and get that second index
                result.chunk_vertex_type = enums.CHUNK_VERTEX_TYPE.index(chunk_vertex_type, result.chunk_vertex_type + 1)
            except ValueError:
                # error if the type does not actually support weights, just ignore it
                pass

        self._result = result

    ################################################################
    # Bone/weight evaluation

    def _collect_deforming_bones(self) -> list[tuple[str, int]]:
        group_indices = set()

        for vertex in self._model_set.evaluated_mesh.vertices:
            for group in vertex.groups:
                if group.weight > 0:
                    group_indices.add(group.group)

        result = []
        node_names = [n[0] for n in self._node_list]

        for index in group_indices:
            bone_name = self._model_set.evaluated_object.vertex_groups[index].name
            try:
                if self._model_set.armature_deform_object.pose.bones[bone_name].bone.use_deform:
                    result.append((bone_name, index, node_names.index(bone_name)))
            except ValueError:
                continue

        result.sort(key=lambda db: db[2])

        return result

    def _compute_common_root_bone_name(self, deforming_bones: list[tuple[str, int]]):

        bones = self._model_set.armature_deform_object.pose.bones

        parent_indices: dict[bpy.types.Bone, int] = {}
        for bone_name, _ in self._node_list:
            parent_indices[bone_name] = 0

        for deforming_bone in deforming_bones:
            bone = bones[deforming_bone[0]]
            while bone is not None:
                parent_indices[bone.name] += 1
                bone = bone.parent

        target = len(deforming_bones)
        for bone_name, index in reversed(parent_indices.items()):
            if index == target:
                return bone_name

        return self._node_list[0][0]

    def _setup_weight_indices(self):
        deforming_bones = self._collect_deforming_bones()
        root_bone_name = self._compute_common_root_bone_name(deforming_bones)

        node_names = [n[0] for n in self._node_list]
        self._result.attached_node_index = node_names.index(root_bone_name)
        self._weight_group_indices = []
        weight_indices_map = []

        if deforming_bones[0][0] != root_bone_name:
            self._weight_group_indices.append(None)

        for deforming_bone in deforming_bones:
            self._weight_group_indices.append(deforming_bone[1])
            index = node_names.index(deforming_bone[0]) - self._result.attached_node_index
            if index != 0:
                weight_indices_map.append(index)           

        self._result.mesh.weight_node_index_map = util.as_array(weight_indices_map, c_int)
        self._result.mesh.weight_node_index_map_size = len(weight_indices_map)


    ################################################################
    # Vertices

    def _convert_vertices(self):

        vertices = []

        weight_groups: None | list[bpy.types.VertexGroup] = None
        if self._weight_group_indices is not None:
            position_matrix = self._node_list[self._result.attached_node_index][1].inverted_safe() @ self._model_matrix
            weight_groups = [self._model_set.evaluated_object.vertex_groups[group_index] if group_index is not None else None for group_index in self._weight_group_indices]
        else:
            position_matrix = self._model_matrix

        if self._result.has_normals:
            normals = [vert.normal for vert in self._model_set.evaluated_mesh.vertices]
            for loop in self._model_set.evaluated_mesh.loops:
                normals[loop.vertex_index] = loop.normal # last loop normal per vert should be enough
            normal_matrix = get_normal_matrix(position_matrix)
        else:
            nrm = Vector((0, 0, 1))
            normals = None        


        def get_weight(group, index):
            try:
                return group.weight(index)
            except:
                return 0

        for i, vertex in enumerate(self._model_set.evaluated_mesh.vertices):
            pos = position_matrix @ vertex.co

            if normals is not None:
                nrm = normal_matrix @ normals[i]

            weights = None
            if self._weight_group_indices is not None:
                weights = [get_weight(g, vertex.index) if g is not None else 0 for g in weight_groups]
                weight_sum = sum(weights)
                if weight_sum < 0.0001:
                    weights[0] = 1
                elif weight_sum < 0.9999 or weight_sum > 1.0001:
                    fac = 1 / weight_sum
                    weights = [w * fac for w in weights]

            vertices.append(CVertex(
                position=CVector3(pos.x, pos.z, -pos.y),
                normal=CVector3(nrm.x, nrm.z, -nrm.y),
                weights=None if weights is None else util.as_array(weights, c_float)
            ))

        self._result.mesh.vertices = util.as_array(vertices, CVertex)
        self._result.mesh.vertices_size = len(vertices)

    ################################################################
    # Polygons

    def _convert_polygons(self):
        polygons = []
        materials = []
        material_hashes = []
        polygon_accessor: list[tuple[list[CCorner], bool]] = []

        uv_map = self._model_set.evaluated_mesh.uv_layers.active
        specular_colors: bpy.types.ByteColorAttribute = self._model_set.evaluated_mesh.color_attributes.get("Specular", None)
        diffuse_colors: bpy.types.ByteColorAttribute = self._model_set.evaluated_mesh.color_attributes.get("Diffuse", None)
        if diffuse_colors is not None and self._model_set.evaluated_mesh.color_attributes.active is not specular_colors:
            diffuse_colors = self._model_set.evaluated_mesh.color_attributes.active

        for material in self._model_set.evaluated_mesh.materials:
            c_material = o_material.convert_material(material, self._texlist_manager)
            hash = SAIONET.material_get_hash(pointer(c_material))

            try:
                index = material_hashes.index(hash)
                polygon_list = polygons[index]
                
            except ValueError:
                materials.append(c_material)
                material_hashes.append(hash)
                polygon_list = []
                polygons.append(polygon_list)

            has_uv = uv_map is not None and (
                (c_material.use_texture and not c_material.environment_mapping) 
                or c_material.force_include_texture_coordinates
            )

            polygon_accessor.append((polygon_list, has_uv))

        for triangle in self._model_set.evaluated_mesh.loop_triangles:
            polygon_list, has_uv = polygon_accessor[triangle.material_index]
            for loop_index in triangle.loops:
                loop = self._model_set.evaluated_mesh.loops[loop_index]

                if has_uv:
                    uv = uv_map.data[loop_index].uv
                    tex_coord = CVector2(uv[0], 1 - uv[1])
                else:
                    tex_coord = CVector2(0, 0)

                def get_color(attribute, has_color, default):
                    if attribute is not None and has_color:
                        if attribute.domain == 'POINT':
                            color = attribute.data[loop.vertex_index]
                        elif attribute.domain == 'CORNER':
                            color = attribute.data[loop_index]
                        elif attribute.domain == 'FACE':
                            color = attribute.data[triangle.polygon_index]
                        else:
                            raise SAIOUserException(f"Color attribute \"{attribute.name}\" on mesh \"{self._model_set.obj.data.name}\" has invalid domain type \"{attribute.domain}\"!\nSupported domains are: POINT, CORNER, FACE")

                        c = color.color_srgb
                        return CVector4(c[0], c[1], c[2], c[3])
                    else:
                        return default

                diffuse = get_color(diffuse_colors, self._result.has_diffuse_colors, DIFFUSE_DEFAULT)
                specular = get_color(specular_colors, self._result.has_specular_colors, SPECULAR_DEFAULT)

                polygon_list.append(CCorner(
                    vertex_index=loop.vertex_index,
                    tex_coord=tex_coord,
                    diffuse=diffuse,
                    specular=specular
                ))

        result_polygons = []
        result_materials = []
        for polygon_list, material in zip(polygons, materials):
            if len(polygon_list) > 0:
                result_polygons.append(polygon_list)
                result_materials.append(material)

        self._result.mesh.materials = util.as_array(result_materials, CMaterial)
        self._result.mesh.triangle_sets = util.as_array([util.as_array(x, CCorner) for x in result_polygons], POINTER(CCorner))
        self._result.mesh.triangle_set_sizes = util.construct_array([len(x) for x in result_polygons], c_int)
        self._result.mesh.triangle_sets_size = len(result_polygons)

    ################################################################

    def convert(
            self,
            model_set: ModelSet,
            model_matrix: Matrix,
            node_list: list[tuple[str, Matrix]] | None) -> CMeshConversionInfo:

        self._model_set = model_set
        self._model_matrix = model_matrix
        self._node_list = node_list

        self._setup_result(model_set, node_list is not None)

        self._result.mesh.label = model_set.obj.name if model_set.is_object_mesh else model_set.obj.data.name

        if node_list is not None:
            self._setup_weight_indices()
        else:
            self._weight_group_indices = None

        self._convert_vertices()
        self._convert_polygons()

        return self._result