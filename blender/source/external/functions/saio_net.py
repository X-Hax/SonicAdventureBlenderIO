# !!! GENERATED USING SAIO.NET.Utils !!!
# Please do not touch manually!
import ctypes
from .. import nettypes, structs

FUNCTIONS = {
    "free_all": (
        None,
        None,
        "NO ERROR CHECK",
    ),
    "set_wchar_size": (
        (
            ctypes.c_int,
        ),
        None,
        "NO ERROR CHECK",
    ),
    "error_get": (
        None,
        ctypes.c_wchar_p,
        "NO ERROR CHECK",
    ),
    "matrix_multiply": (
        (
            nettypes.CMatrix,
            nettypes.CMatrix,
        ),
        nettypes.CMatrix,
    ),
    "matrix_invert": (
        (
            ctypes.POINTER(nettypes.CMatrix),
        ),
        ctypes.c_bool,
    ),
    "matrix_create_translation": (
        (
            nettypes.CVector3,
        ),
        nettypes.CMatrix,
    ),
    "matrix_create_rotation": (
        (
            nettypes.CVector3,
        ),
        nettypes.CMatrix,
    ),
    "matrix_create_from_quaternion": (
        (
            nettypes.CQuaternion,
        ),
        nettypes.CMatrix,
    ),
    "matrix_create_scale": (
        (
            nettypes.CVector3,
        ),
        nettypes.CMatrix,
    ),
    "matrix_decompose": (
        (
            nettypes.CMatrix,
            ctypes.POINTER(nettypes.CVector3),
            ctypes.POINTER(nettypes.CQuaternion),
            ctypes.POINTER(nettypes.CVector3),
        ),
        None,
    ),
    "matrix_to_euler": (
        (
            nettypes.CMatrix,
        ),
        nettypes.CVector3,
    ),
    "quaternion_create_from_rotation_matrix": (
        (
            nettypes.CMatrix,
        ),
        nettypes.CQuaternion,
    ),
    "texturename_read_file": (
        (
            ctypes.c_wchar_p,
        ),
        structs.CArray,
    ),
    "texturename_write_file": (
        (
            ctypes.c_wchar_p,
            ctypes.POINTER(ctypes.c_wchar_p),
            ctypes.c_int,
        ),
        None,
    ),
    "texture_read_archive_file": (
        (
            ctypes.c_wchar_p,
        ),
        structs.CTextureSet,
    ),
    "texture_import_pack": (
        (
            ctypes.c_wchar_p,
        ),
        structs.CTextureSet,
    ),
    "texture_write_archive_file": (
        (
            ctypes.POINTER(structs.CTextureSet),
            ctypes.c_wchar_p,
        ),
        None,
    ),
    "texture_export_pack": (
        (
            ctypes.POINTER(structs.CTextureSet),
            ctypes.c_wchar_p,
        ),
        None,
    ),
    "material_get_hash": (
        (
            ctypes.POINTER(structs.CMaterial),
        ),
        ctypes.c_int,
    ),
    "model_read_files": (
        (
            ctypes.POINTER(ctypes.c_wchar_p),
            ctypes.c_int,
        ),
        structs.CArray,
    ),
    "model_write_file": (
        (
            ctypes.c_wchar_p,
            ctypes.POINTER(structs.CModel),
            ctypes.c_bool,
            structs.CMeshConverterParameters,
        ),
        None,
    ),
    "level_read_files": (
        (
            ctypes.POINTER(ctypes.c_wchar_p),
            ctypes.c_int,
        ),
        structs.CArray,
    ),
    "level_write_file": (
        (
            ctypes.c_wchar_p,
            ctypes.POINTER(structs.CLevel),
            structs.CMeshConverterParameters,
        ),
        None,
    ),
}
