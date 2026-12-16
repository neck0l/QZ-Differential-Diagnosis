"""Extract the base-game inputs the build pipeline needs, from your own game copy.

For each of the 66 target assets this:
  1. extracts the original legacy .uasset/.uexp from the base Paks with retoc
     into work/qz/legacy_probe/<asset>/QZSim/Content/...
  2. dumps the asset to UAssetAPI JSON with UAssetTool (tojson) into
     work/qz/json/uapi/<asset>_uapi.json

You still need to supply the QZSim mappings file yourself at work/qz/QZSim.jmap
(or set QZ_JMAP); it is not part of this repository.

Usage:
  set QZ_AES_KEY=...            (PowerShell: $env:QZ_AES_KEY="...")
  python tools/prepare_inputs.py [--force]
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)
for _p in (_REPO, os.path.join(_REPO, 'sim'), os.path.join(_REPO, 'build')):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import paths as P
import variants

CHI_DAYS = ['DAY_Chicago%02d' % i for i in range(1, 27)]          # DAY_Chicago27 has no queue
MIA_DAYS = ['DAY_Miami%02d' % i for i in range(1, 15)]            # DAY_Miami15 has no queue
END_DAYS = ['DAY_EndlessChikago_intro'] + ['DAY_EndlessChikago_%d' % i for i in range(1, 8)] + ['DAY_EndlessChikago_Repeat']
COMPANY_ASSETS = ['DA_CompanyChicago', 'DA_CompanyMiami', 'DA_CompanyEndlessChicago']


def target_assets():
    model = json.load(open(os.path.join(P.MODEL_DIR, 'baseline_model.json'), encoding='utf-8'))
    symptoms = [model['symptoms'][t]['name'] for t in variants.NEW13_FLAT]
    return symptoms + ['DA_Generator'] + COMPANY_ASSETS + CHI_DAYS + MIA_DAYS + END_DAYS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--force', action='store_true', help='re-extract assets that already exist')
    ap.add_argument('--only', action='append', metavar='ASSET', help='restrict to a named asset (repeatable)')
    args = ap.parse_args()

    key = P.aes_key()
    for label, p in (('base Paks directory (QZ_BASE_PAKS)', P.BASEP), ('mappings file (QZ_JMAP)', P.JMAP),
                     ('UAssetTool.dll (QZ_UASSETTOOL)', P.UASSETTOOL_DLL)):
        if not os.path.exists(p):
            raise SystemExit('%s not found: %s' % (label, p))

    os.makedirs(P.LEGACY_DIR, exist_ok=True)
    os.makedirs(P.UAPI_DIR, exist_ok=True)
    assets = target_assets()
    if args.only:
        unknown = sorted(set(args.only) - set(assets))
        if unknown:
            raise SystemExit('not a target asset: ' + ', '.join(unknown))
        assets = [a for a in assets if a in set(args.only)]
    print('target assets:', len(assets))

    done = skipped = 0
    for n, asset in enumerate(assets, 1):
        out_dir = os.path.join(P.LEGACY_DIR, asset)
        uapi_json = os.path.join(P.UAPI_DIR, asset + '_uapi.json')
        if not args.force and os.path.exists(uapi_json) and glob.glob(os.path.join(out_dir, 'QZSim', 'Content', '**', asset + '.uasset'), recursive=True):
            skipped += 1
            continue
        if os.path.exists(out_dir):
            shutil.rmtree(out_dir)
        r = subprocess.run(
            [P.RETOC, '-a', key, 'to-legacy', P.BASEP, out_dir, '-f', asset,
             '--no-shaders', '--no-script-objects', '--version', 'UE5_7'],
            capture_output=True, text=True,
        )
        hits = glob.glob(os.path.join(out_dir, 'QZSim', 'Content', '**', asset + '.uasset'), recursive=True)
        if r.returncode != 0 or len(hits) != 1:
            print('FAIL extract', asset, '|', (r.stdout + r.stderr).strip()[-300:])
            sys.exit(1)
        r = subprocess.run(
            [P.DOTNET, P.UASSETTOOL_DLL, 'tojson', hits[0], uapi_json, 'VER_UE5_6', P.JMAP],
            capture_output=True, text=True, env=dict(os.environ, DOTNET_CLI_TELEMETRY_OPTOUT='1'),
        )
        if r.returncode != 0 or not os.path.exists(uapi_json):
            print('FAIL tojson', asset, '|', (r.stdout + r.stderr).strip()[-300:])
            sys.exit(1)
        done += 1
        if n % 10 == 0 or n == len(assets):
            print('  [%d/%d] %s' % (n, len(assets), asset))
    print('extracted:', done, 'skipped (already present):', skipped)


if __name__ == '__main__':
    main()
