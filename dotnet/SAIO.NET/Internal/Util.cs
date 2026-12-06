using SA3D.Modeling.File.MetaData.Blocks;
using System;
using System.Collections.Generic;
using System.Text;

namespace SAIO.NET.Internal
{
	internal static class Util
	{
		public static readonly ToolMetaDataBlock ToolMetaDataBlock = new()
		{
			Value = $"SAIO {typeof(Util).Assembly.GetName().Version}"
		};
	}
}
