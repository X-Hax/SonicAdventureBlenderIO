import bpy

from .base_panel import PropertiesPanel
from . import chunk_panel 

from ..property_groups.scene_properties import SAIO_Scene
from ..property_groups.mesh_properties import SAIO_Mesh
from ..property_groups.chunk_properties import WEIGHTED_VERTEX_CHUNKS, USER_ATTRIBUTE_VERTEX_CHUNKS

from ...utility.draw import col_prop


class SAIO_PT_Mesh(PropertiesPanel):
    bl_label = "SAIO Mesh Properties"
    bl_context = "data"

    @staticmethod
    def draw_chunk_properties(
        layout: bpy.types.UILayout,
        scene_properties: SAIO_Scene,
        mesh_properties: SAIO_Mesh):

        header, body = layout.panel("saio_mesh_chunk")
        header.label(text="Chunk Output")
        if not body:
            return

        body.use_property_split = True
        body.use_property_decorate = False

        col_prop(body, mesh_properties, "override_chunk_output")

        type_layout = body.column()
        type_layout.active = mesh_properties.override_chunk_output

        col_prop(type_layout, mesh_properties, "volume_mesh")
        type_layout.separator(type="LINE")

        chunk_panel.draw_chunk_vertex_panel(type_layout, mesh_properties)

        if mesh_properties.override_chunk_output:
            chunk_vertex_type = mesh_properties.chunk_vertex_type
            chunk_polygon_attributes_mode = mesh_properties.chunk_polygon_attributes_mode
        else:
            chunk_vertex_type = scene_properties.chunk_vertex_type
            chunk_polygon_attributes_mode = scene_properties.chunk_polygon_attributes_mode

        vertex_user_attrib_layout = body.column()
        vertex_user_attrib_layout.active = chunk_vertex_type in USER_ATTRIBUTE_VERTEX_CHUNKS
        vertex_user_attrib_layout.prop(mesh_properties, "chunk_vertex_attributes")

        body.separator(type="LINE")

        attributes_mode_layout = body.column()
        attributes_mode_layout.active = mesh_properties.override_chunk_output
        chunk_panel.draw_chunk_polygon_panel(attributes_mode_layout, mesh_properties)

        body.prop(mesh_properties, "chunk_polygon_attributes_1")

        poly_attrib_2_layout = body.column()
        poly_attrib_2_layout.active = chunk_polygon_attributes_mode != 'MERGED_SINGLE'
        poly_attrib_2_layout.prop(mesh_properties, "chunk_polygon_attributes_2")

        poly_attrib_3_layout = body.column()
        poly_attrib_3_layout.active = chunk_polygon_attributes_mode != 'SINGLE_MERGED'
        poly_attrib_3_layout.prop(mesh_properties, "chunk_polygon_attributes_3")


    @staticmethod
    def draw_mesh_properties(
            layout: bpy.types.UILayout,
            scene_properties: SAIO_Scene,
            mesh_properties: SAIO_Mesh):

        layout.use_property_split = True
        layout.use_property_decorate = False

        layout.prop(mesh_properties, "normals_mode")
        layout.prop(mesh_properties, "color_mode")
        col_prop(layout, mesh_properties, "no_bounds")

        if scene_properties.internal_file_format == 'CHUNK':
            SAIO_PT_Mesh.draw_chunk_properties(layout, scene_properties, mesh_properties)


    # === overriden methods === #

    @classmethod
    def poll(cls, context):
        return cls.verify(context) is None

    @classmethod
    def verify(cls, context: bpy.types.Context):
        if context.active_object is None:
            return "No active object"

        if context.active_object.type != 'MESH':
            return "Active object not a mesh"

        return None

    def draw_panel(self, context):

        SAIO_PT_Mesh.draw_mesh_properties(
            self.layout,
            context.scene.saio_scene,
            context.active_object.data.saio_mesh)
            