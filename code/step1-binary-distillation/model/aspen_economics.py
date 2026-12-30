"""Turn the final Aspen reports into tables with sizes and costs. Duties, temperatures, compositions, reflux and boilup are
Aspen's. Column diameter, tray efficiency and flooding use Aspen's vapour and liquid loads (overall balance at each section)
through the Fair and O'Connell correlations with physical properties from the Python model."""
import os, sys, numpy as np, pandas as pd
from multiprocessing import Pool
from study import CASES, Col, econ, BAR, OUT, F
from make_aspen_design import final_table, A
KEEP = ['T_top_C','T_bottom_C','xD','xB','boilup_ratio','Q_cond_kW','Q_reb_kW','aspen_status']


def scaled(col, r):
    """Stage profile at Aspen's N, feed and reflux from the Python model, with vapour/liquid loads and duties set to Aspen's."""
    N, NF, R = int(r.N_stages), int(r.feed_stage), float(r.R_aspen)
    sp = r.feed_spec if str(r.feed_spec)[:1] == 'T' else float(str(r.feed_spec)[2:])
    s = col.run(N, NF, R, r.P_top_bar*BAR, sp)
    if s is None or r.Q_reb_kW <= 0: return None
    s = dict(s); s['V'] = s['V'].copy(); s['L'] = s['L'].copy()
    k = (r.boilup_ratio*s['B'])/s['V'][-1] if s['V'][-1] > 1 else 1.                       # stripping-section vapour
    s['V'][NF:] *= np.clip(k, .5, 2.)
    s['Qc'], s['Qr'] = float(r.Q_cond_kW), float(r.Q_reb_kW); s['xD'], s['xB'] = float(r.xD), float(r.xB)
    s['T'] = s['T'].copy(); s['T'][0], s['T'][-1] = r.T_top_C+273.15, r.T_bottom_C+273.15
    return s


def job(a):
    k, g = a; col = Col(k); m = col.m; c = CASES[k]; out = []; hw = None
    b = g[(g.set == 'pressure_feed_design') & (g.P_top_bar == c['P'][c['base']]) & (g.feed_spec == 'q=1.0')].iloc[0]
    be = econ(m, scaled(col, b)); hw = dict(Dcol=be['diameter_m'], trays=be['actual_trays'], Ac=be['Ac_m2'], Ar=be['Ar_m2'])
    for _, r in g.iterrows():
        d = dict(set=r.set, mixture=r.mixture, P_top_bar=r.P_top_bar, feed_spec=r.feed_spec, Rmin=r.Rmin, R_over_Rmin=r.R_aspen/r.Rmin if pd.notna(r.R_aspen) else np.nan,
                 N_stages=r.N_stages, feed_stage=r.feed_stage, reflux_ratio=r.R_aspen, **{q: r[q] for q in KEEP}, **({'reflux_basis': r.reflux_basis} if r.set == 'pressure_feed_fixedR' else {}))
        solve_R = r.set in ('long_run', 'pressure_feed_design')
        if r.aspen_status == 'converged' and solve_R and abs(r.xD-c['xD']) > 2e-4: d['aspen_status'] = 'reflux limit reached'
        if d['aspen_status'] == 'converged':
            s = scaled(col, r)
            if s is None: d['aspen_status'] = 'no reboiler duty needed'
            else:
                e = econ(m, s, hw=hw if r.set == 'short_run' else None); d.update(e)
                if r.set == 'short_run':
                    d.update(within_flood_limit=e['flood_pct'] <= 100, meets_spec=r.xD >= c['xD']-1e-4, extra_utility_vs_design_per_yr=e['opex_per_yr']-be['opex_per_yr'])
                d['recovery_light'] = s['D']*r.xD/(F*c['z'])
        out.append(d)
    print(k, len(out), pd.Series([o['aspen_status'] for o in out]).value_counts().to_dict(), flush=True)
    return pd.DataFrame(out)


if __name__ == '__main__':
    t = final_table()
    with Pool(4) as p: r = pd.concat(p.map(job, [(k, t[t.file == k]) for k in CASES], chunksize=1), ignore_index=True)
    os.makedirs(os.path.join(OUT, 'aspen'), exist_ok=True)
    for s, g in r.groupby('set'):
        g = g.dropna(axis=1, how='all')
        if s == 'short_run': g = g.drop(columns=[q for q in g if q.startswith(('TAC','cum_cost','PV_cost'))])
        g.drop(columns='set').to_csv(os.path.join(OUT, 'aspen', s+'.csv'), index=False)
