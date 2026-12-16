"""Print fully worked sample queues (Days 2, 11 and 22) from the compiled model."""
import os, sys, random, json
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

SECTION_TOOL = {
    'Appearance': 'Flashlight/eyes' + '',
    'Thermopulsometer': 'Multitool (temp/pulse)',
    'Hammer': 'Hammer (reflex)',
    'Stethoscope': 'Stethoscope (breath)',
    'XRay': 'X-Ray',
    'Matioscope': 'Matioscope',
    'UV': 'UV Tower',
    'Objects': 'Baggage/Objects',
    'Other': 'Special',
}

def ded(role, syms):
    syms = [t for t in syms if t in SC.SYM]
    tags = list(dict.fromkeys(syms))
    cats = {SC.SYM[t]['category'] for t in syms if t in SC.SYM}
    red = 'Virus' in cats
    mixed = 'Mixed' in cats
    if red:
        secs = sorted({SC.SYM[t]['section'] for t in syms if SC.SYM[t]['category'] == 'Virus'})
        return f"RED sign present ({'/'.join(secs)}) -> infected, certainty 100% -> LIQUIDATE"
    if mixed:
        return "Orange-only (Mixed present, no red after full workup) -> could be Ill/QN/QZ -> QUARANTINE (or Syringe to resolve; QN recovers, QZ turns)"
    if tags:
        return "Disease-only green signs, no red, no orange -> benign sickness -> BLOCK (certain)"
    return "No symptoms -> healthy -> BLOCK (certain)"

def describe(day, seed, want_min_virus=1, want_ambig=True, want_multisection=True):
    variant = SC.default_variant(); variant['use_animation_flags'] = True
    variant['ill_cats'] = SC.MODEL.get('generator_ill_cats', ['Disease'])
    for s in range(seed, seed + 500):
        rng = random.Random(s * 7919 + day * 101)
        ds = SC.DaySim(variant, 'Chicago', day)
        npcs = ds.simulate(rng)
        roles = [n['role'] for n in npcs]
        vir = sum(1 for r in roles if r == 'Virus')
        ill = sum(1 for r in roles if r == 'Ill')
        norm = sum(1 for r in roles if r == 'Normal')
        amb = 0; multi = 0; appred = 0
        for n in npcs:
            tags = set(n['syms']); cats = {SC.SYM[t]['category'] for t in tags if t in SC.SYM}
            if ('Mixed' in cats and 'Virus' not in cats) or (n['role'] == 'Ill' and 'Mixed' in cats): amb += 1
            secs = {SC.SYM[t]['section'] for t in tags if t in SC.SYM}
            if len(secs) >= 3: multi += 1
            if n['role'] == 'Virus' and any(t in SC.SYM and SC.SYM[t]['category'] == 'Virus' and SC.SYM[t]['section'] == 'Appearance' for t in tags): appred += 1
        ok = vir >= want_min_virus and ill >= 1 and norm >= 1 and (amb >= 1 if want_ambig else True) and (multi >= 1 if want_multisection else True)
        # also ensure virus with hidden red (not appearance) exists for mid/late
        hiddenred = any(n['role'] == 'Virus' and not any(t in SC.SYM and SC.SYM[t]['category'] == 'Virus' and SC.SYM[t]['section'] == 'Appearance' for t in n['syms']) for n in npcs)
        if day >= 11 and not hiddenred: ok = False
        if ok:
            return s, ds, npcs
    return None, None, None

if __name__ == '__main__':
    out = {}
    for day, seedbase, req in ((2, 11, dict(want_ambig=True, want_multisection=False)), (11, 11, dict(want_ambig=True, want_multisection=True)), (22, 11, dict(want_ambig=True, want_multisection=True))):
        s, ds, npcs = describe(day, seedbase, **req)
        print('\n' + '=' * 100)
        print(f'SAMPLE DAY {day} (seed-search hit {s}) | pool={len(ds.pool)} | weights roles={ {k: round(v*100,1) for k,v in ds.role_weights.items()} } | countRange={ds.count_range} | sections={sorted(ds.sections)}')
        print(f'  Fixed profiles: {ds.fixed} | DQ quests: {[ (m.get("quests") if m["type"]=="DynamicQuests" else None) for m in SC.DAYS["Chicago"][day-1]["mods"] if m["type"]=="DynamicQuests"] }')
        rows = []
        for i, n in enumerate(npcs):
            nid = day * 1000 + i + 1
            by_sec = {}
            for t in n['syms']:
                if t not in SC.SYM: continue
                sec = SC.SYM[t]['section']; cat = SC.SYM[t]['category']
                by_sec.setdefault(sec, []).append(f"{t.replace('Symptom.','')}[{cat}]")
            print(f"\n  #{i} ID {nid} | true role: {n['role']} | kind={n['kind']}" + (f" | profile={n.get('profile')}" if n.get('profile') else ''))
            print(f"     symptoms: {[(t.replace('Symptom.','')) for t in n['syms']] or '(none)'}")
            for sec in ('Appearance', 'Thermopulsometer', 'Hammer', 'Stethoscope', 'XRay', 'Matioscope', 'UV', 'Objects', 'Other'):
                if sec in by_sec:
                    print(f"       {SECTION_TOOL.get(sec, sec):24s}: {', '.join(by_sec[sec])}")
            tags = set(n['syms'])
            if n['role'] == 'Normal' and not n['syms']: print('     no tools needed -> healthy')
            print(f"     TOOL WORKUP: {sorted(set(SC.SYM[t]['section'] for t in n['syms'] if t in SC.SYM)) or ['none']}  |  {ded(n['role'], n['syms'])}")
            rows.append({'index': i, 'id': nid, 'role': n['role'], 'kind': n['kind'], 'profile': n.get('profile'), 'symptoms': n['syms']})
        out[day] = {'seed': s, 'pool': len(ds.pool), 'roles': ds.role_weights, 'count_range': ds.count_range, 'sections': sorted(ds.sections), 'fixed': ds.fixed, 'npcs': rows}
    os.makedirs(P.AUDIT, exist_ok=True)
json.dump(out, open(os.path.join(P.AUDIT, 'sample_days.json'), 'w'), indent=1)
