"""Build the page's data files (one JSON per mixture) from the step 1 Aspen reports and tables.
Aspen printed about 8 stages of every column (ends and feed) and all stages of 29. The stages in between are filled by
solving the component balance on each stage with Aspen's own equilibrium table, pinned to the stages Aspen printed."""
import re, os, sys, json, numpy as np, pandas as pd
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'step1-binary-distillation')
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data'); os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.join(S, 'model'))
rd = lambda n: pd.read_csv(os.path.join(S, 'data', 'aspen', n+'.csv'))
K = dict(BT='Benzene / toluene', MW='Methanol / water', EW='Ethanol / water', AC='Acetone / chloroform', EBS='Ethylbenzene / styrene', PP='Propylene / propane')
Z = dict(BT=(.5, .99, .01), MW=(.4, .99, .01), EW=(.1, .84, .005), AC=(.6, .98, .4), EBS=(.58, .98, .01), PP=(.6, .995, .05))
SETS = ['long_run', 'short_run', 'pressure_feed_design', 'pressure_feed_fixedR']
num = lambda v: float(re.sub(r'(?<=\d)([-+]\d{3})$', r'E\1', v.replace(',', '')))   # Aspen drops the E in 0.1-137

def printed(path):
    """{case: {stage: [T, P, x, y, L, V]}} for the stages Aspen printed."""
    t = re.sub(r'\n ASPEN PLUS +PLAT:[^\n]*\n[^\n]*\n[^\n]*\n', '\n', open(path, errors='replace').read().replace('\r', '').replace('\f', '\n'))
    p = re.split(r'\n BLOCK: +(C\d+) +MODEL: RADFRAC *\n', t); out = {}
    for b, q in zip(p[1::2], p[2::2]):
        q = re.sub(r'\n BLOCK: +C\d+ +MODEL: RADFRAC \(CONTINUED\) *', '\n', q)
        if 'MOLE-Y-PROFILE' not in q: continue
        q = q[q.index('NOTE** REPORTED'):]
        def tab(a, z):
            s = q[q.index(a):]; s = s[:s.index(z, 20)]
            return {int(l.split()[0]): l.split() for l in s.split('\n') if l.split() and l.split()[0].isdigit()}
        T = tab('STAGE TEMPERATURE', 'STAGE     FLOW'); Fl = tab('STAGE     FLOW RATE', 'MASS FLOW'); X = tab('MOLE-X-PROFILE', '****  '); X = tab('MOLE-X-PROFILE', 'MOLE-Y-PROFILE'); Y = tab('MOLE-Y-PROFILE', 'K-VALUES')
        out[int(b[1:])] = {i: [num(T[i][1]), num(T[i][2]), num(X[i][1]), num(Y[i][1]), num(Fl[i][1]), num(Fl[i][2])] for i in sorted(X)}
    return out

class VLE:
    def __init__(s, g):
        s.P = sorted(g.P_bar.unique()); s.x = np.sort(g.x.unique())
        s.a = np.array([np.log(h.sort_values('x').rel_volatility.values) for _, h in g.groupby('P_bar')])
        s.T = np.array([h.sort_values('x').T_C.values for _, h in g.groupby('P_bar')])
        from scipy.interpolate import RectBivariateSpline as RB
        s.sa = RB(np.log(s.P), s.x, s.a, kx=2, ky=3); s.sT = RB(np.log(s.P), s.x, s.T, kx=2, ky=3)
    def y(s, x, P):
        e = np.exp(s.sa.ev(np.log(P), x)); return e*x/(1+(e-1)*x)
    def t(s, x, P): return s.sT.ev(np.log(P), x)

def fill(v, pr, N, NF, z):
    """Full x, y, T, L, V profile through the printed stages. Relative volatility is nudged so Aspen's printed y is matched."""
    a = sorted(pr); A = np.array([pr[i] for i in a]); n = np.arange(1, N+1)
    ip = lambda c: np.interp(n, a, A[:, c])
    P = ip(1); x = np.clip(ip(2), 1e-7, 1-1e-7); L = ip(4); V = ip(5); L[0] -= 0
    # flows: linear inside each section, never across the feed
    fix = np.zeros(N, bool); fix[[i-1 for i in a]] = True
    la = lambda x, y: np.log(y/(1-y)*(1-x)/x)
    corr = np.interp(n, a, la(A[:, 2], A[:, 3])-v.sa.ev(np.log(A[:, 1]), A[:, 2]))
    Yf = lambda x: (lambda e: e*x/(1+(e-1)*x))(np.exp(v.sa.ev(np.log(P), x)+corr))
    u = np.where(~fix)[0]
    from scipy.linalg import solve_banded
    ok = True
    for it in range(200):
        y = Yf(x); h = 1e-6*np.minimum(x, 1-x)+1e-12; dy = (Yf(x+h)-Yf(x-h))/(2*h)
        f = np.zeros(N); ab = np.zeros((3, N)); ab[1] = 1
        f[u] = L[u-1]*x[u-1]+V[u+1]*y[u+1]-(L[u]*x[u]+V[u]*y[u])
        # total balance residual of the interpolated flows is spread so constant x is a solution
        r = L[u-1]+V[u+1]-L[u]-V[u]; f[u] -= r*x[u]
        ab[1, u] = -(L[u]+V[u]*dy[u]+r); ab[2, u-1] = L[u-1]; ab[0, u+1] = V[u+1]*dy[u+1]
        d = solve_banded((1, 1), ab, -f); st = min(1, .2/max(np.abs(d).max(), 1e-12)); xn = x+st*d
        xn = np.where(xn <= 0, x*.2, np.where(xn >= 1, 1-(1-x)*.2, xn)); e = np.abs(xn-x).max(); x = xn
        if e < 1e-10: break
    else: ok = False
    x = np.where(fix, ip(2), x); y = Yf(x); y = np.where(fix, ip(3), y)
    dT = np.interp(n, a, A[:, 0]-v.t(A[:, 2], A[:, 1])); T = v.t(x, P)+dT
    return x, y, T, L, V, ok

if __name__ == '__main__':
    cf = pd.read_csv(os.path.join(S, 'aspen', 'cases_final.csv')); vle = rd('vle'); full = rd('tray_profiles'); rm = rd('rmin'); T = {s: rd(s) for s in SETS}
    for k, name in K.items():
        v = VLE(vle[vle.mixture == name]); pr = printed(os.path.join(S, 'aspen', 'reports', k+'_final.rep')); c = cf[cf.file == k]; rows = []
        rp = pd.read_csv(os.path.join(S, 'aspen', 'cases_replaced.csv')); rp = rp[rp.file == k]        # reruns that stand in for cases Aspen could not solve at first
        for tag, g in rp.groupby('report'):
            o = printed(os.path.join(S, 'aspen', 'reports', f'{k}_{tag}.rep')); pr.update({q.case: o[q.report_case] for q in g.itertuples()})
        worst = []; nfix = 0
        fp = full[full.mixture == name]
        for si, s in enumerate(SETS):
            d = T[s]; d = d[d.mixture == name]
            for i, r in enumerate(d.itertuples()):
                q = dict(s=si, P=float(r.P_top_bar), f=r.feed_spec, N=int(r.N_stages), nf=int(r.feed_stage))
                m = c[(c.set == s) & np.isclose(c.P_top_bar, r.P_top_bar) & (c.feed_spec == r.feed_spec) & (c.N_stages == r.N_stages) & (c.feed_stage == r.feed_stage)]
                if pd.notna(m.feed_T_C.iloc[0]): q['ft'] = round(float(m.feed_T_C.iloc[0]), 1)
                if str(getattr(r, 'reflux_basis', '')).startswith('raised'): q['low'] = 1       # reflux raised to the lowest that runs with this feed
                if r.aspen_status != 'converged': q['bad'] = r.aspen_status; rows.append(q); continue
                if s == 'short_run': m = m.iloc[(m.R_over_Rmin_target-r.R_over_Rmin).abs().argsort()[:1]]
                A = pr[int(m.case.iloc[0])]
                assert abs(A[1][2]-r.xD) < 2e-5 and abs(A[max(A)][0]-r.T_bottom_C) < 2e-2, (k, s, i, A[1], r.xD)
                z = Z[k][0]
                g = fp[np.isclose(fp.P_top_bar, r.P_top_bar) & np.isclose(fp.reflux_ratio, r.reflux_ratio, rtol=1e-5)] if s == 'long_run' else fp[:0]
                keys = [1, 2, 3, r.feed_stage-1, r.feed_stage, r.feed_stage+1, r.N_stages-1, r.N_stages]
                A8 = {j: A[j] for j in A if j in keys}
                x, y, t, L, V, ok = fill(v, A8, q['N'], q['nf'], z)
                if not ok: print('no fill', k, s, i, r.P_top_bar, r.feed_spec, r.reflux_ratio)
                if len(g) == q['N']:
                    worst.append((np.abs(x-g.x_light.values).max(), np.abs(t-g.T_C.values).max(), np.abs(V-g.V_kmol_h.values).max())); x, y, t, L, V = (g[c_].values for c_ in ('x_light', 'y_light', 'T_C', 'L_kmol_h', 'V_kmol_h')); q['full'] = 1
                L, V = np.array(L, float), np.array(V, float); L[0] = r.reflux_ratio*100*(z-Z[k][2])/(Z[k][1]-Z[k][2])
                o = lambda n: getattr(r, n, np.nan); n4 = lambda w, p=4: float(f'%.{p}g' % w)
                q.update(R=n4(r.reflux_ratio), m=round(r.R_over_Rmin, 3), xD=r.xD, xB=r.xB, bo=n4(r.boilup_ratio), Qc=n4(r.Q_cond_kW), Qr=n4(r.Q_reb_kW), fl=round(r.flood_pct, 1), ef=round(r.tray_eff, 3),
                    tr=int(r.actual_trays), H=round(r.height_m, 1), D=round(r.diameter_m, 2), cu=r.cooling_utility, hu=r.heating_utility, cap=round(r.capital), st=round(r.steam_per_yr), cw=round(r.cooling_per_yr), rec=round(r.recovery_light, 4),
                    x=[n4(w) for w in x], y=[n4(w) for w in y], T=[round(float(w), 1) for w in t], L=[n4(w) for w in L], V=[n4(w) for w in V], pr=sorted(A))
                rows.append(q)
        w = np.array(worst); print(k, len(rows), 'fill check on', len(w), 'full Aspen profiles: max |dx| %.4f, |dT| %.2f C, |dV| %.1f' % tuple(w.max(0)), w[:, 0].round(4))
        json.dump(None, open(os.devnull, 'w')); open(os.path.join(OUT, k+'.json'), 'w').write('[\n'+',\n'.join(json.dumps(q, separators=(',', ':')) for q in rows)+'\n]\n')
    vv = [dict(k=[a for a, b in K.items() if b == m][0], P=float(P), Rmin=float(rm[(rm.mixture == m) & np.isclose(rm.P_top_bar, P)].Rmin_aspen.iloc[0]), x=[round(q, 4) for q in g.x], y=[float('%.4g' % q) for q in g.y], T=[round(q, 2) for q in g.T_C]) for (m, P), g in vle.groupby(['mixture', 'P_bar'], sort=False)]
    open(os.path.join(OUT, 'vle.json'), 'w').write('[\n'+',\n'.join(json.dumps(q, separators=(',', ':')) for q in vv)+'\n]\n')
