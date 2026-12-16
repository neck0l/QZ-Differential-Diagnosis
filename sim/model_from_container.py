"""Build work/qz/audit/compiled_model.json from the decoded compiled container.

Starts from model/baseline_model.json (base campaign model), then overwrites the
parts the mod edits with what actually lives in the compiled container: the 13
symptom assets, the three company assets, all 49 edited day assets and the
generator Ill rule. Animation flags come from model/symptom_flags.json.

Days that the mod does not touch (Chicago 27, Miami 15) keep their baseline entry.
Requires work/qz/audit/decoded_container/ from sim/decode_container.py.
"""
import copy
import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)
for _p in (_HERE, _REPO):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import paths as P

DC = P.AUDIT_DECODED
BASE_MODEL = json.load(open(os.path.join(P.MODEL_DIR, 'baseline_model.json'), encoding='utf-8'))
FLAGS = json.load(open(os.path.join(P.MODEL_DIR, 'symptom_flags.json'), encoding='utf-8-sig'))
model = copy.deepcopy(BASE_MODEL)


def load(fn):
    return json.load(open(fn, encoding='utf-8-sig'))


def tag_of(v):
    if isinstance(v, dict):
        return v.get('TagName') or v.get('ObjectName') or str(v)
    return str(v)


def parse_weights(w):
    out = {'Categories': {}, 'Sections': {}, 'Items': {}}
    for k in ('Categories', 'Sections', 'Items'):
        for e in w.get(k) or []:
            key = e['Key']
            if isinstance(key, dict):
                key = key.get('TagName') or key.get('ObjectName') or str(key)
            key = str(key)
            if k == 'Categories':
                key = key.replace('EQzSymptomCategory::', '')
            elif k == 'Sections':
                key = key.replace('Symptoms.Section.', '')
            elif k == 'Items':
                key = key.replace('Symptom.', '')
            out[k][key] = float(e['Value'])
    return out


def parse_curve(c):
    keys = c['EditorCurveData']['Keys']
    return [(float(k['Time']), float(k['Value'])) for k in keys]


# ---- animation flags for every symptom
for tag, info in model['symptoms'].items():
    f = FLAGS.get(tag) or {}
    info['requiredFlags'] = list(f.get('requiredFlags') or [])
    info['blockingFlags'] = list(f.get('blockingFlags') or [])
    info['customLogic'] = f.get('customLogic')
print('symptoms with animation flags:', sum(1 for v in model['symptoms'].values() if v.get('requiredFlags') or v.get('blockingFlags')), 'with any flags')

# ---- symptoms from the container
n_sym = 0
for tag, info in model['symptoms'].items():
    p = os.path.join(DC, info['name'] + '.json')
    if not os.path.exists(p):
        continue
    d = load(p)
    root = next(x for x in d if x.get('Name') == info['name'])
    pr = root['Properties']
    lv = pr.get('Levels')
    info['levels'] = [tag_of(t) for t in (lv or [])] if not isinstance(lv, dict) else []
    cat = pr.get('Category')
    info['category'] = str(cat).split('::')[-1] if cat else 'Disease'
    info['section'] = tag_of(pr.get('Section')).replace('Symptoms.Section.', '') if pr.get('Section') else 'None'
    for k, field in (('bUnique', 'bUnique'), ('bVirtual', 'bVirtual'), ('bCanSpawn', 'bCanSpawn'), ('FlagsMask', 'flagsMask')):
        if k in pr:
            info[field] = pr[k]
    n_sym += 1
print('symptom assets read from container:', n_sym)

# ---- companies
comp_files = {'Chicago': 'DA_CompanyChicago', 'Miami': 'DA_CompanyMiami', 'Endless': 'DA_CompanyEndlessChicago'}
for comp, asset in comp_files.items():
    d = load(os.path.join(DC, asset + '.json'))
    root = next(x for x in d if x.get('Name') == asset)
    bc = root['Properties']['BaseConfig']
    model['companies'][comp]['weights'] = parse_weights(bc['SymptomsWeights'])
    model['companies'][comp]['countCurve'] = parse_curve(bc['SymptomsCountWeights'])
    model['companies'][comp]['base_available'] = [tag_of(t) for t in (bc.get('AvailableSymptoms') or [])]
    model['companies'][comp]['base_opened'] = [tag_of(t) for t in (bc.get('OpenedSymptoms') or [])]
print('companies:', {c: (len(model['companies'][c]['weights']['Items']), model['companies'][c]['countCurve']) for c in comp_files})


# ---- days
def day_assets(comp):
    if comp == 'Chicago':
        return [(i, 'DAY_Chicago%02d' % i) for i in range(1, 28)]
    if comp == 'Miami':
        return [(i, 'DAY_Miami%02d' % i) for i in range(1, 16)]
    names = ['DAY_EndlessChikago_intro'] + ['DAY_EndlessChikago_%d' % i for i in range(1, 8)] + ['DAY_EndlessChikago_Repeat']
    return [(i + 1, n) for i, n in enumerate(names)]


def parse_day_decoded(d, day):
    root = next(x for x in d if x.get('Type') == 'QzDayDataAsset')
    p = root['Properties']
    rq = p.get('RandQueue') or {}
    roles = {}
    for e in rq.get('Roles') or []:
        key = e['Key']
        key = key.get('Name') if isinstance(key, dict) else key
        roles[str(key).split('::')[-1]] = float(e['Value'])
    cr = rq.get('CountRange') or {}
    out = {'id': root['Name'], 'day': day, 'roles': roles, 'count': [int(cr.get('X', 0)), int(cr.get('Y', 0))], 'mods': []}
    for x in d:
        t = x.get('Type', '')
        if not t.startswith('QzDayModifier_'):
            continue
        mt = t.replace('QzDayModifier_', '')
        mp = x.get('Properties') or {}
        if mt == 'AddAvailableSymptom':
            out['mods'].append({'type': mt, 'accum': mp.get('bAccumulate', True), 'tags': [tag_of(s) for s in (mp.get('Symptoms') or [])]})
        elif mt == 'OpenSymptoms':
            out['mods'].append({'type': mt, 'tags': [tag_of(s) for s in (mp.get('Symptoms') or [])]})
        elif mt == 'SetSymptomWeight':
            out['mods'].append({'type': mt, 'accum': mp.get('bAccumulate', True), 'weights': parse_weights(mp.get('Weights') or {})})
        elif mt == 'SetSymptomsCountWeights':
            out['mods'].append({'type': mt, 'accum': mp.get('bAccumulate', True), 'curve': parse_curve(mp['SymptomsCountWeights'])})
        elif mt == 'GiveTools':
            out['mods'].append({'type': mt, 'tags': [tag_of(s) for s in (mp.get('Tools') or [])]})
        elif mt == 'OpenFeatures':
            out['mods'].append({'type': mt, 'tags': [tag_of(s) for s in (mp.get('Tags') or [])]})
        elif mt == 'AddProfiles':
            out['mods'].append({'type': mt, 'profiles': [
                {'index': int(e['Key']), 'profile': str(e['Value'].get('ObjectName', '')).split("'")[1] if isinstance(e['Value'], dict) else str(e['Value'])}
                for e in (mp.get('Profiles') or [])]})
        elif mt == 'DynamicQuests':
            out['mods'].append({'type': mt, 'count': {'X': (mp.get('CountRange') or {}).get('X'), 'Y': (mp.get('CountRange') or {}).get('Y')},
                                'quests': [str(q.get('ObjectName', '')).split("'")[1] if isinstance(q, dict) else str(q) for q in (mp.get('Quests') or [])]})
    return out


untouched = 0
for comp in ('Chicago', 'Miami', 'Endless'):
    for day, asset in day_assets(comp):
        p = os.path.join(DC, asset + '.json')
        if not os.path.exists(p):
            untouched += 1
            continue
        parsed = parse_day_decoded(load(p), day)
        parsed['company'] = comp
        model['days'][comp][day - 1] = parsed
print('days read from container:', sum(len(v) for v in model['days'].values()) - untouched, 'untouched (baseline kept):', untouched)

# generator Ill rule categories from the container
gd = load(os.path.join(DC, 'DA_Generator.json'))
gex = next(x for x in gd if x.get('Name') == 'QzGenRule_AddSymptoms_4')
ill_cats = [str(c).split('::')[-1] for c in gex['Properties']['Categories']]
model['generator_ill_cats'] = ill_cats
print('generator Ill rule categories from container:', ill_cats)

os.makedirs(P.AUDIT, exist_ok=True)
json.dump(model, open(P.COMPILED_MODEL, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('wrote', P.COMPILED_MODEL)
