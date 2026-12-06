import os
from ctypes import pointer
from bpy.props import StringProperty, BoolProperty

from .base_export_operators import ExportModelBaseOperator

from ..property_groups.scene_properties import SAIO_Scene

from ...external import SAIONET, enums
from ...exceptions import SAIODevException

from ...exporting.o_level import LevelExporter

class SAIO_OT_Export_Model(ExportModelBaseOperator):
    bl_idname = "saio.export_model"
    bl_label = "Sonic Adv. model (.*mdl/.nj)"
    bl_description = "Exports scene or selected items to an *mdl file."

    filter_glob: StringProperty(
        default="*.sa1mdl;*.sadxmdl;*.sa2mdl;*.sa2bmdl;*.nj;",
        options={'HIDDEN'},
    )

    nj_file: BoolProperty(
        name="NJ File",
        description="Export as an NJ file",
        default=False
    )

    def get_filename_ext(self, context):
        file_type = context.scene.saio_scene.internal_file_format

        if self.nj_file:
            if file_type == 'GINJA':
                return '.gj'    
            else:
                return '.nj'
        elif file_type == 'BASIC':
            return ".sa1mdl"
        elif file_type == 'BASICDX':
            return ".sadxmdl"
        elif file_type == 'CHUNK':
            return ".sa2mdl"
        elif file_type == 'GINJA':
            return ".sa2bmdl"
        else:
            raise SAIODevException("Invalid file format")

    def export(self, context):
        super().export(context)

        self.model_set_manager.evaluate_begin(context)
        model_data = self.model_converter.assemble(self.object_manager.all_objects, None)
        
        export_data = model_data.convert_mesh_data(
            self.model_set_manager,
            self.mesh_converter
        )

        self.model_set_manager.evaluate_end()

        saio_scene: SAIO_Scene = context.scene.saio_scene

        export_data.name = os.path.splitext(os.path.basename(self.filepath))[0]
        export_data.author = saio_scene.author
        export_data.description = saio_scene.description
        export_data.format = enums.FORMAT.index(saio_scene.internal_file_format)
        export_data.chao_chunk = saio_scene.chao_chunk
        export_data.rotation_mode = enums.ROTATION_MODE.index(self.rotation_mode)

        SAIONET.model_write_file(self.filepath, pointer(export_data), self.nj_file, self.converter_parameters)

        return {'FINISHED'}

class SAIO_OT_Export_Level(ExportModelBaseOperator):
    bl_idname = "saio.export_level"
    bl_label = "Sonic Adv. level (.*lvl)"
    bl_description = "Exports scene or selected items to an *lvl file."

    filter_glob: StringProperty(
        default="*.sa1lvl;*.sadxlvl;*.sa2lvl;*.sa2blvl;",
        options={'HIDDEN'},
    )

    def get_filename_ext(self, context):
        file_type = context.scene.saio_scene.internal_file_format

        if file_type == 'BASIC':
            return ".sa1lvl"
        elif file_type == 'BASICDX':
            return ".sadxlvl"
        elif file_type == 'CHUNK':
            return ".sa2lvl"
        elif file_type == 'GINJA':
            return ".sa2blvl"
        else:
            raise SAIODevException("Invalid file format")

    def export(self, context):
        super().export(context)

        self.model_set_manager.evaluate_begin(context)
        
        level_converter = LevelExporter(
            context,
            self.object_manager,
            self.model_set_manager,
            self.mesh_converter,
            self.rotation_mode,
            self.force_sort,
            True
        )

        export_data = level_converter.convert()
        
        self.model_set_manager.evaluate_end()

        SAIONET.level_write_file(self.filepath, pointer(export_data), self.converter_parameters)

        return {'FINISHED'}