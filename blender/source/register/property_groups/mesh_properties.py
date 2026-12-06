import bpy
from bpy.props import (
    BoolProperty,
    EnumProperty,
    PointerProperty,
    StringProperty
)

from .chunk_properties import ChunkProperties

MESH_DATA_TYPES = {'MESH', 'CURVE', 'TEXTCURVE', 'SURFACE'}

class SAIO_Mesh(bpy.types.PropertyGroup, ChunkProperties):

    normals_mode: EnumProperty(
        name="Normals mode",
        description="Determines whether normals are included in export",
        items=(
            ('AUTO', "Automatic", "Only includes normals if no vertex color is present"),
            ('INCLUDE', "Include", "Always include normals in the export"),
            ('EXCLUDE', "Exclude", "Never include normals in the export"),
        ),
        default="AUTO"
    )

    color_mode: EnumProperty(
        name="Color mode",
        description="Determines whether vertex colors are included in export",
        items=(
            ('AUTO', "Automatic", "Automatically includes vertex colors if the mesh has them"),
            ('INCLUDE', "Include", "Always include vertex colors in the export"),
            ('EXCLUDE', "Exclude", "Never include vertex colors in the export"),
        ),
        default="AUTO"
    )

    no_bounds: BoolProperty(
        name="No Bounds",
        description=(
            "Disable calculation of mesh bounds on export."
            " Effectively disables frustrum culling of the mesh ingame"
            " (does not affect weighted models)"
        ),
        default=False
    )

    ##################################################

    override_chunk_output: BoolProperty(
            name="Override Output Type",
            description="Enables manually setting the output type, instead of using the export type settings",
            default=False
    )

    chunk_vertex_attributes: StringProperty(
        name="Vertex user attribute container",
        description="Name of the blender attribute container for vertex user attributes"
    )

    chunk_polygon_attributes_1: StringProperty(
        name="Polygon attribute 1 container",
        description="Name of the blender attribute container for the first set of per-polygon attributes"
    )

    chunk_polygon_attributes_2: StringProperty(
        name="Polygon attribute 2 container",
        description="Name of the blender attribute container for the second set of per-polygon attributes"
    )

    chunk_polygon_attributes_3: StringProperty(
        name="Polygon attribute 3 container",
        description="Name of the blender attribute container for the third set of per-polygon attributes"
    )

    @classmethod
    def register(cls):
        bpy.types.Mesh.saio_mesh = PointerProperty(type=cls)
        bpy.types.Curve.saio_mesh = PointerProperty(type=cls)
        bpy.types.TextCurve.saio_mesh = PointerProperty(type=cls)
        bpy.types.SurfaceCurve.saio_mesh = PointerProperty(type=cls)