import bpy
from bpy.props import (
    EnumProperty,
    StringProperty,
    BoolProperty,
    PointerProperty
)

from .texture_properties import SAIO_TextureList
from .texturename_properties import SAIO_TextureNameList
from .chunk_properties import ChunkProperties
from .level_properties import SAIO_Level

from ...utility.general import get_addon_preferences

_FILE_FORMATS = (
    ("BASIC", "Basic", ""),
    ("BASICDX", "Basic (DX)", ""),
    ("CHUNK", "Chunk", ""),
    ("GINJA", "Ginja", "")
)

_FILE_FORMATS_NO_GINJA = _FILE_FORMATS[:-1]

_FILE_FORMAT_LUT = {}
for index, item in enumerate(_FILE_FORMATS):
    _FILE_FORMAT_LUT[item[0]] = index

def _get_file_format_items(saio_scene, context: bpy.types.Context):
    pref = get_addon_preferences(context)
    if pref.enable_ginja or saio_scene.internal_file_format == 'GINJA':
        return _FILE_FORMATS
    else:
        return _FILE_FORMATS_NO_GINJA
    
def _get_file_format(saio_scene):
    return _FILE_FORMAT_LUT[saio_scene.internal_file_format]

def _set_file_format(saio_scene, value):
    saio_scene.internal_file_format = _get_file_format_items(saio_scene, bpy.context)[value][0]

class SAIO_Scene(bpy.types.PropertyGroup, ChunkProperties):
    author: StringProperty(
        name="Author",
        description="The creator of this file",
        default="",
    )

    description: StringProperty(
        name="Description",
        description="A Description of the file contents",
        default="",
    )

    internal_file_format: EnumProperty(
        name="File format (internal)",
        description="Determines the file output format",
        items=_FILE_FORMATS,
        default="CHUNK"
    )

    file_format: EnumProperty(
        name="Scene format",
        description="Determines the file output format",
        items=_get_file_format_items,
        get=_get_file_format,
        set=_set_file_format
    )

    scene_type: EnumProperty(
        name="Scene type",
        description="Enables specific SAIO tools for the scene.",
        items=[
            ("MDL", "Model", "Model file"),
            ("LVL", "Level", "Level file"),
            #("EVR", "SA2 Event Root", "SA2 Event root/base scene"),
            #("EVC", "SA2 Event Scene", "SA2 Event cut/sub scene"),
        ],
        default="MDL"
    )

    chao_chunk: BoolProperty(
        name="Chao Chunk",
        description="Whether the chunk models are chao chunk models (Vertex colors are formatted differently)",
        default=False
    )

    level: PointerProperty(
        type=SAIO_Level,
        name="Level"
    )
    
    texture_world: PointerProperty(
        type=bpy.types.World,
        name="Texture list storage"
    )

    texturename_world: PointerProperty(
        type=bpy.types.World,
        name="Texturename list storage",
    )

    @classmethod
    def register(cls):
        bpy.types.Scene.saio_scene = bpy.props.PointerProperty(type=cls)

    @property
    def texture_list(self) -> SAIO_TextureList | None:
        if self.texture_world is None:
            return None
        return self.texture_world.saio_texture_list

    @property
    def texturename_list(self) -> SAIO_TextureNameList | None:
        if self.texturename_world is None:
            return None
        return self.texturename_world.saio_texturename_list

    @staticmethod
    def check_is_level(context: bpy.types.Context | None = None):
        if context is None:
            context = bpy.context

        if context.scene.saio_scene.scene_type != 'LVL':
            return "Scene is not marked as a level"

        return None