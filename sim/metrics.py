import sys, random, statistics, math, json, os
from collections import Counter, defaultdict
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import sim_core as SC

def day_sections(ds):
    secs = set()
    for t in ds.pool:
        s = SC.SYM[t]['section']
        if s in ds.sections:
            secs.add(s)
    return sorted(secs)

def npc_metrics(npc, ds, secs):
    syms = npc['syms']
    tags = list(dict.fromkeys(syms))
    cats = {SC.SYM[t]['category'] for t in syms if t in SC.SYM}
    secs_present = {SC.SYM[t]['section'] for t in syms if t in SC.SYM}
    red_secs = {SC.SYM[t]['section'] for t in syms if t in SC.SYM and SC.SYM[t]['category'] == 'Virus'}
    K = len(secs)
    r = len(red_secs & set(secs))
    red_cost = (K + 1) / (r + 1) if r > 0 else K + 1
    red_worst = (K - r + 1) if r > 0 else K + 1
    return {
        'role': npc['role'], 'kind': npc['kind'],
        'n_inst': len(syms), 'n_uniq': len(tags),
        'n_sec': len(secs_present), 'secs': secs_present,
        'cats': cats,
        'has_red': 'Virus' in cats, 'app_red': 'Appearance' in red_secs,
        'red_secs': red_secs, 'red_cost': red_cost, 'red_worst': red_worst,
        'orange_only': ('Mixed' in cats) and ('Virus' not in cats),
        'ill_orange': (npc['role'] == 'Ill') and ('Mixed' in cats),
        'any_symptom': len(syms) > 0,
        'K': K,
    }

def run_variant(variant, company='Chicago', days=range(1, 28), n_trials=1200, seed=123):
    rng = random.Random(seed)
    per_day = []
    for day in days:
        ds = SC.DaySim(variant, company, day)
        secs = day_sections(ds)
        K = len(secs)
        recs = []
        for _ in range(n_trials):
            npcs = ds.simulate(rng)
            recs.append([npc_metrics(npc, ds, secs) for npc in npcs])
        allm = [m for dr in recs for m in dr]
        rand = [m for m in allm if m['kind'] == 'random']
        norm = lambda xs: statistics.mean(xs) if xs else 0.0
        gr = lambda role: [m for m in rand if m['role'] == role]
        viruses = gr('Virus')
        # ambiguity load: all NPCs that present orange-only (Mixed present, no red) OR Ill-with-Mixed
        ambig = lambda dr: sum(1 for m in dr if m['orange_only'] or m['ill_orange'])
        out = {
            'day': day, 'K': K, 'secs': secs, 'pool': len(ds.pool),
            'npc_mean': norm([len(dr) for dr in recs]),
            'fixed_share': (sum(1 for m in allm if m['kind'] == 'fixed') / len(allm) if allm else 0),
            'role_share_random': {r: (len(gr(r)) / len(rand) if rand else 0) for r in SC.ROLES},
            'sym_inst': norm([m['n_inst'] for m in rand]),
            'sym_uniq': norm([m['n_uniq'] for m in rand]),
            'sym_uniq_all': norm([m['n_uniq'] for m in allm]),
            'n_sec_mean': norm([m['n_sec'] for m in rand]),
            'p_sec1': norm([1 if m['n_sec'] <= 1 else 0 for m in rand]),
            'p_sec3p': norm([1 if m['n_sec'] >= 3 else 0 for m in rand]),
            'p_sec4': norm([1 if m['n_sec'] >= 4 else 0 for m in rand]),
            'ill_rate_mixed': (sum(1 for m in gr('Ill') if m['ill_orange']) / len(gr('Ill')) if gr('Ill') else 0),
            'ill_mean_sym': norm([m['n_uniq'] for m in gr('Ill')]),
            'virus_app_red': (sum(1 for m in viruses if m['app_red']) / len(viruses) if viruses else 0),
            'virus_red_cost': norm([m['red_cost'] for m in viruses]),
            'virus_red_worst': norm([m['red_worst'] for m in viruses]),
            'virus_p_cost1': (sum(1 for m in viruses if m['red_cost'] <= 1.0001) / len(viruses) if viruses else 0),
            'virus_p_cost2': (sum(1 for m in viruses if m['red_cost'] <= 2.0001) / len(viruses) if viruses else 0),
            'virus_hasred': (sum(1 for m in viruses if m['has_red']) / len(viruses) if viruses else 0),
            'virus_mean_sym': norm([m['n_uniq'] for m in viruses]),
            'virus_mean_redcat': norm([sum(1 for t in set() ) for m in viruses]) if False else 0,
            'mean_ambig_total': norm([ambig(dr) for dr in recs]),
            'mean_ambig_orange': norm([sum(1 for m in dr if m['orange_only']) for dr in recs]),
            'mean_ill_orange': norm([sum(1 for m in dr if m['ill_orange']) for dr in recs]),
            'mean_virus_cases': norm([sum(1 for m in dr if m['role'] in ('Virus', 'QuarantineZombie', 'UVVirus')) for dr in recs]),
            'p_ambig_gt3': norm([1 if ambig(dr) > 3 else 0 for dr in recs]),
            'p_ambig_gt4': norm([1 if ambig(dr) > 4 else 0 for dr in recs]),
            'mean_sections_workup': norm([sum(m['n_sec'] for m in dr) for dr in recs]),
            'mean_ambiguous_tools_workup': norm([sum(m['n_sec'] for m in dr if m['orange_only'] or m['ill_orange']) for dr in recs]),
            'p_npc_symptomatic': norm([sum(1 for m in dr if m['any_symptom']) / max(1, len(dr)) for dr in recs]),
            'mean_unique_by_role': {r: norm([m['n_uniq'] for m in gr(r)]) for r in SC.ROLES},
            'mean_sec_by_role': {r: norm([m['n_sec'] for m in gr(r)]) for r in SC.ROLES},
        }
        per_day.append(out)
    return per_day

def summarize(per_day, label, days_subset=None, verbose=False):
    pdd = [d for d in per_day if (days_subset is None or d['day'] in days_subset)]
    keys = ['npc_mean', 'sym_inst', 'sym_uniq', 'n_sec_mean', 'p_sec1', 'p_sec3p', 'p_sec4', 'ill_rate_mixed', 'ill_mean_sym',
            'virus_app_red', 'virus_red_cost', 'virus_red_worst', 'virus_p_cost1', 'virus_p_cost2', 'virus_hasred', 'virus_mean_sym',
            'mean_ambig_total', 'mean_ambig_orange', 'mean_ill_orange', 'p_ambig_gt3', 'p_ambig_gt4', 'mean_sections_workup', 'mean_ambiguous_tools_workup']
    print(f'--- {label} ---')
    for k in keys:
        print(f'  {k:26s} {statistics.mean(d[k] for d in pdd):8.3f}')
    if verbose:
        for d in pdd:
            print(f"D{d['day']:02d} n={d['npc_mean']:.1f} pool={d['pool']:2d} uniq={d['sym_uniq']:.2f} sec={d['n_sec_mean']:.2f} p1={d['p_sec1']:.2f} p3+={d['p_sec3p']:.2f} | IllMix={d['ill_rate_mixed']:.2f} ill#{d['mean_ill_orange']:.2f} ambig={d['mean_ambig_total']:.2f} >3:{d['p_ambig_gt3']:.2f} >4:{d['p_ambig_gt4']:.2f} | Vir appRed={d['virus_app_red']:.2f} cost={d['virus_red_cost']:.2f} <=1:{d['virus_p_cost1']:.2f} <=2:{d['virus_p_cost2']:.2f} hasRed={d['virus_hasred']:.2f}")

if __name__ == '__main__':
    pdb = run_variant(SC.default_variant(), 'Chicago', range(1, 28), n_trials=1000, seed=1)
    summarize(pdb, 'BASELINE all days 1-26', days_subset=set(range(1, 27)), verbose=True)
