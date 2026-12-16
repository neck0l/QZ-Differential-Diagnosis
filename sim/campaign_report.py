"""Compare the shipped design against the base game across all three campaigns.

Writes work/qz/audit/campaign_report.json and prints the headline metric table
used in the README (baseline vs revised for Chicago, Miami and Endless).
"""
import json
import os
import statistics
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)
for _p in (_HERE, os.path.join(_REPO, 'build'), _REPO):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import paths as P
import sim_core as SC
import metrics
import variants

KEYS = ['sym_uniq', 'n_sec_mean', 'p_sec1', 'p_sec3p', 'ill_rate_mixed', 'mean_ill_orange', 'mean_ambig_total',
        'p_ambig_gt3', 'p_ambig_gt4', 'virus_app_red', 'virus_red_cost', 'virus_p_cost2', 'virus_hasred']


def compact(per_day, days_filter):
    days = [x for x in per_day if days_filter(x['day'])]
    return {k: round(statistics.mean(x[k] for x in days), 3) for k in KEYS}


def main():
    out = {}
    campaigns = (
        ('Chicago', range(1, 28), lambda d: 1 <= d <= 26, 1200, 2026),
        ('Miami', range(1, 16), lambda d: 1 <= d <= 14, 1000, 2027),
        ('Endless', range(1, 10), lambda d: True, 1000, 2028),
    )
    for comp, days, filt, trials, seed in campaigns:
        for name, v in (('baseline', SC.default_variant()), ('revised', variants.revised_core())):
            pd = metrics.run_variant(v, comp, days, n_trials=trials, seed=seed)
            summary = compact(pd, filt)
            out['%s_%s' % (comp, name)] = {
                'summary': summary,
                'per_day': [{k: (round(val, 4) if isinstance(val, float) else val) for k, val in d.items() if not isinstance(val, dict)} for d in pd],
            }
            print(comp, name, summary)
    os.makedirs(P.AUDIT, exist_ok=True)
    with open(os.path.join(P.AUDIT, 'campaign_report.json'), 'w') as f:
        json.dump(out, f, indent=1)
    print('saved campaign_report.json')


if __name__ == '__main__':
    main()
