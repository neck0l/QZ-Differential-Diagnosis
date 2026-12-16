"""Stage 1 of the build: turn the design in variants.py into edited UAPI JSONs.

For each of the 66 target assets this loads the UAssetAPI JSON dump of the
original asset, applies the intended edits (symptom levels, generator rule,
company weights/curves, per-day role weights, count ranges, pool additions and
weight spots), writes the edited JSON, and copies the original legacy pair
(.uasset/.uexp) next to it so stage 2 can rebuild the legacy tree.
"""
import json, os, shutil, copy, sys, subprocess, glob

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)
for _p in (_REPO, os.path.join(_REPO, 'sim'), _HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import paths as P

UAPI_DIR = P.UAPI_DIR
PROBE_DIR = P.LEGACY_DIR
BUILD = P.BUILD
LEG_IN = P.LEG_IN      # unified original legacy tree (relative QZSim/Content/...)
LEG_OUT = P.LEG_OUT    # unified edited legacy tree
EDITED_JSON = P.EDITED_JSON
MODEL = json.load(open(os.path.join(P.MODEL_DIR, 'baseline_model.json'), encoding='utf-8'))

# import variant definitions
import variants, sim_core as SC
V = variants.revised_core()

SYMPTOM_ASSETS = {}
for tag, info in MODEL['symptoms'].items():
    SYMPTOM_ASSETS[info['name']] = tag
NEW13_TAGS = variants.NEW13_FLAT
NEW13_ASSETS = [MODEL['symptoms'][t]['name'] for t in NEW13_TAGS]
assert len(NEW13_ASSETS) == 13

CHI_DAYS = [f'DAY_Chicago{i:02d}' for i in range(1, 27)]  # 27 has no queue
MIA_DAYS = [f'DAY_Miami{i:02d}' for i in range(1, 15)]
END_DAYS = ['DAY_EndlessChikago_intro'] + [f'DAY_EndlessChikago_{i}' for i in range(1, 8)] + ['DAY_EndlessChikago_Repeat']
COMPANY_ASSETS = ['DA_CompanyChicago', 'DA_CompanyMiami', 'DA_CompanyEndlessChicago']
TARGET_ASSETS = NEW13_ASSETS + ['DA_Generator'] + COMPANY_ASSETS + CHI_DAYS + MIA_DAYS + END_DAYS
print('target assets:', len(TARGET_ASSETS))

# ---------- helpers ----------
def uapi_path(asset): return os.path.join(UAPI_DIR, asset + '_uapi.json')

def load_uapi(asset):
    return json.load(open(uapi_path(asset), encoding='utf-8-sig'))

def prop(props, name, required=True):
    for p in props or []:
        if isinstance(p, dict) and p.get('Name') == name:
            return p
    if required:
        raise KeyError('property not found: ' + name)
    return None

def export(d, objname):
    for x in d['Exports']:
        if x.get('ObjectName') == objname:
            return x
    raise KeyError('export not found: ' + objname)

def export_prefix(d, prefix):
    for x in d['Exports']:
        if str(x.get('ObjectName', '')).startswith(prefix):
            return x
    raise KeyError('export prefix not found: ' + prefix)

def find_legacy_asset_file(asset):
    hits = glob.glob(os.path.join(PROBE_DIR, asset, 'QZSim', 'Content', '**', asset + '.uasset'), recursive=True)
    assert len(hits) == 1, (asset, hits)
    return hits[0]

def ensure_names(d):
    """Make sure every FName string used by Enum/Name properties exists in the asset NameMap."""
    names = d.get('NameMap') or []
    have = set(names)
    needed = set()
    def walk(o):
        if isinstance(o, dict):
            t = o.get('$type', '')
            if t.startswith('UAssetAPI.PropertyTypes.Objects.EnumPropertyData') or t.startswith('UAssetAPI.PropertyTypes.Objects.NamePropertyData'):
                v = o.get('Value')
                if isinstance(v, str) and v:
                    needed.add(v)
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(d.get('Exports'))
    added = [n for n in needed if n not in have]
    if added:
        names.extend(sorted(added))
        d['NameMap'] = names
    return added

# ---------- symptom edits ----------
def edit_symptom(asset):
    d = load_uapi(asset)
    ex = export(d, asset)
    lv = prop(ex['Data'], 'Levels')
    cont = lv['Value'][0]
    old = cont['Value']
    assert old == ['Level.Miami'], (asset, old)
    cont['Value'] = []
    added = ensure_names(d)
    return d, {'Levels': ('Level.Miami -> []'), 'namemap_added': len(added)}

# ---------- generator edit ----------
def edit_generator():
    asset = 'DA_Generator'
    d = load_uapi(asset)
    ex = export(d, 'QzGenRule_AddSymptoms_4')
    cats = prop(ex['Data'], 'Categories')
    vals = cats['Value']
    assert [x['Value'] for x in vals] == ['EQzSymptomCategory::Disease']
    newel = copy.deepcopy(vals[0])
    newel['Name'] = '1'
    newel['Value'] = 'EQzSymptomCategory::Mixed'
    vals.append(newel)
    added = ensure_names(d)
    return d, {'QzGenRule_AddSymptoms_4.Categories': '[Disease] -> [Disease, Mixed]', 'namemap_added': len(added)}

# ---------- day edits ----------
ROLE_ORDER = ['Normal', 'Ill', 'Virus', 'QuarantineNormal', 'QuarantineZombie', 'UVVirus']

def set_roles(root, roles):
    rq = prop(root['Data'], 'RandQueue')
    rqprops = rq['Value']
    roles_map = None
    for p in rqprops:
        if p.get('$type', '').startswith('UAssetAPI.PropertyTypes.Objects.MapPropertyData'):
            roles_map = p; break
    assert roles_map is not None
    entries = roles_map['Value']
    assert entries, 'empty roles map'
    tmpl = entries[0]
    new_entries = []
    for role in ROLE_ORDER:
        if role not in roles: continue
        k = copy.deepcopy(tmpl[0]); v = copy.deepcopy(tmpl[1])
        k['Value'] = 'EQzNpcRole::' + role
        v['Value'] = float(roles[role])
        new_entries.append([k, v])
    roles_map['Value'] = new_entries

def set_count_range(root, xy):
    rq = prop(root['Data'], 'RandQueue')
    cr = None
    for p in rq['Value']:
        if p.get('Name') == 'CountRange':
            cr = p; break
    assert cr is not None
    cr['Value'][0]['Value'] = [int(xy[0]), int(xy[1])]

def add_tags_to_set(exp, propname, tags):
    sp = prop(exp['Data'], propname)
    elems = sp['Value']
    existing = set()
    for e in elems:
        # StructPropertyData GameplayTag with inner TagName NamePropertyData
        for q in e['Value']:
            if q.get('Name') == 'TagName':
                existing.add(q['Value'])
    template = copy.deepcopy(elems[-1])
    added = []
    for t in tags:
        if not t.startswith('Symptom.'):
            t = 'Symptom.' + t
        if t in existing: continue
        e = copy.deepcopy(template)
        # element Name: keep increasing numeric names
        e['Name'] = str(len(elems))
        for q in e['Value']:
            if q.get('Name') == 'TagName':
                q['Value'] = t
        elems.append(e); added.append(t)
    return added

def full_map_key(mapname, bare):
    if mapname == 'Categories': return 'EQzSymptomCategory::' + bare
    if mapname == 'Sections': return bare if bare.startswith('Symptoms.Section.') else 'Symptoms.Section.' + bare
    if mapname == 'Items': return bare if bare.startswith('Symptom.') else 'Symptom.' + bare
    raise ValueError(mapname)

def bare_map_key(mapname, keyprop):
    if mapname == 'Categories':
        return keyprop['Value'].replace('EQzSymptomCategory::', '')
    # GameplayTag struct
    for q in keyprop['Value']:
        if q.get('Name') == 'TagName':
            v = q['Value']
            return v.replace('Symptoms.Section.', '').replace('Symptom.', '')
    raise ValueError('no tag in key')

def edit_weight_modifier(exp, spec, accum):
    wstruct = prop(exp['Data'], 'Weights')
    existing_props = [p for p in wstruct['Value'] if isinstance(p, dict) and 'Name' in p]
    existing_maps = {p['Name'].replace('Symptoms.Section.', '').replace('Symptom.', ''): p for p in existing_props}
    # map key naming: existing maps named 'Categories','Sections','Items'
    new_children = []
    for mapname in ('Categories', 'Sections', 'Items'):
        entries_spec = (spec.get(mapname) or {})
        if not entries_spec:
            continue
        src = existing_maps.get(mapname)
        assert src is not None, ('map missing in modifier', mapname)
        old_entries = src['Value']
        old_by_key = {}
        for e in old_entries:
            old_by_key[bare_map_key(mapname, e[0])] = e
        new_entries = []
        for bare, val in entries_spec.items():
            if bare in old_by_key:
                e = copy.deepcopy(old_by_key[bare])
            else:
                e = copy.deepcopy(old_entries[0])
                # set key tag
                if mapname == 'Categories':
                    e[0]['Value'] = 'EQzSymptomCategory::' + bare
                else:
                    for q in e[0]['Value']:
                        if q.get('Name') == 'TagName':
                            q['Value'] = full_map_key(mapname, bare)
            e[1]['Value'] = float(val)
            new_entries.append(e)
        newmap = copy.deepcopy(src)
        newmap['Value'] = new_entries
        new_children.append(newmap)
    wstruct['Value'] = new_children
    # bAccumulate
    ba = prop(exp['Data'], 'bAccumulate', required=False)
    if ba is not None:
        ba['Value'] = bool(accum)
    else:
        assert accum is True, 'modifier lacks bAccumulate but needs False'

def keys_list_of_curve_struct(curve_struct):
    ecd = None
    for x in curve_struct['Value']:
        if x.get('Name') == 'EditorCurveData':
            ecd = x; break
    assert ecd is not None
    for x in ecd['Value']:
        if x.get('Name') == 'Keys':
            return x['Value']
    raise KeyError('Keys not found')

def set_curve_values(curve_struct, values_by_time):
    keys = keys_list_of_curve_struct(curve_struct)
    seen = set()
    for ke in keys:
        fk = ke['Value'][0]['Value']  # FRichCurveKey dict
        t = int(round(fk['Time']))
        if t in values_by_time:
            fk['Value'] = float(values_by_time[t]); seen.add(t)
    missing = set(values_by_time) - seen
    assert not missing, ('curve keys missing in asset', missing)

def edit_day(asset, company, day, roles, count_range, add_tags, open_tags, weight_mods, curve_override):
    d = load_uapi(asset)
    root = export(d, asset)
    notes = {}
    if roles is not None:
        set_roles(root, roles); notes['roles'] = len(roles)
    if count_range is not None:
        set_count_range(root, count_range); notes['count'] = count_range
    if add_tags:
        ex = export_prefix(d, 'QzDayModifier_AddAvailableSymptom_')
        added = add_tags_to_set(ex, 'Symptoms', add_tags); notes['add'] = added
    if open_tags:
        ex = export_prefix(d, 'QzDayModifier_OpenSymptoms_')
        added = add_tags_to_set(ex, 'Symptoms', open_tags); notes['open'] = added
    if weight_mods:
        ex = export_prefix(d, 'QzDayModifier_SetSymptomWeight_')
        assert len(weight_mods) == 1
        edit_weight_modifier(ex, weight_mods[0]['weights'], weight_mods[0]['accum'])
        notes['weights'] = 'updated'
    if curve_override:
        ex = export_prefix(d, 'QzDayModifier_SetSymptomsCountWeights_')
        set_curve_values(prop(ex['Data'], 'SymptomsCountWeights'), {int(t): v for t, v in curve_override})
        notes['curve'] = 'updated'
    added = ensure_names(d)
    if added: notes['namemap_added'] = added
    return d, notes

# ---------- company edits ----------
def edit_company(asset, company):
    d = load_uapi(asset)
    root = export(d, asset)
    bc = prop(root['Data'], 'BaseConfig')
    sw = prop(bc['Value'], 'SymptomsWeights')
    spec = V['base_weights'][company]
    if company == 'Miami':
        # only touch Miami's own symptom pool items (+ keep existing 5 entries)
        allowed = {t[8:] for t in SC.get_day_pool(SC.default_variant(), 'Miami', 99)}
        spec = copy.deepcopy(spec)
        spec['Items'] = {k: v for k, v in spec['Items'].items() if k in allowed}
        missing_spec = [k for k in allowed if k not in spec['Items']]
        print('  Miami pool items without explicit spec (default 1.0):', missing_spec)
    notes = {}
    for mapname in ('Categories', 'Sections', 'Items'):
        if mapname not in spec: continue
        mp = prop(sw['Value'], mapname)
        entries = mp['Value']
        by_key = {bare_map_key(mapname, e[0]): e for e in entries}
        changed = []
        for bare, val in spec[mapname].items():
            if bare in by_key:
                by_key[bare][1]['Value'] = float(val); changed.append(bare)
            else:
                assert mapname == 'Items', ('missing key for', mapname, bare)
                e = copy.deepcopy(entries[0])
                for q in e[0]['Value']:
                    if q.get('Name') == 'TagName':
                        q['Value'] = full_map_key('Items', bare)
                e[1]['Value'] = float(val)
                entries.append(e); changed.append('+' + bare)
        notes[mapname] = len(changed)
    # count curve
    cur = prop(bc['Value'], 'SymptomsCountWeights')
    curve = {int(t): int(v) for t, v in V['base_count_curve'][company]}
    set_curve_values(cur, curve)
    notes['countCurve'] = curve
    added = ensure_names(d)
    if added: notes['namemap_added'] = len(added)
    return d, notes

def main():
    if os.path.exists(BUILD):
        # only remove legacy_out/edited_json/legacy_in to keep zen outputs for inspection
        for sub in ('legacy_in', 'legacy_out', 'edited_json'):
            p = os.path.join(BUILD, sub)
            if os.path.exists(p): shutil.rmtree(p)
    os.makedirs(LEG_IN, exist_ok=True); os.makedirs(LEG_OUT, exist_ok=True); os.makedirs(EDITED_JSON, exist_ok=True)
    results = {}

    # assemble mappings
    edited = {}  # asset -> (uapi dict, notes)

    # symptoms
    for a in NEW13_ASSETS:
        edited[a] = edit_symptom(a)
    # generator
    edited['DA_Generator'] = edit_generator()
    # companies
    edited['DA_CompanyChicago'] = edit_company('DA_CompanyChicago', 'Chicago')
    edited['DA_CompanyMiami'] = edit_company('DA_CompanyMiami', 'Miami')
    edited['DA_CompanyEndlessChicago'] = edit_company('DA_CompanyEndlessChicago', 'Endless')

    # pool additions per day (Chicago + Endless intro)
    chi_pool = {}
    for day, tags in V['pool_add'].get('Chicago', {}).items():
        chi_pool.setdefault(day, []).extend(tags)
    chi_curves = V.get('count_curves', {}).get('Chicago', {})
    chi_wmods = V.get('day_weights', {}).get('Chicago', {})
    for i, asset in enumerate(CHI_DAYS):
        day = i + 1
        roles = V['roles']['Chicago'].get(day) if day in V['roles']['Chicago'] else None
        assert roles is not None, ('no revised roles for Chicago day', day, 'leave baseline?')
        cr = V['count_ranges']['Chicago'].get(day)
        tags = chi_pool.get(day, [])
        edited[asset] = edit_day(asset, 'Chicago', day, roles, cr, tags, tags,
                                 chi_wmods.get(day), chi_curves.get(day))

    mia_wmods = V.get('day_weights', {}).get('Miami', {})
    mia_curves = V.get('count_curves', {}).get('Miami', {})
    for i, asset in enumerate(MIA_DAYS):
        day = i + 1
        roles = V['roles']['Miami'].get(day)
        assert roles is not None, ('no revised roles for Miami day', day)
        cr = V['count_ranges']['Miami'].get(day)
        edited[asset] = edit_day(asset, 'Miami', day, roles, cr, None, None,
                                 mia_wmods.get(day), mia_curves.get(day))

    end_mods = V.get('day_weights', {}).get('Endless', {})
    end_curves = V.get('count_curves', {}).get('Endless', {})
    end_pool = V['pool_add'].get('Endless', {})
    for idx, asset in enumerate(END_DAYS):
        day = idx + 1  # model day numbering: intro=1, 1..7=2..8, Repeat=9
        roles = V['roles']['Endless'].get(day)
        assert roles is not None, ('no revised roles for Endless day', day, asset)
        cr = V['count_ranges']['Endless'].get(day)
        tags = end_pool.get(day, [])
        edited[asset] = edit_day(asset, 'Endless', day, roles, cr, tags, tags,
                                 end_mods.get(day), end_curves.get(day))

    assert set(edited) == set(TARGET_ASSETS), (set(TARGET_ASSETS) - set(edited), set(edited) - set(TARGET_ASSETS))

    # write edited JSONs + copy legacy originals into unified tree
    for asset in TARGET_ASSETS:
        d, notes = edited[asset]
        json.dump(d, open(os.path.join(EDITED_JSON, asset + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        src_ua = find_legacy_asset_file(asset)
        src_dir = os.path.dirname(src_ua)
        rel = os.path.relpath(src_dir, os.path.join(PROBE_DIR, asset))  # QZSim/Content/...
        dst_dir = os.path.join(LEG_IN, rel)
        os.makedirs(dst_dir, exist_ok=True)
        for ext in ('.uasset', '.uexp'):
            s = os.path.join(src_dir, asset + ext)
            if os.path.exists(s):
                shutil.copyfile(s, os.path.join(dst_dir, asset + ext))
        results[asset] = notes
    json.dump(results, open(os.path.join(BUILD, 'edit_notes.json'), 'w'), indent=1)
    print('edited JSONs written:', len(edited))
    for a in ('DAY_Chicago01', 'DAY_Chicago02', 'DAY_Chicago06', 'DAY_Chicago09', 'DAY_Chicago13', 'DAY_Chicago16', 'DAY_Chicago19', 'DAY_EndlessChikago_intro', 'DAY_Miami01', 'DAY_Miami08', 'DA_CompanyChicago', 'DA_CompanyMiami', 'DA_CompanyEndlessChicago', 'DA_Generator'):
        print(' ', a, results[a])

if __name__ == '__main__':
    main()
