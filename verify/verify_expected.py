"""Whitelist the structural diff between base and patched decoded exports.

Every changed line must fall inside a property path this mod intentionally edits:
symptom Levels, generator rule categories, day roles/count/pool/weights/curves,
or company weight maps/count curves. Export counts, export names/order and
property presence must stay identical for all 66 assets.
"""
import json
import os
import re
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)
import paths as P

SYMPTOM_RE = re.compile(r'^\[0\]\.Properties\.Levels: LIST LEN 1 vs 0$')
GEN_RE = re.compile(r'^\[43\]\.Properties\.Categories: LIST LEN 1 vs 2$')
DAY_RE = re.compile(r'^\[\d+\]\.Properties\.(RandQueue\.(Roles(\[\d+\])?(\.(Value|Key))?|CountRange\.[XY])|Symptoms(\.Value)?|Weights\.(Sections|Categories|Items)(\[\d+\])?(\.(Value|Key))?|SymptomsCountWeights\.EditorCurveData\.Keys(\[\d+\])?\.Value)(: |$)')
COMPANY_RE = re.compile(r'^\[0\]\.Properties\.BaseConfig\.(SymptomsCountWeights\.EditorCurveData\.Keys(\[\d+\])?\.Value|SymptomsWeights\.(Categories|Sections|Items)(\[\d+\])?(\.(Value|Key))?)(: |$)')
EXPECTED_COUNTS = {'symptom': 13, 'gen': 1, 'day': 49, 'company': 3}


def main():
    diffs = json.load(open(os.path.join(P.BUILD, 'verify_diffs.json'), encoding='utf-8'))
    base = P.DECODED_BASE
    patched = P.DECODED_PATCHED

    bad = []
    counts = {'symptom': 0, 'gen': 0, 'day': 0, 'company': 0}
    for asset, lines in diffs.items():
        if asset.startswith('DA_Symptom_'):
            counts['symptom'] += 1
            for line in lines:
                if not SYMPTOM_RE.match(line):
                    bad.append((asset, line))
        elif asset == 'DA_Generator':
            counts['gen'] += 1
            for line in lines:
                if not GEN_RE.match(line):
                    bad.append((asset, line))
        elif asset.startswith('DAY_'):
            counts['day'] += 1
            for line in lines:
                if not DAY_RE.match(line):
                    bad.append((asset, line))
        elif asset.startswith('DA_Company'):
            counts['company'] += 1
            for line in lines:
                if not COMPANY_RE.match(line):
                    bad.append((asset, line))
        else:
            bad.append((asset, 'unknown asset type'))

        # export count / names / order / property presence identity
        a = json.load(open(os.path.join(base, asset + '.json'), encoding='utf-8-sig'))
        b = json.load(open(os.path.join(patched, asset + '.json'), encoding='utf-8-sig'))
        if len(a) != len(b):
            bad.append((asset, 'export count %d vs %d' % (len(a), len(b))))
        if [x.get('Name') for x in a] != [x.get('Name') for x in b]:
            bad.append((asset, 'export names/order differ'))
        if sum(1 for x in a if 'Properties' in x) != sum(1 for x in b if 'Properties' in x):
            bad.append((asset, 'properties presence differ'))

    print('assets checked:', counts, 'total', len(diffs))
    if counts != EXPECTED_COUNTS:
        bad.append(('asset counts', '%s != expected %s' % (counts, EXPECTED_COUNTS)))
    print('unexpected diffs:', len(bad))
    for x in bad[:20]:
        print('  ', x)
    if bad:
        return 1
    print('WHITELIST PASS: every decoded difference is an intended, localized data edit; exports/refs/properties intact.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
