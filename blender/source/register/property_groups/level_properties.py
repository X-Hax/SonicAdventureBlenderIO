import bpy
from bpy.props import (
    IntProperty,
    FloatProperty,
    StringProperty,
)

def _get_tex_list_pointer_hex(data: any):
    return f"{data.tex_list_pointer:08X}"

def _set_tex_list_pointer_hex(data: any, value: str):
    try:
        data.tex_list_pointer = int(value, 16)
    except:
        pass

class SAIO_Level(bpy.types.PropertyGroup):
    name: StringProperty(
        name="Name",
        description=(
            "The label for the landtable in the file."
            " If empty, the filename will be used"
        ),
        default=""
    )

    draw_distance: FloatProperty(
        name="Draw Distance",
        description=(
            "How far the camera has to be away"
            " from an object to render (only sa2lvl)"
        ),
        default=3000
    )

    tex_file_name: StringProperty(
        name="Texture Filename",
        description=(
            "The name of the texture file specified"
            " in the landtable info (lvl format)"
        ),
        default=""
    )

    tex_list_pointer: IntProperty(
        name="Texture List Pointer",
        description="Used for when replacing a stage and its textures",
        subtype="UNSIGNED",
        default=0
    )

    tex_list_pointer_hex: StringProperty(
        name="Texture List Pointer (hexadecimal)",
        description="Used for when replacing a stage and its textures",
        get=_get_tex_list_pointer_hex,
        set=_set_tex_list_pointer_hex
    )