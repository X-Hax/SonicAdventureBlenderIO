import bpy

from bpy.props import (
    BoolProperty,
    StringProperty,
    EnumProperty
)

from .base_operators import SAIOBaseFileSaveOperator
from ...exceptions import SAIOUserException, SAIODevException

from ...external import SAIONET
from ...exporting import o_object_manager, o_modelset, o_model, o_mesh
from ...utility import progress_console
from ...utility.draw import col_prop

class ExportOperator(SAIOBaseFileSaveOperator):
    bl_options = {'PRESET', 'UNDO'}

    def export(self, context: bpy.types.Context):
        return {'CANCELLED'}

    def _execute(self, context: bpy.types.Context):
        with SAIONET.load():

            self.setup(context)

            progress_console.cleanup()
            progress_console.start("Exporting")
            result = self.export(context)
            progress_console.end()

            return result

    def _invoke(self, context, event):
        self.directory_mode = True
        return super()._invoke(context, event)

    def setup(self, contex: bpy.types.Context):
        pass

    def draw(self, context):
        self.layout.use_property_split = True
        self.layout.use_property_decorate = False


class ExportObjectSelectionOperator(ExportOperator):

    use_selection: BoolProperty(
        name='Selected Objects',
        description='Export selected objects only',
        default=False
    )

    use_visible: BoolProperty(
        name='Visible Objects',
        description='Export visible objects only',
        default=False
    )

    use_active_collection: BoolProperty(
        name='Active Collection',
        description='Export objects in the active collection only',
        default=False
    )

    use_active_scene: BoolProperty(
        name='Active Scene',
        description='Export active scene only',
        default=True
    )

    collection: StringProperty(
        name="Source Collection",
        description="Export only objects from this collection (and its children)",
        default="",
    )

    @classmethod
    def poll(cls, context: bpy.types.Context):
        return context.mode == 'OBJECT'

    def draw_panel_include(self, layout: bpy.types.UILayout):
        header, body = layout.panel(
            "SAIO_export_include", default_closed=False)
        header.label(text="Include")

        if body:
            col = body.column(heading="Limit to", align=True)
            col.prop(self, "use_selection")
            col.prop(self, "use_visible")
            col.prop(self, "use_active_collection")
            col.prop(self, "use_active_scene")

        return body

    def draw(self, context: bpy.types.Context):
        super().draw(context)

        # Are we inside the File browser?
        if context.space_data.type == 'FILE_BROWSER':
            self.draw_panel_include(self.layout)

    def setup(self, context):
        super().setup(context)
        
        self.object_manager = o_object_manager.ObjectManager()

        if len(self.collection) > 0:
            collection = bpy.data.collections[self.collection]
            self.object_manager.collect_objects_from_collections([ collection ])

        else:
            self.object_manager.collect_objects(
                context,
                self.use_selection,
                self.use_visible,
                self.use_active_collection,
                self.use_active_scene
            )

        if len(self.object_manager.base_objects) == 0:
            raise SAIOUserException("No objects marked for export!")


class ExportModelBaseOperator(ExportObjectSelectionOperator):

    apply_modifiers: BoolProperty(
        name="Apply modifiers",
        description="Apply modifiers before exporting",
        default=True
    )

    apply_poses: BoolProperty(
        name="Apply poses",
        description="Apply armature poses before exporting",
        default=False
    )

    bone_orientation: EnumProperty(
        name="Bone Orientation",
        description="Bone orientation to export with",
        items=(
            ('DEFAULT', "Default", "Export bones with the default orientation (the same as objects)"),
            ('XZ', "XZ", "Export bones with XZ orientation")
        ),
        default='DEFAULT'
    )

    auto_root: BoolProperty(
        name="Automatic root",
        description=(
            "Creates a root on export when the objects to export are not in a"
            " shared hierarchy"
        ),
        default=True
    )

    rotation_mode: EnumProperty(
        name="Rotation mode",
        description="How rotations should be exported",
        items=(
            ("XYZ", "XYZ Euler", "Use XYZ ordered euler angles"),
            ("ZYX", "ZYX Euler", "Use ZYX ordered euler angles"),
            ("QUAT", "Quaternion", "Use quaternions")
        ),
        default='XYZ'
    )

    ensure_positive_euler_angles: BoolProperty(
        name="Ensure positive euler angles",
        description="Ensure that all exported euler rotation angles are positive.",
        default=True
    )

    force_sort: BoolProperty(
        name="Force sort by name",
        description=(
            "Blender doesnt sort bones or objects by name, although this may be desired"
            " in certain scenarios. This ensure the all outputs are in a specific order"),
        default=False
    )

    def draw_panel_nodes(self, layout: bpy.types.UILayout):
        header, body = layout.panel(
            "SAIO_export_nodes", default_closed=True)
        header.label(text="Nodes")

        if body:
            body.use_property_split = True
            col_prop(body, self, "apply_poses")
            col_prop(body, self, "auto_root")
            body.prop(self, "rotation_mode")
            col_prop(body, self, "ensure_positive_euler_angles")
            col_prop(body, self, "force_sort")

        return body

    def draw_panel_geometry(self, layout: bpy.types.UILayout):
        header, body = layout.panel(
            "SAIO_export_geometry", default_closed=True)
        header.label(text="Geometry")

        if body:
            body.use_property_split = True
            col_prop(body, self, "apply_modifiers")

        return body

    def draw(self, context: bpy.types.Context):
        super().draw(context)
        self.draw_panel_nodes(self.layout)
        self.draw_panel_geometry(self.layout)

    def setup(self, context):
        super().setup(context)

        self.model_set_manager = o_modelset.ModelSetManager(
            self.apply_modifiers,
            self.apply_poses,
            False
        )

        self.model_set_manager.register_objects(
            self.object_manager.all_objects
        )

        self.model_converter = o_model.ModelAssembler(
            self.apply_poses,
            self.auto_root,
            self.bone_orientation,
            self.force_sort,
            True
        )

        self.mesh_converter = o_mesh.MeshExporter(
            context
        )