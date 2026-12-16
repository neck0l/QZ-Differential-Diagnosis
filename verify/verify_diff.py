"""Compare every decoded base export against its patched counterpart and save the diff lines.

The diff output (build/verify_diffs.json) is consumed by verify_expected.py, which
whitelists the property paths that the mod is allowed to touch.
"""
import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)
for _p in (_HERE, _REPO):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from deepdiff import diff
import paths as P


def main():
    all_diffs = {}
    patched_files = sorted(os.listdir(P.DECODED_PATCHED))
    if not patched_files:
        raise SystemExit('no decoded exports in ' + P.DECODED_PATCHED)
    for fn in patched_files:
        a = json.load(open(os.path.join(P.DECODED_BASE, fn), encoding='utf-8-sig'))
        b = json.load(open(os.path.join(P.DECODED_PATCHED, fn), encoding='utf-8-sig'))
        d = diff(a, b, maxout=400)
        all_diffs[fn[:-5]] = d
        cats = {}
        for line in d:
            p = line.split(':')[0]
            toks = [t for t in p.replace('[', '.').replace(']', '').split('.') if t and not t.isdigit()]
            key = '.'.join(toks[:6]) if toks else p
            cats[key] = cats.get(key, 0) + 1
        print('%-34s diffs=%3d :: %s' % (fn[:-5], len(d), '; '.join('%s(%d)' % (k, v) for k, v in list(cats.items())[:6])))
    json.dump(all_diffs, open(os.path.join(P.BUILD, 'verify_diffs.json'), 'w'), indent=1)
    print('total assets with diffs:', sum(1 for v in all_diffs.values() if v), 'without:', [k for k, v in all_diffs.items() if not v])


if __name__ == '__main__':
    main()
