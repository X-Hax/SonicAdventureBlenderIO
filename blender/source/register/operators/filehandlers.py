import bpy
from . import import_operators, export_operators

from bpy_extras.io_utils import poll_file_object_drop

class SAIO_FH_Model(bpy.types.FileHandler):
    bl_idname = "SAIO_FH_model"
    bl_label = "Sonic Adv. Model (.*mdl/.nj)"
    bl_import_operator = import_operators.SAIO_OT_Import_Model.bl_idname
    bl_export_operator = export_operators.SAIO_OT_Export_Model.bl_idname
    bl_file_extensions = ".sa1mdl;.sadxmdl;.sa2mdl;.sa2bmdl;.nj;.gj"

    @classmethod
    def poll_drop(cls, context):
        return poll_file_object_drop(context)


class SAIO_FH_Level(bpy.types.FileHandler):
    bl_idname = "SAIO_FH_level"
    bl_label = "Sonic Adv. Level (.*lvl)"
    bl_import_operator = import_operators.SAIO_OT_Import_Level.bl_idname
    bl_export_operator = export_operators.SAIO_OT_Export_Level.bl_idname
    bl_file_extensions = ".sa1lvl;.sadxlvl;.sa2lbl;.sa2blvl"

    @classmethod
    def poll_drop(cls, context):
        return poll_file_object_drop(context)