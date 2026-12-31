import bpy
from bpy.props import BoolProperty, EnumProperty, IntProperty
from ...utility.draw import col_prop

class SAIO_AddonPreferences(bpy.types.AddonPreferences):
    bl_idname = '.'.join(__package__.split('.')[:3])

    use_ninja_vertex_type_names: BoolProperty(
        name="User NINJA vertex type names",
        description="Use original NINJA vertex type names (e.g. \"VN_D8\" instead of \"Normals, Diffuse (8888)\")",
        default=False
    )

    enable_ginja: BoolProperty(
        name="Enable Ginja features",
        description="Enables importing and exporting the ginja format",
        default=False
    )

    show_unknown_surface_attributes: BoolProperty(
        name="Show unknown surface attributes",
        description="Show unknown surface attributes for level models",
        default=False
    )

    multi_threading_mode: EnumProperty(
        name="Multi-threading mode",
        description="Whether and how to apply multi threading when e.g. exporting models",
        items=(
            ("AUTO", "Enabled - Automatic", "Use multi-threading. Automatically determine the number of thread to create"),
            ("LIMITED", "Enabled - Limited", "Use multi-threading. Limit the number threads to use (this can also be used to exceed the number of threads used by automatic)"),
            ("DISABLED", "Disabled", "Don't use multi-threading")
        ),
        default="AUTO"
    )

    multi_threading_limit: IntProperty(
        name="Multi-threading limit",
        description="The number of threads to limit processes to. This can also be used to exceed the number of threads used by automatic",
        min=2,
        soft_max=32,
        default=2
    )

    @property
    def dotnet_max_parallelism(self):
        if self.multi_threading_mode == 'AUTO':
            return -1
        elif self.multi_threading_mode == 'LIMITED':
            return self.multi_threading_limit
        else:
            return 0

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.separator(factor=0.5)

        col_prop(layout, self, "use_ninja_vertex_type_names")
        col_prop(layout, self, "enable_ginja")
        col_prop(layout, self, "show_unknown_surface_attributes")
        layout.separator(type="LINE")

        layout.prop(self, "multi_threading_mode")
        if self.multi_threading_mode == 'LIMITED':
            layout.prop(self, "multi_threading_limit")

        layout.separator(factor=0.5)
            