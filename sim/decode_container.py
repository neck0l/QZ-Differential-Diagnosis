"""Decode the freshly built container against the base paks for QA and simulation.

Runs CueTool (CUE4Parse) with the built DifferentialDiagnosis container mounted
over the base Paks and writes decoded exports to work/qz/audit/decoded_container/.
Requires build/pkglist.txt, written by verify/verify_decode.py during build_all.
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


def main():
    key = P.aes_key()
    if not os.path.exists(P.PKGLIST):
        raise SystemExit('missing %s; run build/build_all.py first (it writes pkglist.txt)' % P.PKGLIST)

    stage = os.path.join(P.AUDIT, 'stage')
    if os.path.exists(stage):
        shutil.rmtree(stage)
    os.makedirs(stage)
    for f in (P.PATCH_NAME + '.pak', P.PATCH_NAME + '.ucas', P.PATCH_NAME + '.utoc'):
        src = os.path.join(P.ZEN, f)
        if not os.path.exists(src):
            raise SystemExit('missing built file: ' + src + ' (run build/build_all.py first)')
        shutil.copyfile(src, os.path.join(stage, f))
    for f in ('global.utoc', 'global.ucas'):
        src = os.path.join(P.BASEP, f)
        if not os.path.exists(src):
            raise SystemExit('missing base file: ' + src)
        shutil.copyfile(src, os.path.join(stage, f))

    if os.path.exists(P.AUDIT_DECODED):
        shutil.rmtree(P.AUDIT_DECODED)
    rows = sum(1 for l in open(P.PKGLIST, encoding='utf-8') if l.strip())
    r = subprocess.run(
        [P.DOTNET, P.CUETOOL_DLL, P.BASEP, key, 'dumpmanyover', P.PKGLIST, P.AUDIT_DECODED, P.JMAP, stage],
        capture_output=True, text=True,
    )
    print('\n'.join(l for l in r.stdout.splitlines() if 'patch override' in l or 'done' in l or l.startswith('FAIL') or l.startswith('ERROR')))
    if r.returncode != 0 or ('dumpmanyover done ok=%d fail=0' % rows) not in r.stdout:
        print((r.stdout + r.stderr)[-1200:])
        return 1
    print('decoded container exports:', len(os.listdir(P.AUDIT_DECODED)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
