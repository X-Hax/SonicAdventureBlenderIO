import bpy

from bpy.props import (
    BoolProperty,
    StringProperty,
    EnumProperty,
    FloatProperty
)

from .base_operators import SAIOBaseFileSaveOperator
from ...exceptions import SAIOUserException, SAIODevException

from ...external import SAIONET, CMeshConverterParameters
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

    apply_modifiers: BoolProperty(
        name="Apply modifiers",
        description="Apply modifiers before exporting",
        default=True
    )

    split_weighted: BoolProperty(
        name="Split weighted",
        description="Whether to split weighted meshes into per-node segments if the target format does not support weights",
        default=True
    )

    use_meta_weights: BoolProperty(
        name="Use meta-weights",
        description="Whether to use metadata weights when exporting basic meshes",
        default=True
    )

    high_precision_weights: BoolProperty(
        name="High precision weights",
        description="Use 16 bit weights instead of 8 bit weights when exporting to chunk",
        default=False
    )

    merge_vertices: BoolProperty(
        name="Merge vertices",
        description="Merge vertices that are close together than a specified distance",
        default=True
    )

    vertex_merge_distance: FloatProperty(
        name="Vertex merge distance",
        description="Distance between vertices below which they should be merged",
        min=0,
        max=1,
        default=0.001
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

    def draw_panel_geometry(self, layout: bpy.types.UILayout, context: bpy.types.Context):
        header, body = layout.panel(
            "SAIO_export_geometry", default_closed=True)
        header.label(text="Geometry")

        if body:
            body.use_property_split = True
            col_prop(body, self, "apply_modifiers")

            if context.scene.saio_scene.internal_file_format in {'BASIC', 'BASICDX'}:
                col_prop(body, self, "use_meta_weights")

            if context.scene.saio_scene.internal_file_format == 'CHUNK':
                col_prop(body, self, "high_precision_weights")
            else:
                col_prop(body, self, "split_weighted")

            col_prop(body, self, "merge_vertices")
            body.prop(self, "vertex_merge_distance")

        return body

    def draw(self, context: bpy.types.Context):
        super().draw(context)
        self.draw_panel_nodes(self.layout)
        self.draw_panel_geometry(self.layout, context)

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

        self.converter_parameters = CMeshConverterParameters(
            split_weighted=self.split_weighted,
            use_meta_weights=self.use_meta_weights,
            high_precision_weights=self.high_precision_weights,
            merge_vertices=self.merge_vertices,
            vertex_merge_distance=self.vertex_merge_distance,
        )