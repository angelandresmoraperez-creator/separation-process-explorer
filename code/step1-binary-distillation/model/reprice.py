"""Apply prices.py to every saved table without rerunning the columns: only prices and the equipment multiplier differ, so only cost columns
change. Safe to run twice: the multiplier already in a table is read back from its tray cost."""
import os, pandas as pd
import prices
from study import STEAM, COOL, OUT, HOURS
P = {**{s[0]: s[2] for s in STEAM}, **{c[0]: c[4] for c in COOL}}
for n in ('pressure_feed_design', 'pressure_feed_fixedR', 'reflux_existing_column', 'reflux_trays_longrun', 'aspen/long_run', 'aspen/short_run', 'aspen/pressure_feed_design', 'aspen/pressure_feed_fixedR'):
    f = os.path.join(OUT, n+'.csv'); d = pd.read_csv(f); k = d.steam_per_yr.notna(); old = d.opex_per_yr.copy(); per = d.utility_cost_per_t_distillate/old
    d.loc[k, 'steam_per_yr'] = (d.Q_reb_kW*3.6e-3*HOURS*d.heating_utility.map(P))[k]; d.loc[k, 'cooling_per_yr'] = (d.Q_cond_kW*3.6e-3*HOURS*d.cooling_utility.map(P))[k]
    now = (d.cost_trays/(229*d.diameter_m**1.55*d.actual_trays)).median()
    for c in ('cost_shell', 'cost_trays', 'cost_exchangers', 'cost_vacuum', 'capital'): d[c] *= prices.ESC/now
    d['opex_per_yr'] = d.steam_per_yr+d.cooling_per_yr; op = d.opex_per_yr
    d['utility_cost_per_t_distillate'] = op*per
    if 'TAC_3yr_payback' in d:
        d['TAC_3yr_payback'] = d.capital/3+op; d['PV_cost_20yr_10pct'] = d.capital+op*(1-1.1**-20)/.1; d['TAC_per_t_distillate'] = d.TAC_3yr_payback*per
        for y in (1, 5, 10, 20): d[f'cum_cost_{y}yr'] = d.capital+y*op
    if 'extra_utility_vs_design_per_yr' in d:                 # the design's own bill, recovered from its duties: extra = opex - design
        c = d.extra_utility_vs_design_per_yr; base = {}
        ref = pd.read_csv(os.path.join(OUT, ('aspen/' if n.startswith('aspen') else '')+'pressure_feed_design.csv'))       # repriced earlier in this loop for Python, below for Aspen
        for m, g in d.groupby('mixture'):
            b0 = (old-c)[g.index].median(); r = ref[(ref.mixture == m) & (ref.feed_spec == ('q=1.0' if n.startswith('aspen') else ref.feed_spec[ref.feed_spec.astype(str).isin(['1.0', 'q=1.0'])].iloc[0]))]
            r = r[r.P_top_bar == g.P_top_bar.iloc[0]].iloc[0]; b = r.Q_reb_kW*3.6e-3*HOURS*P[r.heating_utility]+r.Q_cond_kW*3.6e-3*HOURS*P[r.cooling_utility]; base[m] = (round(b0), round(b))
            d.loc[g.index, 'extra_utility_vs_design_per_yr'] = op[g.index]-b
        print(n, 'design bill old, new:', base)
    d.to_csv(f, index=False); print(n, len(d), 'utilities x%.2f to x%.2f' % ((op/old).min(), (op/old).max()))
