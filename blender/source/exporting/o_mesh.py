import bpy
from mathutils import Matrix

from ..external import CMeshConversionInfo
from .o_modelset import ModelSet

class MeshExporter:
    _context: bpy.types.Context

    def __init__(
            self,
            context: bpy.types.Context):

        self._context = context
        

    def convert(
            self,
            model_set: ModelSet,
            model_matrix: Matrix,
            weighted: bool) -> CMeshConversionInfo:

        return CMeshConversionInfo()