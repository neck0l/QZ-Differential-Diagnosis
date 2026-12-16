# Helper tools

These small .NET 10 console tools wrap the two libraries the pipeline depends on.

## UAssetTool

Wrapper around UAssetAPI for converting between legacy `.uasset` files and
UAssetAPI JSON, used by `tools/prepare_inputs.py` and `build/build_stage2.py`.

```
dotnet UAssetTool.dll tojson   <in.uasset> <out.json>   <VER> <jmap>
dotnet UAssetTool.dll rewrite  <in.uasset> <out.uasset> <VER> <jmap>
dotnet UAssetTool.dll fromjson <in.json>   <out.uasset> <VER> <jmap>
```

Setup:

```powershell
git clone https://github.com/atenfyr/UAssetAPI.git tools/UAssetAPI
git -C tools/UAssetAPI checkout 05910ba8f6d278201120e10d87adbb06dfb3a097
git -C tools/UAssetAPI apply ../patches/uassetapi-name-count.patch
dotnet build tools/UAssetTool/UAssetTool.csproj -c Debug
```

`UAssetAPI/` is third-party source and is gitignored, as are `bin/` and `obj/`.

The patch in `patches/uassetapi-name-count.patch` adds one line to
`UAsset.WriteData`:

```csharp
this.NamesReferencedFromExportDataCount = this.nameMapIndexList.Count;
```

Without it, assets whose name map grows during editing (new FName strings for
role tags, symptom tags or weight keys) are written with a stale name count and
`retoc to-zen` truncates the legacy name map when converting to Zen.

## CueTool

Wrapper around CUE4Parse 1.2.2.202612 for independent decoding of the base and
patched containers:

```
CueTool <paksDir> <aesKey|-> dumpmanyover <pkgListFile> <outDir> <jmap> [patchDir]
CueTool <paksDir> <aesKey|-> dump <packagePath> <outFile> <jmap>
CueTool <paksDir> <aesKey|-> list <substring>
```

Build with `dotnet build tools/CueTool/CueTool.csproj -c Debug`. If CUE4Parse
asks for the Oodle runtime when decoding, copy `oo2core_9_win64.dll` from your
own game installation next to the built `CueTool.dll`. The DLL is proprietary
and is not part of this repository (`.gitignore` excludes `*.dll`).

## prepare_inputs.py

Runs `retoc to-legacy -f <asset>` for each of the 66 target assets against your
own base Paks and then `UAssetTool tojson` to produce the UAPI JSON inputs under
`work/qz/`. Requires `QZ_AES_KEY` and a mappings file (`QZ_JMAP`).
