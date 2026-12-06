using SA3D.Modeling.ObjectData;
using SA3D.Modeling.ObjectData.Enums;
using SAIO.NET.Internal;
using System;
using System.Collections.Generic;
using System.Numerics;

namespace SAIO.NET.External.Structs
{
	public unsafe struct CNode
	{
		public char* label;
		public int parentIndex;
		public Matrix4x4 transform;

		public bool noAnimate;
		public bool noMorph;
		public bool clip;
		public bool cacheRotation;
		public bool applyCachedRotation;


		internal static CNode FromInternal(Node node, Dictionary<Node, int>? nodeIndexLut)
		{
			if(node.Parent != null && nodeIndexLut == null)
			{
				throw new NullReferenceException("No node lookup provided");
			}

			return new()
			{
				label = Allocate.AllocString(node.Label),
				parentIndex = node.Parent == null ? -1 : nodeIndexLut![node.Parent],
				transform = node.GetWorldMatrix(),

				noAnimate = node.NoAnimate,
				noMorph = node.NoMorph,
				clip = node.Clip,
				cacheRotation = node.CacheRotation,
				applyCachedRotation = node.ApplyCachedRotation
			};
		}

		internal static CNode* ArrayFromInternal(Node rootNode, out int resultSize)
		{
			Node[] nodes = rootNode.GetTreeNodes();

			CNode* result = Allocate.Alloc<CNode>(nodes.Length);
			resultSize = nodes.Length;

			Dictionary<Node, int> nodeIndexLut = [];

			for (int i = 0; i < nodes.Length; i++)
			{
				nodeIndexLut.Add(nodes[i], i);
				result[i] = FromInternal(nodes[i], nodeIndexLut);
			}

			return result;
		}

		internal readonly struct ToInternalContext
		{
			public readonly CNode[]? rawNodes;
			public readonly Node[]? nodes;
			public readonly RotationMode rotationMode;

			public ToInternalContext(CNode[]? rawNodes, Node[]? nodes, RotationMode rotationMode)
			{
				this.rawNodes = rawNodes;
				this.nodes = nodes;
				this.rotationMode = rotationMode;
			}
		}

		internal readonly Node ToInternal(ToInternalContext context)
		{
			Node result = new()
			{
				Label = Util.ToString(label) ?? throw new NullReferenceException("label is null"),
				NoAnimate = noAnimate,
				NoMorph = noMorph,
				UseQuaternionRotation = context.rotationMode == RotationMode.Quaternion,
				Clip = clip,
				CacheRotation = cacheRotation,
				ApplyCachedRotation = applyCachedRotation,
			};


			if(context.rotationMode == RotationMode.EulerZYX)
			{
				result.SetRotationZYX(true, RotationUpdateMode.Keep);
			}

			Matrix4x4 localMatrix;
			if(parentIndex != -1)
			{
				if(context.nodes == null)
				{
					throw new NullReferenceException("No node hierarchy provided");
				}

				Node parent = context.nodes[parentIndex];
				parent.AppendChild(result);
				parent.SkipChildren = false;
				Matrix4x4.Invert(context.rawNodes![parentIndex].transform, out localMatrix);
				localMatrix = transform * localMatrix;
			}
			else
			{
				localMatrix = transform;
			}

			Matrix4x4.Decompose(
				localMatrix,
				out Vector3 scale,
				out Quaternion quaternion,
				out Vector3 position
			);

			result.UpdateTransforms(position, quaternion, scale);

			result.NoPosition = position == Vector3.Zero;
			result.NoRotation = quaternion == Quaternion.Identity;
			result.NoScale = scale == Vector3.One;
			result.SkipDraw = true;
			result.SkipChildren = true;

			return result;
		}

		internal static Node ArrayToInternal(CNode* nodes, int nodesSize, RotationMode rotationMode)
		{
			Node[] resultNodes = new Node[nodesSize];
			ToInternalContext context = new(Util.ToArray(nodes, nodesSize), resultNodes, rotationMode);

			for(int i = 0; i < nodesSize; i++)
			{
				resultNodes[i] = nodes[i].ToInternal(context);
			}

			return resultNodes[0];
		}
	}
}
