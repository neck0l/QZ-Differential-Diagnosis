"""Stage 2 of the build: rewrite every edited UAPI JSON back to a legacy .uasset/.uexp pair.

Uses the patched UAssetAPI fork through UAssetTool (see tools/README.md).
"""
import os, glob, subprocess, shutil, json, sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)
import paths as P

LEG_IN = P.LEG_IN; LEG_OUT = P.LEG_OUT
EDITED = P.EDITED_JSON
DLL = P.UASSETTOOL_DLL
JMAP = P.JMAP
ENV = dict(os.environ)
ENV['DOTNET_CLI_TELEMETRY_OPTOUT'] = '1'

# map asset name -> relative dir in legacy_in
rel_by_asset = {}
for root, dirs, files in os.walk(LEG_IN):
    for f in files:
        if f.endswith('.uasset'):
            rel_by_asset[f[:-7]] = os.path.relpath(root, LEG_IN)

if os.path.exists(LEG_OUT): shutil.rmtree(LEG_OUT)
ok = 0; fail = []
for jf in sorted(glob.glob(os.path.join(EDITED, '*.json'))):
    asset = os.path.basename(jf)[:-5]
    rel = rel_by_asset[asset]
    out_dir = os.path.join(LEG_OUT, rel); os.makedirs(out_dir, exist_ok=True)
    out_ua = os.path.join(out_dir, asset + '.uasset')
    r = subprocess.run(['dotnet', DLL, 'fromjson', jf, out_ua, 'VER_UE5_6', JMAP], capture_output=True, text=True, env=ENV)
    if r.returncode == 0 and os.path.exists(out_ua):
        ok += 1
    else:
        fail.append((asset, r.stdout[-500:], r.stderr[-500:]))
print('fromjson ok:', ok, 'fail:', len(fail))
for f in fail[:5]: print('FAIL', f)
if fail: sys.exit(1)
# verify count of assets and uexp pairs
ua = glob.glob(os.path.join(LEG_OUT, '**', '*.uasset'), recursive=True)
uexp = glob.glob(os.path.join(LEG_OUT, '**', '*.uexp'), recursive=True)
print('legacy_out uasset:', len(ua), 'uexp:', len(uexp))
