from typing import Iterable
import bpy

from ..register.property_groups.mesh_properties import MESH_DATA_TYPES

def scene_chunk_settings_from_objects(
        scene: bpy.types.Scene, 
        objects: Iterable[bpy.types.Object]):

    type_counts: dict[tuple[str, bool], int] = {}
    for obj in objects:
        if obj.type in MESH_DATA_TYPES and obj.data.saio_mesh.override_chunk_output:
            key = (obj.data.saio_mesh.chunk_vertex_type, obj.data.saio_mesh.volume_mesh)
            current = type_counts.get(key, 0)
            type_counts[key] = current + 1

    if len(type_counts) == 0:
        return

    maximum = max(type_counts.items(), key=lambda item: item[1])[0]
    scene.saio_scene.chunk_vertex_type = maximum[0]
    scene.saio_scene.volume_mesh = maximum[1]

    for obj in objects:
        if (obj.type in MESH_DATA_TYPES 
            and obj.data.saio_mesh.override_chunk_output):

            key = (obj.data.saio_mesh.chunk_vertex_type, obj.data.saio_mesh.volume_mesh)
            if key == maximum:
                obj.data.saio_mesh.override_chunk_output = False

