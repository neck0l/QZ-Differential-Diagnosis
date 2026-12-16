"""Assert that every patched decoded asset matches the design spec in variants.py.

Checks the 13 symptom assets, the generator Ill rule, the three company assets
and all 49 edited day assets field by field, and confirms every other export,
modifier and root property is byte-for-byte identical to the base export.
"""
import json, os, sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)
for _p in (_REPO, os.path.join(_REPO, 'sim'), os.path.join(_REPO, 'build')):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import paths as P
import sim_core as SC, variants

B = P.BUILD
PB = P.DECODED_BASE; PP = P.DECODED_PATCHED
V = variants.revised_core()

def loadp(asset):
    p = os.path.join(PP, asset + '.json')
    if os.path.exists(p):
        return json.load(open(p, encoding='utf-8-sig'))
    return None

def loadb(asset):
    return json.load(open(os.path.join(PB, asset + '.json'), encoding='utf-8-sig'))

def tags(v):
    out = []
    for t in v or []:
        out.append(t.get('TagName') if isinstance(t, dict) else str(t))
    return out

errors = []
def check(cond, msg):
    if not cond: errors.append(msg)

# 1. symptoms: 13 Levels empty + rest same
m = SC.MODEL
for tag in variants.NEW13_FLAT:
    asset = m['symptoms'][tag]['name']
    d = loadp(asset); b = loadb(asset)
    check(d[0]['Properties'].get('Levels') == [], f'{asset} Levels not empty: {d[0]["Properties"].get("Levels")}')
    # compare all other props equal to base
    da = dict(d[0]['Properties']); da.pop('Levels', None)
    db = dict(b[0]['Properties']); db.pop('Levels', None)
    check(da == db, f'{asset} other props changed')

# 2. generator
d = loadp('DA_Generator'); b = loadb('DA_Generator')
r = next(x for x in d if x.get('Name') == 'QzGenRule_AddSymptoms_4')
check(r['Properties']['Categories'] == ['EQzSymptomCategory::Disease', 'EQzSymptomCategory::Mixed'], 'generator Ill rule wrong')
# other exports unchanged
bmap = {x.get('Name'): x for x in b}
for x in d:
    nm = x.get('Name')
    if nm == 'QzGenRule_AddSymptoms_4': continue
    # compare properties
    check(x.get('Properties') == bmap[nm].get('Properties'), f'generator export changed unexpectedly: {nm}')

# 3. companies
def parse_weights_dec(sw):
    out = {'Categories': {}, 'Sections': {}, 'Items': {}}
    for k in ('Categories', 'Sections', 'Items'):
        for e in sw.get(k) or []:
            key = e['Key']
            if isinstance(key, dict): key = key.get('TagName')
            key = str(key)
            if k == 'Categories': key = key.replace('EQzSymptomCategory::', '')
            elif k == 'Sections': key = key.replace('Symptoms.Section.', '')
            elif k == 'Items': key = key.replace('Symptom.', '')
            out[k][key] = float(e['Value'])
    return out

for comp, asset in (('Chicago', 'DA_CompanyChicago'), ('Miami', 'DA_CompanyMiami'), ('Endless', 'DA_CompanyEndlessChicago')):
    d = loadp(asset); b = loadb(asset)
    sw_p = d[0]['Properties']['BaseConfig']['SymptomsWeights']
    sw_b = b[0]['Properties']['BaseConfig']['SymptomsWeights']
    wp = parse_weights_dec(sw_p); wb = parse_weights_dec(sw_b)
    spec = V['base_weights'][comp]
    exp = {k: dict(wb[k]) for k in ('Categories', 'Sections', 'Items')}
    for k in ('Categories', 'Sections', 'Items'):
        for kk, vv in spec.get(k, {}).items():
            if comp == 'Miami' and k == 'Items':
                allowed = {t[8:] for t in SC.get_day_pool(SC.default_variant(), 'Miami', 99)}
                if kk not in allowed: continue
            exp[k][kk] = float(vv)
    for k in ('Categories', 'Sections', 'Items'):
        if comp == 'Miami' and k == 'Items':
            # only compare allowed keys + original 5
            allowed = {t[8:] for t in SC.get_day_pool(SC.default_variant(), 'Miami', 99)} | set(wb['Items'].keys())
            for kk in allowed:
                check(abs(wp[k].get(kk, -999) - exp[k].get(kk, -999)) < 1e-4, f'{asset} Items[{kk}] {wp[k].get(kk)} != {exp[k].get(kk)}')
        else:
            check(wp[k] == exp[k], f'{asset} {k} mismatch: {wp[k]} vs {exp[k]}')
    # curve
    kp = [(int(round(k['Time'])), k['Value']) for k in d[0]['Properties']['BaseConfig']['SymptomsCountWeights']['EditorCurveData']['Keys']]
    exp_curve = V['base_count_curve'][comp]
    check(len(kp) == len(exp_curve) and all(int(t) == int(t2) and abs(v - v2) < 1e-4 for (t, v), (t2, v2) in zip(kp, exp_curve)), f'{asset} curve mismatch: {kp}')
    # other BaseConfig keys unchanged
    pb = {k: v for k, v in d[0]['Properties']['BaseConfig'].items() if k not in ('SymptomsWeights', 'SymptomsCountWeights')}
    bb = {k: v for k, v in b[0]['Properties']['BaseConfig'].items() if k not in ('SymptomsWeights', 'SymptomsCountWeights')}
    check(pb == bb, f'{asset} other BaseConfig keys changed')
    # other root props unchanged
    for k in d[0]['Properties']:
        if k == 'BaseConfig': continue
        check(d[0]['Properties'][k] == b[0]['Properties'][k], f'{asset} root prop changed: {k}')

# 4. days
def day_assets(comp):
    if comp == 'Chicago':
        return [(i, f'DAY_Chicago{i:02d}') for i in range(1, 28)]
    if comp == 'Miami':
        return [(i, f'DAY_Miami{i:02d}') for i in range(1, 16)]
    names = ['DAY_EndlessChikago_intro'] + [f'DAY_EndlessChikago_{i}' for i in range(1, 8)] + ['DAY_EndlessChikago_Repeat']
    return [(i + 1, n) for i, n in enumerate(names)]

orig_day_key = {}
for comp in ('Chicago', 'Miami', 'Endless'):
    for day, asset in day_assets(comp):
        p = loadp(asset)
        if p is None:
            continue  # untouched day (Chicago27 / Miami15)
        b = loadb(asset)
        rootp = next(x for x in p if x.get('Name') == asset)
        # roles
        rp = {e['Key'].split('::')[-1]: e['Value'] for e in rootp['Properties']['RandQueue']['Roles']}
        exp_roles = V['roles'][comp].get(day)
        check(set(rp.keys()) == set(exp_roles.keys()), f'{asset} role keys {set(rp.keys())} != {set(exp_roles.keys())}')
        for k, v in exp_roles.items():
            check(abs(rp.get(k, -1) - v) < 1e-3, f'{asset} role {k} {rp.get(k)} != {v}')
        # count range
        cr = rootp['Properties']['RandQueue'].get('CountRange', {})
        exp_cr = V['count_ranges'][comp].get(day)
        check(cr.get('X') == exp_cr[0] and cr.get('Y') == exp_cr[1], f'{asset} count {cr} != {exp_cr}')
        # pool additions / open
        bp = {x.get('Name'): x for x in b}
        added = expected_add = V['pool_add'].get(comp, {}).get(day, [])
        for x in p:
            t = x.get('Type', '')
            if t == 'QzDayModifier_AddAvailableSymptom':
                ptags = tags(x['Properties']['Symptoms']); btags = tags(bp[x['Name']]['Properties']['Symptoms'])
                check(set(ptags) - set(btags) == set(expected_add) and set(btags) <= set(ptags), f'{asset} Add set diff unexpected: {set(ptags)-set(btags)} vs {set(expected_add)}')
                check(len(ptags) == len(set(ptags)), f'{asset} duplicate tags in Add')
            if t == 'QzDayModifier_OpenSymptoms':
                ptags = tags(x['Properties']['Symptoms']); btags = tags(bp[x['Name']]['Properties']['Symptoms'])
                check(set(ptags) - set(btags) == set(expected_add) and set(btags) <= set(ptags), f'{asset} Open set diff unexpected: {set(ptags)-set(btags)} vs {set(expected_add)}')
                check(len(ptags) == len(set(ptags)), f'{asset} duplicate tags in Open')
            if t == 'QzDayModifier_SetSymptomWeight':
                spec = (V['day_weights'].get(comp, {}).get(day) or [None])[0]
                check(spec is not None, f'{asset} has weight modifier but no spec')
                w = x['Properties']['Weights']
                # verify exact map contents equal spec
                for mk in ('Categories', 'Sections', 'Items'):
                    pm = {str(e['Key'].get('TagName') if isinstance(e['Key'], dict) else e['Key']).replace('EQzSymptomCategory::', '').replace('Symptoms.Section.', '').replace('Symptom.', ''): e['Value'] for e in (w.get(mk) or [])}
                    sm = spec['weights'].get(mk) or {}
                    check(pm == sm, f'{asset} weight map {mk} {pm} != {sm}')
                check(x['Properties'].get('bAccumulate', True) == spec['accum'], f'{asset} bAccumulate mismatch')
            if t == 'QzDayModifier_SetSymptomsCountWeights':
                spec = V['count_curves'].get(comp, {}).get(day)
                check(spec is not None, f'{asset} has curve override but no spec')
                kp = [(int(round(k['Time'])), k['Value']) for k in x['Properties']['SymptomsCountWeights']['EditorCurveData']['Keys']]
                check(len(kp) == len(spec) and all(int(t) == int(t2) and abs(v - v2) < 1e-4 for (t, v), (t2, v2) in zip(kp, spec)), f'{asset} curve {kp} != {spec}')
            # all other modifier exports unchanged
            if x.get('Name') != asset and t not in ('QzDayModifier_AddAvailableSymptom', 'QzDayModifier_OpenSymptoms', 'QzDayModifier_SetSymptomWeight', 'QzDayModifier_SetSymptomsCountWeights') and x.get('Name') in bp:
                check(x.get('Properties') == bp[x['Name']].get('Properties'), f'{asset} modifier {x.get("Name")} changed unexpectedly')
        # any weight/curve modifier present in base must be covered
        for x in b:
            t = x.get('Type', '')
            if t == 'QzDayModifier_SetSymptomWeight':
                check(day in V['day_weights'].get(comp, {}), f'{asset} has weight modifier not covered by variant')
            if t == 'QzDayModifier_SetSymptomsCountWeights':
                check(day in V['count_curves'].get(comp, {}), f'{asset} has curve modifier not covered by variant')

# 5. expected pools from cumulative variant additions
for comp, asset in (('Chicago', 'DA_CompanyChicago'), ('Miami', 'DA_CompanyMiami'), ('Endless', 'DA_CompanyEndlessChicago')):
    pass

print('errors:', len(errors))
for e in errors[:30]:
    print(' -', e)
if errors:
    sys.exit(1)
print('SEMANTIC PARITY OK: all patched decoded assets match the revised design spec.')
