import bpy

from ..register.property_groups.material_properties import SAIO_Material
from ..register.property_groups.ginja_material_properties import SAIO_Material_Ginja
from ..external import enums, CMaterial, CVector4, CVector3, CGinjaTexGenParameter, CGinjaTevStageParameter
from ..utility.texture_manager import TexlistManager

DEFAULT_MATERIAL = CMaterial(
    diffuse=CVector4(1,1,1,1),
    specular=CVector3(1,1,1),
    specular_exponent=11,
    ambient=CVector4(1,1,1,1),
    use_texture=True,
    texture_index=0,
    clamp_u=False,
    clamp_v=False,
    mirror_u=False,
    mirror_v=False,
    environment_mapping=False,
    texcoord_precision_level=0,
    texture_filter_mode=1, # Bilinear
    anisotropic_filtering=False,
    mipmap_distance_multiplier=1.0,
    alpha_mode=0, # Opaque
    source_blend_mode=4, # SrcAlpha
    destination_blend_mode=5, #SrcAlphaInverted
    double_sided=False,
    ignore_lighting=False,
    ignore_ambient=False,
    ignore_specular=False,
    flat_shading=False,
    ginja_tev_stage_parameter=CGinjaTevStageParameter(
        tev_stage=0,
        tex_coord=0,
        tex_map=0,
        color_channel=4, # Color0A0 
    ),
    ginja_tex_gen_parameter=CGinjaTexGenParameter(
        tex_coord=0,
        tex_gen_type=1, # Matrix2x4
        tex_gen_source=4, # TexCoord0
        matrix_id=10 # Identity
    ),
    ginja_use_vertex_color_for_diffuse=True,
    ginja_use_vertex_color_for_ambient=False,
    ginja_texture_slot=0,
    polygon_attribute_count=0,
    force_include_texture_coordinates=False
)

def _get_texture_id(
        material: bpy.types.Material,
        texlist_manager: TexlistManager):

    try:
        texture_node: bpy.types.ShaderNodeTexImage \
            = material.node_tree.nodes["SAIO Texture"]

        if texture_node.image is not None:
            texlist = texlist_manager.get_material_texlist(material)

            for i, tex in enumerate(texlist.textures):
                if tex.image == texture_node.image:
                    return i

    except Exception:
        pass

    return material.saio_material.texture_id

def convert_material(material: bpy.types.Material, texlist_manager: TexlistManager):

    if material is None:
        return DEFAULT_MATERIAL

    props: SAIO_Material = material.saio_material
    ginja: SAIO_Material_Ginja = props.ginja_properties

    texture_id = _get_texture_id(material, texlist_manager)
    dc = props.diffuse
    sc = props.specular
    ac = props.ambient

    return CMaterial(
        diffuse=CVector4(dc[0], dc[1], dc[2], dc[3]),
        specular=CVector3(sc[0], sc[1], sc[2]),
        specular_exponent=props.specular_exponent,
        ambient=CVector4(ac[0], ac[1], ac[2], ac[3]),
        use_texture=props.use_texture,
        texture_index=texture_id,
        clamp_u=props.clamp_u,
        clamp_v=props.clamp_v,
        mirror_u=props.mirror_u,
        mirror_v=props.mirror_v,
        environment_mapping=props.texturing_mode == 'ENV',
        texcoord_precision_level=props.uv_precision_level,
        texture_filter_mode=enums.TEXTURE_FILTER_MODE.index(props.texture_filtering),
        anisotropic_filtering=props.anisotropic_filtering,
        mipmap_distance_multiplier=props.mipmap_distance_multiplier,
        alpha_mode=enums.ALPHA_MODE.index(props.alpha_mode),
        source_blend_mode=enums.BLEND_MODE.index(props.source_blendmode),
        destination_blend_mode=enums.BLEND_MODE.index(props.destination_blendmode),
        double_sided=props.double_sided,
        ignore_lighting=props.ignore_lighting,
        ignore_ambient=props.ignore_ambient,
        ignore_specular=props.ignore_specular,
        flat_shading=props.rendering_model == 'FLAT',

        ginja_tev_stage_parameter=CGinjaTevStageParameter(
            tev_stage=ginja.tevstg_stage,
            tex_coord=ginja.tevstg_tex_coord,
            tex_map=ginja.tevstg_tex_map,
            color_channel=enums.GINJA_COLOR_CHANNEL.index(ginja.tevstg_color_channel)
        ),

        ginja_tex_gen_parameter=CGinjaTexGenParameter(
            tex_coord=ginja.texgen_tex_coord,
            tex_gen_type=enums.GINJA_TEXGEN_TYPE.index(ginja.texgen_type),
            tex_gen_source=enums.GINJA_TEXGEN_SOURCE.index(ginja.texgen_source),
            matrix_id=enums.GINJA_MATRIX_ID.index(ginja.texgen_matrix_id),
        ),

        ginja_use_vertex_color_for_diffuse=ginja.vertex_color_for_diffuse,
        ginja_use_vertex_color_for_ambient=ginja.vertex_color_for_ambient,
        
        # polygon_attribute_count= TODO
        force_include_texture_coordinates=props.force_include_uvs
    )