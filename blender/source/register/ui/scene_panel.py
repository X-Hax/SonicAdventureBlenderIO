import bpy

from . import chunk_panel
from .base_panel import PropertiesPanel

from ..property_groups.scene_properties import SAIO_Scene

from ...utility.draw import col_prop


class SAIO_PT_Scene(PropertiesPanel):
    bl_label = "SAIO Settings"
    bl_context = "scene"

    @staticmethod
    def draw_chunk_output_properties(
            layout: bpy.types.UILayout,
            scene_properties: SAIO_Scene):

        header, body = layout.panel("saio_scene_chunk")
        header.label(text="Chunk Output")
        if not body:
            return

        body.use_property_split = True
        body.use_property_decorate = False

        if scene_properties.scene_type == 'MDL':
            col_prop(body, scene_properties, "chao_chunk")
            col_prop(body, scene_properties, "volume_mesh")
            body.separator(type="LINE")

        chunk_panel.draw_chunk_vertex_panel(body, scene_properties)
        body.separator(type="LINE")
        chunk_panel.draw_chunk_polygon_panel(body, scene_properties)

    @staticmethod
    def draw_scene_properties(
            layout: bpy.types.UILayout,
            scene: bpy.types.Scene):
        scene_properties: SAIO_Scene = scene.saio_scene

        layout.use_property_split = True
        layout.use_property_decorate = False

        layout.prop(scene_properties, "author")
        layout.prop(scene_properties, "description")

        split = layout.split(factor=0.4)
        split.alignment = 'RIGHT'
        split.label(text="Scene format")
        row = split.row()
        row.prop(scene_properties, "file_format", text="")
        row.prop(scene_properties, "scene_type", text="")

        if scene_properties.internal_file_format == 'CHUNK':
            SAIO_PT_Scene.draw_chunk_output_properties(
                layout,
                scene_properties
            )


    def draw_panel(self, context):
        SAIO_PT_Scene.draw_scene_properties(
            self.layout,
            context.scene
        )
