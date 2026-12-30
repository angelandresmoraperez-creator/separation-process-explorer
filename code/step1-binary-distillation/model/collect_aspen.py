"""Tidy the Aspen results: equilibrium tables, stage profiles, the stage/reflux grid, minimum reflux and the Aspen-Python comparison."""
import os, re, numpy as np, pandas as pd
from study import CASES, OUT
from make_aspen_design import table, solved, rmin, A, REP
from parse_aspen import parse
O = os.path.join(OUT, 'aspen'); sv = lambda d, n: d.to_csv(os.path.join(O, n+'.csv'), index=False)
# status wording; numbers of columns that did not solve are blanked
for n in ('long_run','short_run','pressure_feed_design','pressure_feed_fixedR'):
    d = pd.read_csv(os.path.join(O, n+'.csv')); bad = ~d.aspen_status.isin(['converged'])
    if bad.any(): d.loc[bad, [c for c in d if c not in ('mixture','P_top_bar','feed_spec','Rmin','N_stages','feed_stage','aspen_status')]] = np.nan
    if n == 'pressure_feed_fixedR': d.loc[bad, 'aspen_status'] = 'no solution: feed vapour already exceeds what this reflux can condense'
    if n == 'pressure_feed_design': d.loc[bad, 'aspen_status'] = 'Aspen did not converge (vapour-rich feed)'
    if n == 'long_run': d = d.drop_duplicates(['mixture','P_top_bar','N_stages','feed_stage'])
    d = d.dropna(axis=1, how='all'); sv(d, n)
# VLE
cv = pd.read_csv(os.path.join(A, 'cases_vle.csv')); out = []
for k, g in cv.groupby('file', sort=False):
    t = open(os.path.join(REP, k+'_vle.rep'), errors='replace').read().replace('\r', '')
    p = re.split(r'\n BLOCK: +E(\d+) +MODEL: FLASH2 *\n', t); d = {}
    for i, b in zip(p[1::2], p[2::2]):
        T = float(re.search(r'OUTLET TEMPERATURE +C +(\S+)', b).group(1)); ra = re.search(r'\n +A +(\S+) +(\S+) +(\S+) +(\S+)', b[b.index('V-L PHASE'):]).groups(); rb = re.search(r'\n +B +(\S+) +(\S+) +(\S+) +(\S+)', b[b.index('V-L PHASE'):]).groups()
        d[int(i)] = dict(x_check=float(ra[1]), y=float(ra[2]), T_C=T, rel_volatility=float(ra[3])/float(rb[3]))
    out.append(pd.concat([g.reset_index(drop=True), pd.DataFrame([d[i] for i in g.case])], axis=1))
v = pd.concat(out, ignore_index=True); assert (v.x-v.x_check).abs().max() < 1e-4; sv(v[['mixture','P_bar','x','y','T_C','rel_volatility']], 'vle')
pv = pd.read_csv(os.path.join(OUT, 'vle.csv'))
az = []
for (m, P), g in v.groupby(['mixture','P_bar'], sort=False):
    h = pv[(pv.mixture == m) & (pv.P_bar == P)]
    def zero(x, a):
        s = np.log(a); j = np.where(s[:-1]*s[1:] < 0)[0]; return float(x[j[0]]+(x[j[0]+1]-x[j[0]])*s[j[0]]/(s[j[0]]-s[j[0]+1])) if len(j) else np.nan
    az.append(dict(mixture=m, P_bar=P, azeotrope_x_aspen=zero(g.x.values, g.rel_volatility.values), azeotrope_x_python=zero(h.x.values, h.rel_volatility.values),
        max_dT_C=np.abs(np.interp(g.x, h.x, h.T_C)-g.T_C).max(), max_dy=np.abs(np.interp(g.x, h.x, h.y)-g.y).max()))
az = pd.DataFrame(az); sv(az, 'vle_aspen_vs_python'); print(az.round(3).to_string())
# profiles
cf = pd.read_csv(os.path.join(A, 'cases_final.csv')); out = []
for k, g in cf.groupby('file', sort=False):
    o, p = parse(os.path.join(REP, k+'_final.rep'))
    for _, r in g[g.case.isin(p)].iterrows():
        q = pd.DataFrame(p[r.case]); n = len(q); q.insert(0, 'mixture', r.mixture); q.insert(1, 'P_top_bar', r.P_top_bar); q.insert(2, 'R_over_Rmin_target', r.R_over_Rmin_target); q.insert(3, 'reflux_ratio', o[r.case]['reflux_ratio'])
        q.insert(5, 'role', ['condenser' if i == 1 else 'reboiler' if i == n else 'feed' if i == r.feed_stage else 'tray' for i in q.stage]); out.append(q)
sv(pd.concat(out), 'tray_profiles'); print(len(pd.concat(out)))
# grid + Rmin
s = solved(); s.insert(0, 'mixture', s.file.map(lambda k: CASES[k]['name'])); s = s.rename(columns={'R_aspen':'reflux_ratio_needed'}).sort_values(['file','P_top_bar','N_stages','feed_stage'], kind='stable')
rm = s.groupby(['file','P_top_bar']).reflux_ratio_needed.min(); s['R_over_Rmin'] = [r.reflux_ratio_needed/rm[r.file, r.P_top_bar] for r in s.itertuples()]
o = {k: i for i, k in enumerate(CASES)}; s = s.sort_values('file', key=lambda x: x.map(o), kind='stable'); sv(s.drop(columns=['file','aspen_status']), 'stages_vs_reflux_grid'); print(len(s))
pr = pd.read_csv(os.path.join(OUT, 'rmin.csv')).rename(columns={'Rmin':'Rmin_python'}); nm = {c['name']: k for k, c in CASES.items()}
pr['Rmin_aspen'] = [rm[nm[r.mixture], r.P_top_bar] for r in pr.itertuples()]; sv(pr, 'rmin'); print(pr.round(3).to_string())
# comparison at identical N, feed stage, reflux, pressure and feed
c = pd.read_csv(os.path.join(A, 'cases.csv')); py = {q: pd.read_csv(os.path.join(OUT, q+'.csv')) for q in c.set.unique()}; out = []
for k, g in c.groupby('file', sort=False):
    a, _ = parse(os.path.join(REP, k+'.rep')); f = pd.concat([py[q][py[q].mixture == CASES[k]['name']].assign(set=q) for q in ('pressure_feed_fixedR','reflux_trays_longrun','reflux_existing_column')], ignore_index=True)
    assert len(f) == len(g) and np.allclose(f.reflux_ratio, g.reflux_ratio)
    for i in g.case:
        r, b = f.loc[i], a[i]; d = dict(mixture=r.mixture, study=r['set'], P_top_bar=r.P_top_bar, feed_spec=r.get('feed_spec') if isinstance(r.get('feed_spec'), str) else 'q=1.0', N_stages=int(r.N_stages), feed_stage=int(r.feed_stage), reflux_ratio=r.reflux_ratio)
        for q in ('xD','xB','T_top_C','T_bottom_C','Q_cond_kW','Q_reb_kW'): d[q+'_aspen'] = b[q] if b['aspen_status'] == 'converged' else np.nan; d[q+'_python'] = r[q]
        out.append(dict(d, aspen_status=b['aspen_status']))
q = pd.DataFrame(out); sv(q, 'aspen_vs_python'); print(len(q), (q.aspen_status != 'converged').sum())
