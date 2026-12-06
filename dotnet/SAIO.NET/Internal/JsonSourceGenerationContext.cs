using SA3D.Common.JsonConverters;
using SA3D.Modeling.Convert;
using SA3D.Modeling.Convert.Weighted;
using SA3D.Modeling.Mesh.Chunk;
using SA3D.Modeling.ObjectData;
using SA3D.Modeling.Structs;
using System.Numerics;
using System.Text.Json.Serialization;

namespace SAIO.NET.Internal
{
	[JsonSourceGenerationOptions(
		WriteIndented = true,
		Converters = [
			typeof(Matrix4x4JsonConverter),
			typeof(QuaternionJsonConverter),
			typeof(Vector2JsonConverter),
			typeof(Vector3JsonConverter),
			typeof(Vector4JsonConverter),

			typeof(JsonStringEnumConverter<VertexChunkType>)
		],
		DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull
	)]
	[JsonSerializable(typeof(MeshConversionInfo[]))]
	[JsonSerializable(typeof(WeightedMesh[]))]
	[JsonSerializable(typeof(WeightedVertex[]))]
	[JsonSerializable(typeof(WeightedCorner[][]))]
	[JsonSerializable(typeof(WeightedMaterial[]))]
	[JsonSerializable(typeof(Vector2))]
	[JsonSerializable(typeof(Vector3))]
	[JsonSerializable(typeof(Vector4))]
	[JsonSerializable(typeof(Color))]
	[JsonSerializable(typeof(Quaternion))]
	[JsonSerializable(typeof(Matrix4x4))]
	[JsonSerializable(typeof(Node[]))]
	[JsonSerializable(typeof(VertexChunkType))]
	[JsonSerializable(typeof(float[]))]
	[JsonSerializable(typeof(int[]))]
	internal partial class JsonSourceGenerationContext : JsonSerializerContext
	{
	}
}
