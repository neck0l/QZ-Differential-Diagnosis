"""Design specification for QZ: Differential Diagnosis.

Single source of truth for the build: the 13-symptom unlock schedule, base and
per-day symptom weight maps, queue count curves, role mixes and NPC count
ranges. build/build_mod.py turns these tables into asset edits;
verify/verify_semantic.py checks the compiled container against them; sim/*
uses the same tables for Monte-Carlo balance testing.
"""
import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)
for _p in (os.path.join(_REPO, 'sim'), _HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import sim_core as SC

# ---- Symptom unlock schedule (Chicago) -------------------------------------
# Day 1 is the scripted tutorial day: its fixed survivor (DA_NPCChicago_01_1,
# QuarantineNormal with Mixed.Conjunctivitis) and its authored 7-symptom chart
# must stay untouched. The 13 Miami-level symptoms enter from Day 2 onward,
# grouped by category and by the tool that reveals them:
#   Day 2  - Disease animations (green; appearance check)
#   Day 4  - Mixed hands animation + Virus posture animation (Hammer day)
#   Day 6  - Disease/Mixed texture symptoms (appearance check)
#   Day 9  - Mixed hands animation + Virus vocal animation (Stethoscope day)
#   Day 16 - worm minigame set (X-Ray section; X-Ray tool arrives Day 13)
#   Day 19 - Virus rotten organs (X-Ray section; UV spotlight day)
NEW13_REVISED = {
    2: ['Symptom.Disease.KnockKnees', 'Symptom.Disease.Tremor'],
    4: ['Symptom.Mixed.CrampFingers', 'Symptom.Virus.BentPosture'],
    6: ['Symptom.Disease.VaricoseVeins', 'Symptom.Mixed.BleedingWound', 'Symptom.Mixed.DeepScars'],
    9: ['Symptom.Mixed.CompulsiveScratching', 'Symptom.Virus.InvoluntaryGroaning'],
    16: ['Symptom.Disease.ParasiteWorms', 'Symptom.Mixed.ParasiteLeeches', 'Symptom.Virus.InfectedCrawlers'],
    19: ['Symptom.Virus.RottenOrgans'],
}
NEW13_FLAT = [t for lst in NEW13_REVISED.values() for t in lst]

# ---- Base symptom weights ---------------------------------------------------
# Categories: Disease is the common green baseline, Mixed is a rare orange
# complication, Virus is uncommon enough that visible red signs are the
# exception rather than the default.
REV_CATS = {'Disease': 7.5, 'Mixed': 1.0, 'Virus': 3.5}

# Sections: Appearance (eyes, visible signs) is weighted below the tool-gated
# sections so a typical work-up needs more than a flashlight glance.
REV_SECS_CHI = {
    'Appearance': 4.5, 'Hammer': 6.5, 'Matioscope': 6.0, 'Objects': 2.0,
    'Stethoscope': 6.5, 'Thermopulsometer': 6.5, 'UV': 3.0, 'XRay': 7.0,
}

# Item weights. Rules of thumb:
#   * obvious Appearance Virus signs are low (0.45-0.6) -> red eyes are rare
#   * tool-gated Virus signs are high (1.8-2.2) -> infection is found by using tools
#   * mixed clues sit near Disease level -> orange is a fair warning, not a verdict
REV_ITEMS = {
    # Disease
    'Disease.YellowEyes': 1.0, 'Disease.Freckles': 1.0, 'Disease.Bruises': 1.15, 'Disease.RedSkin': 1.1, 'Disease.Herpes': 1.15,
    'Disease.NoseBleed': 1.25, 'Disease.Breath': 1.25, 'Disease.AbsentReflex': 1.35, 'Disease.OrgansBleed': 1.25, 'Disease.OrgansFatHepatosis': 1.1,
    'Disease.EyeAdenovirus': 1.0, 'Disease.EyeMillipede': 1.2, 'Disease.EyeDefaultWorm': 1.0, 'Disease.EyeRods': 1.0,
    'Disease.KnockKnees': 1.0, 'Disease.Tremor': 1.0, 'Disease.VaricoseVeins': 1.05, 'Disease.ParasiteWorms': 1.6,
    # Mixed
    'Mixed.Conjunctivitis': 1.2, 'Mixed.SkinCuts': 1.2, 'Mixed.HighTemp': 1.5, 'Mixed.HighPulse': 1.5, 'Mixed.HitAggression': 1.5,
    'Mixed.BreathIll': 1.5, 'Mixed.RedBruises': 1.2, 'Mixed.PaleSkin': 1.2, 'Mixed.SkinRash': 1.3, 'Mixed.MouthBlood': 1.2,
    'Mixed.OrgansColorDiff': 1.45, 'Mixed.Aggression': 0.9, 'Mixed.CrampFingers': 1.25, 'Mixed.CompulsiveScratching': 1.25,
    'Mixed.BleedingWound': 1.3, 'Mixed.DeepScars': 1.2, 'Mixed.EyeBacteriophage': 1.25, 'Mixed.EyeYellowBacteria': 1.25, 'Mixed.ParasiteLeeches': 1.6,
    # Virus
    'Virus.RedEyes': 0.55, 'Virus.BiteMark': 0.55, 'Virus.GreenSkin': 0.6, 'Virus.Necrosis': 0.6, 'Virus.NosePus': 0.6, 'Virus.EyePus': 0.6,
    'Virus.BentPosture': 0.45, 'Virus.InvoluntaryGroaning': 0.4,
    'Virus.ExtremeTemp': 1.9, 'Virus.ExtremePulse': 1.9, 'Virus.CrossedReflex': 2.0, 'Virus.VirusBreath': 2.0, 'Virus.EyeHIV': 2.0,
    'Virus.EyeBacilli': 2.0, 'Virus.OrgansMold': 2.0, 'Virus.OrgansNecrosis': 2.2, 'Virus.InfectedCrawlers': 1.8, 'Virus.RottenOrgans': 1.8,
    'Virus.UV.BiteMark': 1.3, 'Virus.UV.EyePus': 1.3, 'Virus.UV.Necrosis': 1.3, 'Virus.UV.NosePus': 1.3, 'Virus.UVBaggage': 1.0, 'Virus.ZombieBaggage': 1.0,
    'Unknown': 1.0,
}

# Miami-only item weights (Miami campaign items, including its level-exclusive symptoms).
REV_ITEMS_MIAMI = {
    'Disease.ThoracicCollapse': 1.3, 'Mixed.VestibularAtaxia': 1.4, 'Virus.AggressiveNeuralReflex': 1.9,
    'Disease.DogPredatoryAlert': 1.2, 'Virus.DogHostile': 1.9, 'Disease.BurnMark': 1.2,
    'Mixed.SubsurfaceBruising': 1.3, 'Disease.SurgicalScar': 1.1, 'Virus.ConcealedBiteMark': 1.9,
}

# ---- Queue count curves (number of symptoms rolled per NPC) -----------------
# Keys are symptom counts, values are relative weights. Every curve peaks at 1-2
# symptoms with a short tail; Day 4 has its own broader curve.
CURVE_CHICAGO = [(1, 17), (2, 14), (3, 10), (4, 6), (5, 4), (6, 2), (8, 1)]
CURVE_ENDLESS = [(1, 17), (2, 14), (3, 10), (4, 6), (5, 4), (6, 2), (7, 1), (8, 1)]
CURVE_DAY4 = [(1, 11), (2, 14), (3, 11), (4, 6), (5, 4), (6, 2), (7, 1), (8, 1)]

# ---- Per-day spotlight modifiers (replace the base modifier on that day) ----
# Chicago: Day 2/4/9/13/16/19 put a soft spotlight on the tool that matters
# around that point in the campaign. Day 19 accumulates on top of the base UV weight.
DAY_WEIGHTS_CHICAGO = {
    2: [{'weights': {'Sections': {'Thermopulsometer': 8.0}}, 'accum': False}],
    4: [{'weights': {'Sections': {'Hammer': 8.5}}, 'accum': False}],
    9: [{'weights': {'Sections': {'Stethoscope': 8.5}}, 'accum': False}],
    13: [{'weights': {'Sections': {'XRay': 9.0}}, 'accum': False}],
    16: [{'weights': {'Sections': {'Matioscope': 8.5}}, 'accum': False}],
    19: [{'weights': {'Sections': {'UV': 7.0}}, 'accum': True}],
}

# Miami: softer spotlights than the shipped single-item spikes.
DAY_WEIGHTS_MIAMI = {
    2: [{'weights': {'Items': {'Disease.KnockKnees': 1.8, 'Virus.BentPosture': 0.7}}, 'accum': False}],
    3: [{'weights': {'Sections': {'Electroshock': 8.5}}, 'accum': False}],
    4: [{'weights': {'Items': {'Disease.BurnMark': 1.8, 'Mixed.CrampFingers': 2.0}}, 'accum': False}],
    5: [{'weights': {'Sections': {'Hammer': 8.5}}, 'accum': False}],
    6: [{'weights': {'Items': {'Virus.InvoluntaryGroaning': 0.9}}, 'accum': False}],
    7: [{'weights': {'Sections': {'Dog': 9.0}}, 'accum': False}],
    8: [{'weights': {'Categories': {'Mixed': 1.0, 'Disease': 7.5, 'Virus': 3.5}, 'Sections': {'Appearance': 8.0}, 'Items': {'Mixed.Aggression': 2.2, 'Mixed.CompulsiveScratching': 2.2}}, 'accum': False}],
    9: [{'weights': {'Sections': {'UV': 9.0}}, 'accum': False}],
    11: [{'weights': {'Sections': {'UV': 9.0}}, 'accum': False}],
    12: [{'weights': {'Sections': {'XRay': 9.5}, 'Items': {'Virus.RottenOrgans': 2.4}}, 'accum': False}],
}

# ---- NPC count ranges per queue (X..Y) --------------------------------------
# Low X values keep every fixed/profile slot present (X is always above the
# highest fixed-profile index); Y varies irregularly day to day.
COUNT_RANGES_CHICAGO = {
    1: [5, 6], 2: [6, 7], 3: [7, 8], 4: [6, 8], 5: [7, 9], 6: [6, 8], 7: [5, 8], 8: [5, 7], 9: [8, 10], 10: [9, 12],
    11: [7, 11], 12: [8, 10], 13: [10, 12], 14: [8, 10], 15: [9, 12], 16: [9, 11], 17: [6, 11], 18: [5, 7], 19: [9, 14],
    20: [8, 15], 21: [8, 14], 22: [7, 13], 23: [7, 13], 24: [9, 16], 25: [14, 17], 26: [12, 15], 27: [0, 0],
}
COUNT_RANGES_MIAMI = {
    1: [8, 10], 2: [8, 10], 3: [8, 11], 4: [8, 10], 5: [8, 11], 6: [8, 10], 7: [8, 11], 8: [8, 11], 9: [8, 11],
    10: [8, 11], 11: [8, 10], 12: [8, 10], 13: [8, 10], 14: [8, 10], 15: [0, 0],
}
COUNT_RANGES_ENDLESS = {
    1: [8, 9], 2: [8, 9], 3: [8, 10], 4: [8, 10], 5: [8, 9], 6: [8, 10], 7: [8, 9], 8: [8, 10], 9: [8, 9],
}


def _load_roles(name):
    with open(os.path.join(_REPO, 'model', name), encoding='utf-8') as f:
        return {int(day): weights for day, weights in json.load(f).items()}


def revised_core():
    """Return the full shipped design as a sim_core variant dict."""
    v = SC.default_variant()
    v['name'] = 'revised'
    v['pool_add'] = {'Chicago': NEW13_REVISED, 'Endless': {1: NEW13_FLAT}}
    v['ill_cats'] = ['Disease', 'Mixed']
    v['base_weights'] = {
        'Chicago': {'Categories': dict(REV_CATS), 'Sections': dict(REV_SECS_CHI), 'Items': dict(REV_ITEMS)},
        'Endless': {'Categories': dict(REV_CATS), 'Sections': dict(REV_SECS_CHI), 'Items': dict(REV_ITEMS)},
        'Miami': {
            'Categories': dict(REV_CATS),
            'Sections': {'Appearance': 4.5, 'Hammer': 6.0, 'XRay': 6.5, 'Dog': 6.0, 'Electroshock': 6.0, 'UV': 6.0},
            'Items': {**REV_ITEMS, **REV_ITEMS_MIAMI},
        },
    }
    v['base_count_curve'] = {'Chicago': CURVE_CHICAGO, 'Endless': CURVE_ENDLESS, 'Miami': CURVE_CHICAGO}
    v['count_curves'] = {'Chicago': {4: CURVE_DAY4}, 'Miami': {4: CURVE_DAY4}}
    v['day_weights'] = {'Chicago': DAY_WEIGHTS_CHICAGO, 'Miami': DAY_WEIGHTS_MIAMI}
    v['roles'] = {
        'Chicago': _load_roles('revised_roles_chicago.json'),
        'Miami': _load_roles('revised_roles_miami.json'),
        'Endless': _load_roles('revised_roles_endless.json'),
    }
    v['count_ranges'] = {'Chicago': COUNT_RANGES_CHICAGO, 'Miami': COUNT_RANGES_MIAMI, 'Endless': COUNT_RANGES_ENDLESS}
    return v


if __name__ == '__main__':
    import metrics
    v = revised_core()
    pd = metrics.run_variant(v, 'Chicago', range(1, 28), n_trials=1000, seed=1)
    metrics.summarize(pd, 'REVISED', days_subset=set(range(1, 27)), verbose=True)
