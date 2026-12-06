import bpy

from ..property_groups.chunk_properties import ChunkProperties, WEIGHTED_VERTEX_CHUNKS, USER_ATTRIBUTE_VERTEX_CHUNKS

from ...utility.draw import col_prop

def draw_chunk_vertex_panel(
        layout: bpy.types.UILayout,
        chunk_properties: ChunkProperties):

    col_prop(layout, chunk_properties, "volume_mesh")
    layout.separator(type="LINE")

    layout.prop(chunk_properties, "chunk_vertex_contents")

    if chunk_properties.chunk_vertex_contents != 'AUTO':
        layout.prop(chunk_properties, "chunk_vertex_format")
    
    nonweight_layout = layout.column()
    nonweight_layout.active = chunk_properties.chunk_vertex_type == 'AUTO' or chunk_properties.chunk_vertex_type in WEIGHTED_VERTEX_CHUNKS
    col_prop(nonweight_layout, chunk_properties, "force_binary_weights")

def draw_chunk_polygon_panel(
        layout: bpy.types.UILayout,
        chunk_properties: ChunkProperties):

    layout.prop(chunk_properties, "chunk_polygon_attributes_mode")