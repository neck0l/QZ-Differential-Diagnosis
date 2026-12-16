using System;
using System.IO;
using UAssetAPI;
using UAssetAPI.UnrealTypes;
using UAssetAPI.Unversioned;

class Program
{
    static int Main(string[] args)
    {
        // usage:
        //   UAssetTool tojson <in.uasset> <out.json> <VER> <jmap>
        //   UAssetTool rewrite <in.uasset> <out.uasset> <VER> <jmap>    (load + Write unchanged, for roundtrip test)
        //   UAssetTool fromjson <in.json> <out.uasset> <VER> <jmap>
        try
        {
            string mode = args.Length > 0 ? args[0] : "";
            if (mode == "tojson")
            {
                var ver = ParseVer(args[3]);
                var maps = new Usmap(args[4]);
                var asset = new UAsset(args[1], ver, maps);
                string json = asset.SerializeJson(Newtonsoft.Json.Formatting.Indented);
                File.WriteAllText(args[2], json);
                Console.WriteLine("OK wrote " + args[2] + " bytes=" + json.Length);
                return 0;
            }
            if (mode == "rewrite")
            {
                var ver = ParseVer(args[3]);
                var maps = new Usmap(args[4]);
                var asset = new UAsset(args[1], ver, maps);
                asset.Write(args[2]);
                Console.WriteLine("OK rewrote " + args[2]);
                return 0;
            }
            if (mode == "fromjson")
            {
                var maps = new Usmap(args[4]);
                UAsset asset;
                using (var sr = new FileStream(args[1], FileMode.Open))
                {
                    asset = UAsset.DeserializeJson(sr);
                }
                asset.Mappings = maps;
                asset.Write(args[2]);
                Console.WriteLine("OK wrote " + args[2]);
                return 0;
            }
            Console.WriteLine("unknown mode");
            return 2;
        }
        catch (Exception ex)
        {
            Console.WriteLine("ERROR: " + ex);
            return 1;
        }
    }

    static EngineVersion ParseVer(string s)
    {
        if (Enum.TryParse(s, out EngineVersion v)) return v;
        throw new Exception("bad version " + s);
    }
}
