"""Rebuild the full Differential Diagnosis container and run every verification gate.

Pipeline:
  1. build_mod.py        apply the design tables in variants.py to the 66 UAPI JSON inputs
  2. build_stage2.py     rewrite each edited JSON to legacy .uasset/.uexp via UAssetTool (UAssetAPI)
  3. retoc to-zen        convert the legacy tree into the IoStore container (DifferentialDiagnosis_P)
  4. retoc verify        verify container integrity
  5. verify_decode.py    decode base + patched containers with CUE4Parse (CueTool)
  6. verify_diff.py      structural diff of base vs patched decoded exports
  7. verify_expected.py  whitelist every diff line and assert exports/refs are intact
  8. verify_semantic.py  assert the patched assets match the design spec in variants.py

Requires QZ_AES_KEY plus the extracted inputs described in README.md.
Pass --skip-stage1 to reuse existing build/legacy_in and build/edited_json inputs.
"""
import os
import shutil
import subprocess
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)
import paths as P


def run(cmd, title, keep=10):
    print('=====', title)
    r = subprocess.run(cmd, capture_output=True, text=True)
    out = (r.stdout + '\n' + r.stderr).strip()
    lines = out.splitlines()
    if lines:
        print('\n'.join(lines[-keep:]))
    return r.returncode


def gate(cmd, title, keep=10):
    rc = run(cmd, title, keep=keep)
    if rc != 0:
        print('FAILED:', title)
        sys.exit(1)


def main():
    key = P.aes_key()
    if os.path.exists(P.ZEN):
        shutil.rmtree(P.ZEN)
    os.makedirs(P.ZEN)

    if '--skip-stage1' not in sys.argv:
        gate([sys.executable, os.path.join(P.REPO, 'build', 'build_mod.py')], 'stage1 edit json')
    gate([sys.executable, os.path.join(P.REPO, 'build', 'build_stage2.py')], 'stage2 fromjson')
    gate([P.RETOC, '-a', key, 'to-zen', P.LEG_OUT, P.ZEN_UTOC, '--version', 'UE5_7'], 'retoc to-zen')
    gate([P.RETOC, '-a', key, 'verify', P.ZEN_UTOC], 'retoc verify')
    gate([sys.executable, os.path.join(P.REPO, 'verify', 'verify_decode.py')], 'CUE4Parse decode base+patched')
    gate([sys.executable, os.path.join(P.REPO, 'verify', 'verify_diff.py')], 'deepdiff')
    gate([sys.executable, os.path.join(P.REPO, 'verify', 'verify_expected.py')], 'whitelist check')
    gate([sys.executable, os.path.join(P.REPO, 'verify', 'verify_semantic.py')], 'semantic parity')

    print()
    print('BUILD OK:', P.ZEN_UTOC)
    for fn in sorted(os.listdir(P.ZEN)):
        print('  %-34s %8d bytes' % (fn, os.path.getsize(os.path.join(P.ZEN, fn))))


if __name__ == '__main__':
    main()
