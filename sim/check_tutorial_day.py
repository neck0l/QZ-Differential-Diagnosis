"""Tutorial-day and early-unlock safety checks against the compiled container.

Verifies:
  * Chicago Day 1's generator pool and symptom chart are exactly the authored
    7-symptom set from model/baseline_model.json (no new animations leak into
    the scripted tutorial day)
  * the two fixed Day 1 tutorial profiles keep their authored role and symptoms
  * across 4,000 simulated Day 1 queues no new symptom ever spawns
  * Day 2 only rolls the Day 2 additions (KnockKnees, Tremor)
  * Day 4 rolls the Day 4 additions (CrampFingers, BentPosture) and nothing later
"""
import json
import os
import random
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)
for _p in (_HERE, _REPO, os.path.join(_REPO, 'build')):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import paths as P

if not os.path.exists(P.COMPILED_MODEL):
    raise SystemExit('missing %s; run sim/decode_container.py and sim/model_from_container.py first' % P.COMPILED_MODEL)
os.environ['QZ_MODEL_PATH'] = P.COMPILED_MODEL
import sim_core as SC
import variants

BASE_MODEL = json.load(open(os.path.join(P.MODEL_DIR, 'baseline_model.json'), encoding='utf-8'))
NEW = set(variants.NEW13_FLAT)
EXP_DAY2 = {'Symptom.Disease.KnockKnees', 'Symptom.Disease.Tremor'}
EXP_DAY4 = EXP_DAY2 | {'Symptom.Mixed.CrampFingers', 'Symptom.Virus.BentPosture'}
errors = []


def mods_tags(day_entry, mtype):
    tags = []
    for m in day_entry['mods']:
        if m['type'] == mtype:
            tags.extend(m['tags'])
    return sorted(set(tags))


def observe_new(day, rng, n=2000):
    ds = SC.DaySim(variant, 'Chicago', day)
    seen = set()
    for _ in range(n):
        for npc in ds.simulate(rng):
            seen.update(t for t in npc['syms'] if t in NEW)
    return seen


def main():
    comp_days = SC.DAYS['Chicago']
    base_days = BASE_MODEL['days']['Chicago']
    for mtype in ('AddAvailableSymptom', 'OpenSymptoms'):
        got = mods_tags(comp_days[0], mtype)
        exp = mods_tags(base_days[0], mtype)
        if got != exp:
            errors.append('Day 1 %s differs from authored baseline: %s vs %s' % (mtype, got, exp))
        if set(got) & NEW:
            errors.append('Day 1 %s contains new symptoms: %s' % (mtype, sorted(set(got) & NEW)))
    print('Day 1 chart/pool tags:', len(mods_tags(comp_days[0], 'AddAvailableSymptom')),
          '| matches authored baseline:', mods_tags(comp_days[0], 'AddAvailableSymptom') == mods_tags(base_days[0], 'AddAvailableSymptom'))

    print('=== Chicago pools by day (compiled container) ===')
    prev = set()
    for day in range(1, 27):
        pool = set(SC.get_day_pool(variant, 'Chicago', day))
        new_today = sorted(pool - prev)
        prev = pool
        if day in (1, 2, 4, 6, 9, 13, 16, 19, 26):
            print('D%02d pool=%2d new=%s' % (day, len(pool), [t.split('.')[-1] for t in new_today]))
        if day == 1 and len(pool) != 7:
            errors.append('Day 1 pool size is %d, expected 7' % len(pool))

    rng = random.Random(1)
    ds = SC.DaySim(variant, 'Chicago', 1)
    bad = 0
    total = 0
    for _ in range(4000):
        for npc in ds.simulate(rng):
            total += 1
            if any(t in NEW for t in npc['syms']):
                bad += 1
    print('Day 1 simulated NPCs:', total, 'with any new symptom:', bad)
    if bad:
        errors.append('%d Day 1 NPCs rolled a new symptom' % bad)

    # scripted tutorial profiles must stay at their authored slots
    slot_of = {pname: idx for idx, pname in ds.fixed.items()}
    expected_fixed = {
        'DA_NPCChicago_01_1': ('QuarantineNormal', ['Symptom.Mixed.Conjunctivitis']),
        'DA_NPCChicago_01_2': ('Normal', []),
    }
    for pname, (role, syms) in expected_fixed.items():
        if pname not in slot_of:
            errors.append('fixed tutorial profile missing from Day 1: ' + pname)
    if not errors:
        fixed_ok = True
        for _ in range(1000):
            npcs = ds.simulate(rng)
            for pname, (role, syms) in expected_fixed.items():
                npc = npcs[slot_of[pname]]
                if npc.get('role') != role or list(npc.get('syms') or []) != syms or npc.get('kind') != 'fixed':
                    fixed_ok = False
        print('Day 1 fixed tutorial profiles intact over 1,000 queues:', fixed_ok)
        if not fixed_ok:
            errors.append('fixed tutorial profile mismatch on Day 1')

    d2 = observe_new(2, rng)
    print('Day 2 new symptoms observed:', sorted(t.split('.')[-1] for t in d2))
    if d2 != EXP_DAY2:
        errors.append('Day 2 new symptoms %s != expected %s' % (sorted(d2), sorted(EXP_DAY2)))
    d4 = observe_new(4, rng)
    print('Day 4 new symptoms observed:', sorted(t.split('.')[-1] for t in d4))
    if d4 != EXP_DAY4:
        errors.append('Day 4 new symptoms %s != expected %s' % (sorted(d4), sorted(EXP_DAY4)))

    if errors:
        print('errors:', len(errors))
        for e in errors:
            print(' -', e)
        return 1
    print('TUTORIAL-DAY CHECK OK')
    return 0


if __name__ == '__main__':
    variant = SC.default_variant()
    variant['use_animation_flags'] = True
    variant['ill_cats'] = SC.MODEL.get('generator_ill_cats', ['Disease'])
    sys.exit(main())
