import bpy

from .base_panel import PropertiesPanel

from ..property_groups.scene_properties import SAIO_Scene
from ..property_groups.level_properties import SAIO_Level


class SAIO_PT_Level(PropertiesPanel):
    bl_label = "SAIO Level"
    bl_context = "scene"

    @staticmethod
    def draw_level_properties(
            layout: bpy.types.UILayout,
            level_properties: SAIO_Level):

        layout.use_property_split = True
        layout.use_property_decorate = False

        layout.prop(level_properties, "name")
        layout.prop(level_properties, "draw_distance")

        layout.separator(factor=2)

        layout.prop(level_properties, "tex_file_name")
        layout.prop(level_properties, "tex_list_pointer_hex")

    # === overriden methods === #

    @classmethod
    def verify(cls, context: bpy.types.Context):
        return SAIO_Scene.check_is_level(context)

    def draw_panel(self, context):

        SAIO_PT_Level.draw_level_properties(
            self.layout,
            context.scene.saio_scene.level)
