"""Monte-Carlo QA of the compiled container's campaign model.

Runs full campaigns (default: 2500 Chicago, 1500 Miami, 1200 Endless) on
work/qz/audit/compiled_model.json with and without animation-flag modeling and
reports any violation of pool/tool/section/role/lock/flag invariants.
"""
import os, sys, json, random, statistics
from collections import Counter, defaultdict
_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)
for _p in (_HERE, _REPO):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import paths as P
if not os.path.exists(P.COMPILED_MODEL):
    raise SystemExit('missing %s; run sim/decode_container.py and sim/model_from_container.py first' % P.COMPILED_MODEL)
os.environ['QZ_MODEL_PATH'] = P.COMPILED_MODEL
import sim_core as SC

MODEL = SC.MODEL
NEW_TAGS = {'Symptom.Disease.KnockKnees','Symptom.Mixed.CrampFingers','Symptom.Virus.BentPosture','Symptom.Disease.Tremor',
            'Symptom.Disease.VaricoseVeins','Symptom.Mixed.BleedingWound','Symptom.Mixed.DeepScars','Symptom.Mixed.CompulsiveScratching',
            'Symptom.Virus.InvoluntaryGroaning','Symptom.Disease.ParasiteWorms','Symptom.Mixed.ParasiteLeeches','Symptom.Virus.InfectedCrawlers',
            'Symptom.Virus.RottenOrgans'}
TOOL_SEC = {
    'Tool.Flashlight': 'Appearance', 'Tool.Scanner': 'Appearance', 'Tool.Multitool': 'Thermopulsometer', 'Tool.Hammer': 'Hammer',
    'Tool.Stethoscope': 'Stethoscope', 'Tool.XRay': 'XRay', 'Tool.Matioscope': 'Matioscope', 'Tool.Dog': 'Dog',
    'Tool.Electroshock': 'Electroshock', 'Tool.UVStick': 'UV', 'Feature.Tools.UVTower': 'UV',
}

def day_assets_prefix(comp, day):
    if comp == 'Chicago': return f'DAY_Chicago{day:02d}'
    if comp == 'Miami': return f'DAY_Miami{day:02d}'
    names = ['DAY_EndlessChikago_intro'] + [f'DAY_EndlessChikago_{i}' for i in range(1, 8)] + ['DAY_EndlessChikago_Repeat']
    return names[day - 1]

def campaign_state(comp):
    """Cumulative sections, pool, opened, tool list per day from compiled model."""
    out = {}
    secs = set(); opened = set(); pool = set(); tools = set()
    supported = set(MODEL['companies'][comp]['supportedSections'])
    for i, d in enumerate(MODEL['days'][comp]):
        day = i + 1
        for m in d['mods']:
            if m['type'] == 'GiveTools':
                for t in m['tags']:
                    tools.add(t)
                    if t in TOOL_SEC: secs.add(TOOL_SEC[t])
            elif m['type'] == 'OpenFeatures':
                for t in m['tags']:
                    if t in TOOL_SEC: secs.add(TOOL_SEC[t])
            elif m['type'] == 'AddAvailableSymptom':
                pool.update(m['tags'])
            elif m['type'] == 'OpenSymptoms':
                opened.update(m['tags'])
        out[day] = {'secs': set(secs), 'opened': set(opened), 'pool': set(pool), 'tools': set(tools),
                    'fixed': SC.get_fixed_profiles(SC.default_variant(), comp, day),
                    'count': d['count'], 'roles': SC.get_day_roles(SC.default_variant(), comp, day)}
    return out

def run_qa(comp, n_campaigns, use_flags=True, seed=4242):
    rng = random.Random(seed)
    variant = SC.default_variant(); variant['use_animation_flags'] = use_flags
    variant['ill_cats'] = MODEL.get('generator_ill_cats', ['Disease'])
    cstate = campaign_state(comp)
    supported = set(MODEL['companies'][comp]['supportedSections'])
    issues = Counter(); issue_examples = {}
    new_counts = Counter(); new_npc_days = defaultdict(Counter)
    role_stats = Counter(); total_npcs = 0; total_sym = 0
    npc_by_symptom = Counter()
    flag_block_events = 0
    # determine first unlock day per tag & opened day
    first_add_day = {}; first_open_day = {}
    for day in sorted(cstate):
        for t in cstate[day]['pool']: first_add_day.setdefault(t, day)
        for t in cstate[day]['opened']: first_open_day.setdefault(t, day)

    for ci in range(n_campaigns):
        for day in sorted(cstate):
            d = MODEL['days'][comp][day - 1]
            if d['count'][1] <= 0: continue
            ds = SC.DaySim(variant, comp, day)
            npcs = ds.simulate(rng)
            st = cstate[day]
            # fixed indices present?
            for idx, pname in st['fixed'].items():
                if idx >= len(npcs) or npcs[idx].get('kind') != 'fixed' or npcs[idx].get('profile') != pname:
                    issues['fixed_slot_missing'] += 1
            # each NPC
            for npc in npcs:
                total_npcs += 1
                role = npc['role']; role_stats[role] += 1
                syms = npc['syms']; kind = npc['kind']
                total_sym += len(syms)
                tags = list(dict.fromkeys(syms))
                # category & section/tool validity
                for t in tags:
                    if t not in SC.SYM:
                        issues['unknown_tag'] += 1; issue_examples.setdefault('unknown_tag', (day, t)); continue
                    info = SC.SYM[t]
                    npc_by_symptom[t] += 1
                    if kind in ('random', 'special', 'dq') or (kind == 'fixed' and SC.PROFILES.get(npc.get('profile') or '', {}).get('symptomsMode') == 'Weights'):
                        if info['section'] not in st['secs']:
                            issues['section_not_yet_unlocked'] += 1
                            issue_examples.setdefault('section_not_yet_unlocked', (day, kind, t, info['section'], sorted(st['secs'])))
                        if info['section'] not in supported:
                            issues['section_not_supported'] += 1
                            issue_examples.setdefault('section_not_supported', (day, t, info['section']))
                        if t not in st['pool']:
                            issues['tag_not_in_day_pool'] += 1
                            issue_examples.setdefault('tag_not_in_day_pool', (day, kind, t))
                        if day < first_add_day.get(t, 999):
                            issues['before_unlock_day'] += 1
                            issue_examples.setdefault('before_unlock_day', (day, t, first_add_day.get(t)))
                        if t in NEW_TAGS and (t not in st['opened'] or day < first_open_day.get(t, 999)):
                            issues['new_tag_not_opened'] += 1
                            issue_examples.setdefault('new_tag_not_opened', (day, t, first_open_day.get(t)))
                    if t in NEW_TAGS:
                        new_counts[t] += 1; new_npc_days[t][day] += 1
                # category rules by role (random kind only)
                if kind == 'random':
                    cats = [SC.SYM[t]['category'] for t in syms if t in SC.SYM]
                    if role == 'Normal' and syms:
                        issues['normal_has_symptoms'] += 1
                    if role == 'Ill' and 'Virus' in cats:
                        issues['ill_has_virus_cat'] += 1
                    if role == 'Virus' and 'Virus' not in cats:
                        issues['virus_missing_red'] += 1
                    if role in ('QuarantineNormal', 'QuarantineZombie') and 'Virus' in cats:
                        issues['qn_qz_has_virus_cat'] += 1
                # lock invariants (forward): no later tag locked by earlier added tag
                locked_s = set(); locked_sec = set()
                for t in syms:
                    if t not in SC.SYM: continue
                    info = SC.SYM[t]
                    if t in locked_s or info['section'] in locked_sec:
                        issues['lock_violation'] += 1
                        issue_examples.setdefault('lock_violation', (day, kind, syms))
                        break
                    locked_s.update(SC.LOCK_SYM.get(t, ()))
                    locked_sec.update(SC.LOCK_SEC.get(t, ()))
                # flag conflict check among final tags: required flag of one blocked by another's blocking flag
                for t in tags:
                    info = SC.SYM.get(t, {})
                    req = set(info.get('requiredFlags') or [])
                    if not req: continue
                    for u in tags:
                        if u == t: continue
                        blk = set(SC.SYM.get(u, {}).get('blockingFlags') or [])
                        if req & blk:
                            issues['animation_flag_conflict'] += 1
                            issue_examples.setdefault('animation_flag_conflict', (day, kind, t, u, req & blk))
                            break
    return {
        'company': comp, 'campaigns': n_campaigns, 'total_npcs': total_npcs, 'total_symptoms': total_sym,
        'issues': dict(issues), 'examples': issue_examples,
        'role_stats': dict(role_stats),
        'new_counts': dict(new_counts), 'new_by_day': {k: dict(v) for k, v in new_npc_days.items()},
        'first_add_day': {t: first_add_day.get(t) for t in NEW_TAGS}, 'first_open_day': {t: first_open_day.get(t) for t in NEW_TAGS},
        'top_symptoms': npc_by_symptom.most_common(40),
    }

if __name__ == '__main__':
    res = {}
    for comp, n in (('Chicago', 2500), ('Miami', 1500), ('Endless', 1200)):
        for flags in (True, False):
            r = run_qa(comp, n, use_flags=flags, seed=4242)
            res[f'{comp}_{"flags" if flags else "noflags"}'] = r
            print(f'===== {comp} use_animation_flags={flags}: NPCs={r["total_npcs"]} issues={r["issues"]}')
            if r['examples']:
                for k, v in list(r['examples'].items())[:8]: print('   ex', k, ':', v)
    # new symptom counts table for Chicago flags run
    r = res['Chicago_flags']
    print('--- Chicago new symptom counts (per NPC) ---')
    for t in sorted(NEW_TAGS):
        print(f'  {t:38s} npc_hits={r["new_counts"].get(t,0):5d} first_add_day={r["first_add_day"][t]} first_open_day={r["first_open_day"][t]}')
    os.makedirs(P.AUDIT, exist_ok=True)
    json.dump(res, open(os.path.join(P.AUDIT, 'qa_result.json'), 'w'), indent=1, default=str)
    print('saved qa_result.json')
