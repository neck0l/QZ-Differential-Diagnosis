using System;
using System.IO;
using System.Linq;
using CUE4Parse.FileProvider;
using CUE4Parse.MappingsProvider;
using CUE4Parse.MappingsProvider.Jmap;
using CUE4Parse.MappingsProvider.Usmap;
using CUE4Parse.UE4.Versions;
using Newtonsoft.Json;

class Program
{
    static int Main(string[] args)
    {
        // usage: CueTool <paksDir> <aesKeyHex|-> <cmd> ...
        // cmd: dump <packagePath> <outFile> [jmap|usmap]
        // cmd: list <substring>
        try
        {
            string paks = args[0];
            string key = args[1];
            string cmd = args[2];
            var ver = new VersionContainer(EGame.GAME_UE5_7);
            var provider = new DefaultFileProvider(paks, SearchOption.TopDirectoryOnly, ver, StringComparer.OrdinalIgnoreCase);
            provider.Initialize();
            if (key != "-")
            {
                provider.SubmitKey(new CUE4Parse.UE4.Objects.Core.Misc.FGuid(), new CUE4Parse.Encryption.Aes.FAesKey(key));
            }
            Console.WriteLine("files: " + provider.Files.Count);
            if (cmd == "dump" || cmd == "dumpover")
            {
                int off = cmd == "dumpover" ? 1 : 0;
                if (cmd == "dumpover")
                {
                    // args[3] = patch dir (contains the patch .utoc/.ucas + global.*), mounted at higher priority
                    string patchDir = args[3];
                    var p2 = new DefaultFileProvider(patchDir, SearchOption.TopDirectoryOnly, ver, StringComparer.OrdinalIgnoreCase);
                    p2.Initialize();
                    if (key != "-")
                        p2.SubmitKey(new CUE4Parse.UE4.Objects.Core.Misc.FGuid(), new CUE4Parse.Encryption.Aes.FAesKey(key));
                    var patchFiles = p2.Files.ToDictionary(kv => kv.Key, kv => kv.Value, StringComparer.OrdinalIgnoreCase);
                    provider.Files.AddFiles(patchFiles, 999999);
                    Console.WriteLine("patch override files: " + patchFiles.Count);
                }
                string pkgPath = args[3 + off];
                string outFile = args[4 + off];
                if (args.Length > 5 + off)
                {
                    ITypeMappingsProvider mp;
                    if (args[5 + off].EndsWith(".jmap", StringComparison.OrdinalIgnoreCase) || args[5 + off].EndsWith(".jmap.gz", StringComparison.OrdinalIgnoreCase))
                        mp = new JmapTypeMappingsProvider(args[5 + off], StringComparer.OrdinalIgnoreCase);
                    else
                        mp = new FileUsmapTypeMappingsProvider(args[5 + off], StringComparer.OrdinalIgnoreCase);
                    provider.MappingsContainer = mp;
                }
                var pkg = provider.LoadPackage(pkgPath);
                Console.WriteLine("package: " + pkg.GetType().Name + " exports=" + pkg.GetExports().Count());
                string json = JsonConvert.SerializeObject(pkg.GetExports(), Formatting.Indented, new JsonSerializerSettings { ReferenceLoopHandling = ReferenceLoopHandling.Ignore, TypeNameHandling = TypeNameHandling.Auto });
                File.WriteAllText(outFile, json);
                Console.WriteLine("wrote " + outFile + " len=" + json.Length);
            }
            else if (cmd == "dumpmany")
            {
                string listFile = args[3];
                string mapFile = args.Length > 4 ? args[4] : null;
                if (mapFile != null)
                {
                    ITypeMappingsProvider mp;
                    if (mapFile.EndsWith(".jmap", StringComparison.OrdinalIgnoreCase))
                        mp = new JmapTypeMappingsProvider(mapFile, StringComparer.OrdinalIgnoreCase);
                    else
                        mp = new FileUsmapTypeMappingsProvider(mapFile, StringComparer.OrdinalIgnoreCase);
                    provider.MappingsContainer = mp;
                }
                foreach (var line in File.ReadAllLines(listFile))
                {
                    if (string.IsNullOrWhiteSpace(line)) continue;
                    var parts = line.Split('|');
                    string pkgPath = parts[0].Trim();
                    string outFile = parts[1].Trim();
                    try
                    {
                        var pkg = provider.LoadPackage(pkgPath);
                        string json = JsonConvert.SerializeObject(pkg.GetExports(), Formatting.Indented, new JsonSerializerSettings { ReferenceLoopHandling = ReferenceLoopHandling.Ignore, TypeNameHandling = TypeNameHandling.Auto });
                        File.WriteAllText(outFile, json);
                        Console.WriteLine("OK " + pkgPath + " exports=" + pkg.GetExports().Count() + " len=" + json.Length);
                    }
                    catch (Exception ex)
                    {
                        Console.WriteLine("FAIL " + pkgPath + " :: " + ex.GetType().Name + ": " + ex.Message);
                    }
                }
            }
            else if (cmd == "dumpmanyover")
            {
                // args: paksDir key dumpmanyover <pkgListFile> <outDir> [jmap] [patchDir]
                string listFile = args[3];
                string outDir = args[4];
                if (args.Length > 5 && args[5] != "-")
                {
                    string mapFile = args[5];
                    ITypeMappingsProvider mp;
                    if (mapFile.EndsWith(".jmap", StringComparison.OrdinalIgnoreCase))
                        mp = new JmapTypeMappingsProvider(mapFile, StringComparer.OrdinalIgnoreCase);
                    else
                        mp = new FileUsmapTypeMappingsProvider(mapFile, StringComparer.OrdinalIgnoreCase);
                    provider.MappingsContainer = mp;
                }
                if (args.Length > 6 && Directory.Exists(args[6]))
                {
                    var p2 = new DefaultFileProvider(args[6], SearchOption.TopDirectoryOnly, ver, StringComparer.OrdinalIgnoreCase);
                    p2.Initialize();
                    if (key != "-")
                        p2.SubmitKey(new CUE4Parse.UE4.Objects.Core.Misc.FGuid(), new CUE4Parse.Encryption.Aes.FAesKey(key));
                    var patchFiles = p2.Files.ToDictionary(kv => kv.Key, kv => kv.Value, StringComparer.OrdinalIgnoreCase);
                    provider.Files.AddFiles(patchFiles, 999999);
                    Console.WriteLine("patch override files: " + patchFiles.Count);
                }
                Directory.CreateDirectory(outDir);
                int ok = 0, fail = 0;
                foreach (var line in File.ReadAllLines(listFile))
                {
                    if (string.IsNullOrWhiteSpace(line)) continue;
                    var parts = line.Split('|');
                    string pkgPath = parts[0].Trim();
                    string assetName = parts.Length > 1 ? parts[1].Trim() : pkgPath.Split('/').Last();
                    string outFile = Path.Combine(outDir, assetName + ".json");
                    try
                    {
                        var pkg = provider.LoadPackage(pkgPath);
                        string json = JsonConvert.SerializeObject(pkg.GetExports(), Formatting.Indented, new JsonSerializerSettings { ReferenceLoopHandling = ReferenceLoopHandling.Ignore, TypeNameHandling = TypeNameHandling.Auto });
                        File.WriteAllText(outFile, json);
                        ok++;
                    }
                    catch (Exception ex)
                    {
                        Console.WriteLine("FAIL " + pkgPath + " :: " + ex.GetType().Name + ": " + ex.Message);
                        fail++;
                    }
                }
                Console.WriteLine($"dumpmanyover done ok={ok} fail={fail}");
            }
            else if (cmd == "list")
            {
                string filt = args.Length > 3 ? args[3] : "";
                foreach (var f in provider.Files.Keys.Where(k => k.Contains(filt, StringComparison.OrdinalIgnoreCase)).OrderBy(k => k))
                    Console.WriteLine(f);
            }
            return 0;
        }
        catch (Exception ex)
        {
            Console.WriteLine("ERROR: " + ex);
            return 1;
        }
    }
}
