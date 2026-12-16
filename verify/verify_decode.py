"""Decode the 66 patched assets from the base paks and from the patched container.

Writes build/pkglist.txt, build/patch_stage/ and the two decoded export trees
build/decoded_base/ and build/decoded_patched/ (CUE4Parse via CueTool).
Pass --skip-dumps to reuse existing decoded trees.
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
    rows = P.build_pkglist()
    os.makedirs(P.BUILD, exist_ok=True)
    open(P.PKGLIST, 'w', encoding='utf-8').write('\n'.join(p + '|' + a for p, a in rows))
    print('packages:', len(rows))

    if os.path.exists(P.PATCH_STAGE):
        shutil.rmtree(P.PATCH_STAGE)
    os.makedirs(P.PATCH_STAGE)
    for f in ('global.utoc', 'global.ucas'):
        src = os.path.join(P.BASEP, f)
        if not os.path.exists(src):
            raise SystemExit('missing base file: ' + src)
        shutil.copyfile(src, os.path.join(P.PATCH_STAGE, f))
    for f in (P.PATCH_NAME + '.pak', P.PATCH_NAME + '.ucas', P.PATCH_NAME + '.utoc'):
        src = os.path.join(P.ZEN, f)
        if not os.path.exists(src):
            raise SystemExit('missing built file: ' + src + ' (run build/build_all.py first)')
        shutil.copyfile(src, os.path.join(P.PATCH_STAGE, f))

    if '--skip-dumps' in sys.argv:
        return 0

    failed = False
    for tag, extra in (('decoded_base', None), ('decoded_patched', P.PATCH_STAGE)):
        outdir = os.path.join(P.BUILD, tag)
        if os.path.exists(outdir):
            shutil.rmtree(outdir)
        cmd = [P.DOTNET, P.CUETOOL_DLL, P.BASEP, key, 'dumpmanyover', P.PKGLIST, outdir, P.JMAP]
        if extra:
            cmd.append(extra)
        r = subprocess.run(cmd, capture_output=True, text=True)
        lines = [l for l in r.stdout.splitlines() if ('patch override' in l or 'dumpmanyover done' in l or l.startswith('FAIL') or l.startswith('ERROR'))]
        print(tag, '::', ' | '.join(lines[:8]))
        if r.returncode != 0 or 'dumpmanyover done ok=%d fail=0' % len(rows) not in r.stdout:
            print('ERR', (r.stdout + r.stderr)[-1200:])
            failed = True
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
