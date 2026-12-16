"""QZSim symptom/queue simulator core.

Loads model/baseline_model.json (or the JSON file named by QZ_MODEL_PATH) and
supports variant overrides for proposed changes. The same code drives the design
search, the QA checks against the compiled container and the sample-day printouts.
"""
import json, os, random, math, copy
from collections import Counter, defaultdict

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.environ.get('QZ_MODEL_PATH', os.path.join(_REPO, 'model', 'baseline_model.json'))
MODEL = json.load(open(MODEL_PATH, encoding='utf-8'))
SYM = MODEL['symptoms']
LOCK_GROUPS = MODEL['locks']['groups']
LOCK_SYM = {k: set(v) for k, v in MODEL['locks']['sym_locks'].items()}
LOCK_SEC = {k: set(v) for k, v in MODEL['locks']['sec_locks'].items()}
COMPANIES = MODEL['companies']
DAYS = MODEL['days']
PROFILES = MODEL['profiles']
DQ = MODEL['dynamicQuests']

UV_GLOW = {t for t, s in SYM.items() if s['section'] == 'UV'}
SPECIAL_TAGS = {'Symptom.Unknown', 'Symptom.Virus.UVBaggage', 'Symptom.Virus.ZombieBaggage', 'Symptom.Disease.Wanted', 'Symptom.Disease.Tattoo'}

TOOL_SECTION = {
    'Tool.Flashlight': 'Appearance', 'Tool.Scanner': 'Appearance', 'Tool.Multitool': 'Thermopulsometer',
    'Tool.Hammer': 'Hammer', 'Tool.Stethoscope': 'Stethoscope', 'Tool.XRay': 'XRay', 'Tool.Matioscope': 'Matioscope',
    'Tool.Dog': 'Dog', 'Tool.Electroshock': 'Electroshock', 'Tool.UVStick': 'UV',
}
# tool unlock milestones per day for Chicago (for metrics: which section tools available)
CHICAGO_SECTION_DAYS = {'Appearance': 1, 'Thermopulsometer': 2, 'Hammer': 4, 'Stethoscope': 9, 'XRay': 13, 'Matioscope': 16, 'UV': 19}
ROLES = ['Normal', 'Ill', 'Virus', 'QuarantineNormal', 'QuarantineZombie', 'UVVirus']

def is_uv(tag):
    return tag in UV_GLOW

def sym_cap(info):
    r = (info.get('rule') or '')
    if r.endswith('TextureMaps') or r.endswith('Decal'):
        return 8
    return 1

def default_variant():
    return {
        'name': 'baseline',
        'pool_add': {},        # company -> day -> [tags]
        'roles': {},           # company -> day -> {role: weight}
        'base_weights': {},    # company -> {'Categories':{}, 'Sections':{}, 'Items':{}}
        'day_weights': {},     # company -> day -> [ {'weights': {...}, 'accum': bool} ]  (replaces asset mods)
        'count_curves': {},    # company -> day -> [(t,v)]
        'base_count_curve': {},# company -> [(t,v)]
        'ill_cats': ['Disease'],
        'fixed_index_perm': {},# company -> day -> [new indices] in sorted-old order
        'special_profiles': True,  # include streamer/unique wildcard profile NPCs from day 7+
        'special_per_day': {7: 1, 8: 2, 9: 2, 10: 2, 11: 1, 12: 2, 13: 2, 14: 1},  # observed approx; default 1.5 later
        'special_count_mode': 'fixed',  # 'fixed' uses table / 1.5 average rounding
        'use_animation_flags': False,  # when True model Required/BlockingAnimationFlags filtering
    }

class Variant(dict):
    pass

def get_base_weights(variant, company):
    w = copy.deepcopy(COMPANIES[company]['weights'])
    over = variant.get('base_weights', {}).get(company)
    if over:
        for k, d in over.items():
            base_map = w[k]
            for kk, vv in d.items():
                base_map[kk] = vv
    return w

def get_count_curve(variant, company, day):
    d = DAYS[company][day - 1] if day - 1 < len(DAYS[company]) else None
    cur = COMPANIES[company]['countCurve']
    if company in variant.get('base_count_curve', {}):
        cur = variant['base_count_curve'][company]
    if day in variant.get('count_curves', {}).get(company, {}):
        return variant['count_curves'][company][day]
    if d:
        for m in d['mods']:
            if m['type'] == 'SetSymptomsCountWeights':
                return m['curve']
    return cur

def get_day_weights(variant, company, day):
    """Effective weight maps for a day (base + that day's SetSymptomWeight)."""
    w = get_base_weights(variant, company)
    if day in variant.get('day_weights', {}).get(company, {}):
        mods = variant['day_weights'][company][day]
    else:
        d = DAYS[company][day - 1] if 0 < day <= len(DAYS[company]) else None
        mods = []
        if d:
            for m in d['mods']:
                if m['type'] == 'SetSymptomWeight':
                    mods.append({'weights': m['weights'], 'accum': m['accum']})
    for m in mods:
        for k in ('Categories', 'Sections', 'Items'):
            for kk, vv in (m['weights'].get(k) or {}).items():
                if m.get('accum', True):
                    w[k][kk] = w[k].get(kk, 0.0) + float(vv)
                else:
                    w[k][kk] = float(vv)
    return w

def get_day_roles(variant, company, day):
    if day in variant.get('roles', {}).get(company, {}):
        r = variant['roles'][company][day]
    else:
        r = DAYS[company][day - 1]['roles'] if 0 < day <= len(DAYS[company]) else {}
    tot = sum(r.values())
    if tot <= 0: return {}
    return {k: v / tot for k, v in r.items() if v > 0}

def get_day_pool(variant, company, end_day):
    """Cumulative generator pool through end_day."""
    pool = []
    seen = set()
    comp = COMPANIES[company]
    for t in comp.get('base_available', []):
        if t not in seen and t in SYM: seen.add(t); pool.append(t)
    # gather pool additions from asset mods + variant pool_add
    adds_by_day = defaultdict(list)
    if company in DAYS:
        for d in DAYS[company]:
            if d['day'] > end_day: continue
            for m in d['mods']:
                if m['type'] == 'AddAvailableSymptom':
                    adds_by_day[d['day']].extend(m['tags'])
    for day, tags in variant.get('pool_add', {}).get(company, {}).items():
        if day <= end_day:
            adds_by_day[day].extend(tags)
    # problem: variant pool_add may need to cancel? not needed
    for day in sorted(adds_by_day):
        for t in adds_by_day[day]:
            if t not in seen and t in SYM: seen.add(t); pool.append(t)
    # filter
    out = []
    for t in pool:
        s = SYM[t]
        if t in SPECIAL_TAGS: continue
        if s['bVirtual'] or s['bCanSpawn'] is False: continue
        if (s['flagsMask'] or 0) & 64: continue
        if s['category'] not in ('Disease', 'Mixed', 'Virus'): continue
        out.append(t)
    return out

def rand_count(curve, rng):
    if not curve: return 1
    keys = [max(1, int(round(t))) for t, v in curve]
    wts = [max(0.0, v) for t, v in curve]
    # merge duplicate keys
    agg = defaultdict(float)
    for k, w in zip(keys, wts):
        agg[k] += w
    ks = sorted(agg); ws = [agg[k] for k in ks]
    if sum(ws) <= 0: return ks[0]
    return rng.choices(ks, weights=ws, k=1)[0]

def pick_symptom(pool, cats, bUV, weights, locked_s, locked_sec, counts, rng, item_key_fn=None, blocked=None):
    catset = set(cats)
    cands = []; wts = []
    for t in pool:
        info = SYM[t]
        if info['category'] not in catset: continue
        if bUV and not is_uv(t): continue
        if t in locked_s or info['section'] in locked_sec: continue
        if counts.get(t, 0) >= sym_cap(info): continue
        if blocked:
            req = info.get('requiredFlags') or []
            if any(f in blocked for f in req): continue
        key = t[8:] if t.startswith('Symptom.') else t
        w = (weights['Categories'].get(info['category'], 1.0) *
             weights['Sections'].get(info['section'], 1.0) *
             weights['Items'].get(key, 1.0))
        if w <= 0: continue
        cands.append(t); wts.append(w)
    if not cands: return None
    return rng.choices(cands, weights=wts, k=1)[0]

def apply_pick(tag, locked_s, locked_sec, counts):
    counts[tag] = counts.get(tag, 0) + 1
    locked_s.update(LOCK_SYM.get(tag, ()))
    locked_sec.update(LOCK_SEC.get(tag, ()))

def generate_symptoms(role_or_rules, pool, weights, curve, rng, use_flags=False):
    """rules: list of tuples ('custom', cats, bUV) or ('config', cats, bUV)."""
    locked_s = set(); locked_sec = set(); counts = Counter(); order = []
    blocked = set() if use_flags else None
    for rule in role_or_rules:
        if rule[0] == 'custom':
            cats, bUV = rule[1], rule[2]
            t = pick_symptom(pool, cats, bUV, weights, locked_s, locked_sec, counts, rng, blocked=blocked)
            if t:
                apply_pick(t, locked_s, locked_sec, counts); order.append(t)
                if blocked is not None: blocked.update(SYM[t].get('blockingFlags') or [])
        elif rule[0] == 'config':
            cats, bUV = rule[1], rule[2]
            k = rand_count(curve, rng)
            for _ in range(k):
                t = pick_symptom(pool, cats, bUV, weights, locked_s, locked_sec, counts, rng, blocked=blocked)
                if t is None: break
                apply_pick(t, locked_s, locked_sec, counts); order.append(t)
                if blocked is not None: blocked.update(SYM[t].get('blockingFlags') or [])
    return order  # instances incl duplicates

def rules_for_role(role, variant):
    if role == 'Normal':
        return []
    if role == 'Ill':
        return [('config', list(variant.get('ill_cats', ['Disease'])), False)]
    if role == 'Virus':
        return [('custom', ['Virus'], False), ('config', ['Disease', 'Mixed', 'Virus'], False)]
    if role in ('QuarantineNormal', 'QuarantineZombie'):
        return [('custom', ['Mixed'], False), ('config', ['Disease', 'Mixed'], False)]
    if role == 'UVVirus':
        return [('custom', ['Virus'], True), ('config', ['Disease', 'Mixed', 'Virus'], True)]
    if role == 'None':
        return [('config', ['Disease', 'Mixed', 'Virus'], False)]
    return []

def update_role_from_symptoms(syms):
    cats = {SYM[t]['category'] for t in syms}
    if 'Virus' in cats: return 'Virus'
    if 'Mixed' in cats: return 'QuarantineNormal'
    if 'Disease' in cats: return 'Ill'
    return 'Normal'

def profile_fixed_symptoms(pname, rng):
    """Return (role, symptom list) for a profile asset used as fixed/DQ/special NPC."""
    p = PROFILES.get(pname)
    if not p:
        return ('None', [])
    return (p['role'], None)  # symptoms filled by caller using mode

def gen_profile_profile_mode(pname, pool, weights, curve, variant, rng):
    """Generate symptoms for a profile with a given role/mode; returns (role, symptoms)."""
    p = PROFILES.get(pname)
    if not p:
        return 'Normal', []
    role = p['role']
    mode = p['symptomsMode']
    use_flags = variant.get('use_animation_flags', False)
    if mode == 'List':
        syms = list(p['symptomsList'])
        if role in ('None', ''):
            role = update_role_from_symptoms(syms)
        return role, syms
    if mode == 'None':
        if role in ('None', ''):
            role = 'Normal'
        return role, []
    # Weights mode: use role rules (if role None -> None rule then UpdateRole)
    if role in ('None', ''):
        syms = generate_symptoms([('config', ['Disease', 'Mixed', 'Virus'], False)], pool, weights, curve, rng, use_flags=use_flags)
        return update_role_from_symptoms(syms), syms
    syms = generate_symptoms(rules_for_role(role, variant), pool, weights, curve, rng, use_flags=use_flags)
    return role, syms

def get_fixed_profiles(variant, company, day):
    d = DAYS[company][day - 1] if 0 < day <= len(DAYS[company]) else None
    fixed = {}
    if d:
        for m in d['mods']:
            if m['type'] == 'AddProfiles':
                for e in m['profiles']:
                    fixed[e['index']] = e['profile']
    perm = variant.get('fixed_index_perm', {}).get(company, {}).get(day)
    if perm and fixed:
        old = sorted(fixed)
        new = {}
        for oi, ni in zip(old, perm):
            new[ni] = fixed[oi]
        fixed = new
    return fixed

def get_dq_profiles(variant, company, day):
    d = DAYS[company][day - 1] if 0 < day <= len(DAYS[company]) else None
    out = []
    if d:
        for m in d['mods']:
            if m['type'] == 'DynamicQuests':
                for q in m['quests']:
                    info = DQ.get(q)
                    if info:
                        out.extend(info['profiles'])
    return out

def get_day_tools_sections(variant, company, day):
    """Available symptom sections for metrics, based on tool milestones."""
    if company == 'Chicago':
        return {sec for sec, dd in CHICAGO_SECTION_DAYS.items() if dd <= day}
    elif company == 'Miami':
        # scanner D1 -> Appearance; Electroshock D3; Hammer D5; Dog D7; XRay D9; UV (UVStick D11 + tower D9)
        md = {'Appearance': 1, 'Electroshock': 3, 'Hammer': 5, 'Dog': 7, 'XRay': 9, 'UV': 9}
        return {sec for sec, dd in md.items() if dd <= day}
    else:
        return {'Appearance', 'Thermopulsometer', 'Hammer', 'Stethoscope', 'XRay', 'Matioscope', 'UV'}

class DaySim:
    def __init__(self, variant, company, day):
        self.variant = variant; self.company = company; self.day = day
        self.pool = get_day_pool(variant, company, day)
        self.weights = get_day_weights(variant, company, day)
        self.curve = get_count_curve(variant, company, day)
        self.role_weights = get_day_roles(variant, company, day)
        self.fixed = get_fixed_profiles(variant, company, day)
        self.dq_profiles = get_dq_profiles(variant, company, day)
        d = DAYS[company][day - 1] if 0 < day <= len(DAYS[company]) else None
        self.count_range = tuple(d['count']) if d else (0, 0)
        cr = variant.get('count_ranges', {}).get(company, {}).get(day)
        if cr:
            self.count_range = tuple(cr)
        self.sections = get_day_tools_sections(variant, company, day)
        # pool restricted to sections visible with current tools (all should be; keep as guard)
        self.pool_visible = [t for t in self.pool if SYM[t]['section'] in self.sections or SYM[t]['section'] in ('Objects', 'Other', 'Unknown')]

    def simulate(self, rng):
        lo, hi = self.count_range
        if hi <= 0:
            return []
        n = rng.randint(lo, hi)
        npcs = [None] * n
        # fixed profiles
        for idx, pname in self.fixed.items():
            if idx < n:
                role, syms = gen_profile_profile_mode(pname, self.pool, self.weights, self.curve, self.variant, rng)
                npcs[idx] = {'role': role, 'syms': syms or [], 'kind': 'fixed', 'profile': pname}
        # special profiles (wildcards) from day >= 7
        free = [i for i in range(n) if npcs[i] is None]
        want_special = 0
        if self.variant.get('special_profiles', True) and self.day >= 7 and free:
            if self.day in self.variant.get('special_per_day', {}):
                want_special = self.variant['special_per_day'][self.day]
            else:
                want_special = 1.5
            if isinstance(want_special, float):
                # stochastic rounding
                lo_s = int(math.floor(want_special)); want_special = lo_s + (1 if rng.random() < (want_special - lo_s) else 0)
            want_special = min(want_special, max(0, len(free) - (1 if self.dq_profiles else 0)))
        # choose random free slots for special profiles
        rng.shuffle(free)
        special_slots = free[:want_special]
        free = free[want_special:]
        for idx in special_slots:
            # wildcard profile: Role None, symptoms via None rule + UpdateRole
            syms = generate_symptoms([('config', ['Disease', 'Mixed', 'Virus'], False)], self.pool, self.weights, self.curve, rng, use_flags=self.variant.get('use_animation_flags', False))
            role = update_role_from_symptoms(syms)
            npcs[idx] = {'role': role, 'syms': syms, 'kind': 'special', 'profile': None}
        # dynamic quest profile
        if self.dq_profiles and free:
            idx = free.pop(rng.randrange(len(free)))
            pname = rng.choice(self.dq_profiles)
            role, syms = gen_profile_profile_mode(pname, self.pool, self.weights, self.curve, self.variant, rng)
            npcs[idx] = {'role': role, 'syms': syms or [], 'kind': 'dq', 'profile': pname}
        # remaining random roles
        rw = self.role_weights
        rnames = list(rw.keys()); rprobs = [rw[r] for r in rnames]
        for idx in free:
            if not rnames:
                npcs[idx] = {'role': 'Normal', 'syms': [], 'kind': 'random', 'profile': None}; continue
            role = rng.choices(rnames, weights=rprobs, k=1)[0]
            syms = generate_symptoms(rules_for_role(role, self.variant), self.pool, self.weights, self.curve, rng, use_flags=self.variant.get('use_animation_flags', False))
            npcs[idx] = {'role': role, 'syms': syms, 'kind': 'random', 'profile': None}
        return npcs

if __name__ == '__main__':
    # quick self-test
    rng = random.Random(1)
    for day in (1, 4, 8, 13, 19, 25):
        ds = DaySim(default_variant(), 'Chicago', day)
        c = Counter()
        for _ in range(3000):
            npcs = ds.simulate(rng)
            for n in npcs:
                c[n['role']] += 1
        tot = sum(c.values())
        print(day, 'pool', len(ds.pool), 'weights cat', ds.weights['Categories'], 'curve', [(int(t), v) for t, v in ds.curve], 'roles%', {k: round(v / tot * 100, 1) for k, v in c.items()})
