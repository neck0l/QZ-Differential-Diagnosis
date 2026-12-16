"""Package the built container into a ready-to-upload NexusMods zip.

The archive contains the three container files under a single top-level
DifferentialDiagnosis/ folder so players can drop it straight into
QZSim/Content/Paks/.

Usage:
  python build/package_release.py [--version 1.0] [--out dist]
"""
import argparse
import hashlib
import os
import sys
import zipfile

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)
import paths as P


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--version', default='1.0')
    ap.add_argument('--out', default=os.path.join(_REPO, 'dist'))
    args = ap.parse_args()

    files = [P.PATCH_NAME + ext for ext in ('.pak', '.utoc', '.ucas')]
    missing = [f for f in files if not os.path.exists(os.path.join(P.ZEN, f))]
    if missing:
        raise SystemExit('missing built files in %s: %s (run build/build_all.py first)' % (P.ZEN, missing))

    os.makedirs(args.out, exist_ok=True)
    zpath = os.path.join(args.out, 'QZ-Differential-Diagnosis-v%s.zip' % args.version)
    with zipfile.ZipFile(zpath, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for fn in files:
            src = os.path.join(P.ZEN, fn)
            zi = zipfile.ZipInfo('DifferentialDiagnosis/' + fn, date_time=(2026, 12, 16, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            with open(src, 'rb') as f:
                z.writestr(zi, f.read())

    print('wrote', zpath, os.path.getsize(zpath), 'bytes')
    print('sha256', sha256(zpath))
    with zipfile.ZipFile(zpath) as z:
        for info in z.infolist():
            print('  %-58s %8d bytes' % (info.filename, info.file_size))
    print('--- source files ---')
    for fn in files:
        p = os.path.join(P.ZEN, fn)
        print('  %-30s %8d bytes  sha256 %s' % (fn, os.path.getsize(p), sha256(p)))


if __name__ == '__main__':
    main()
