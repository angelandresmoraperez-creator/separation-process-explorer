"""Six-mixture binary distillation study. Writes CSV files to ../data."""
import os, sys, json, pickle
from multiprocessing import Pool
import numpy as np, pandas as pd
import prices
from column import Mixture, solve, brentq

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
F = 100.0            # kmol/h
HOURS = 8000.0       # operating hours per year
BAR = 1e5
RMULT = [1.02, 1.05, 1.1, 1.15, 1.2, 1.3, 1.4, 1.5, 1.75, 2.0, 2.5, 3.0]

# P list in bar (condenser). base = index of base-case pressure. dP in kPa per equilibrium stage: zero,
# except under vacuum where the drop sets the bottoms temperature.
CASES = {
 'BT':  dict(name='Benzene / toluene', ids=['benzene','toluene'], method='NRTL', scenario='Near-ideal benchmark',
             z=.50, xD=.99, xB=.01, P=[.5,1.01325,2,3.5,5], base=1, dP=0.),
 'MW':  dict(name='Methanol / water', ids=['methanol','water'], method='NRTL', scenario='Wide-boiling, non-ideal, no azeotrope',
             z=.40, xD=.99, xB=.01, P=[.5,1.01325,2,3.5,5], base=1, dP=0.),
 'EW':  dict(name='Ethanol / water', ids=['ethanol','water'], method='NRTL', scenario='Minimum-boiling azeotrope caps distillate purity',
             z=.10, xD=.84, xB=.005, P=[.5,1.01325,2,3.5,5], base=1, dP=0.),
 'AC':  dict(name='Acetone / chloroform', ids=['acetone','chloroform'], method='NRTL', scenario='Maximum-boiling azeotrope caps bottoms purity',
             z=.60, xD=.98, xB=.40, P=[.5,1.01325,2,3.5,5], base=1, dP=0.),
 'EBS': dict(name='Ethylbenzene / styrene', ids=['ethylbenzene','styrene'], method='NRTL', scenario='Heat-sensitive, run under vacuum',
             z=.58, xD=.98, xB=.01, P=[.05,.1,.2,.4,1.01325], base=1, dP=.3),
 'PP':  dict(name='Propylene / propane', ids=['propylene','propane'], method='PR', scenario='Close-boiling, high pressure, very tall column',
             z=.60, xD=.995, xB=.05, P=[8,12,16,20,25], base=3, dP=0.),
}
FEEDS = ['Tbub-40', 'Tbub-20', 1.0, .75, .5, .25, 0.0, 'Tdew+20', 'Tdew+40']

STEAM = [('LP steam (6 bar, 160 C)', 433.15, prices.LP), ('MP steam (11 bar, 184 C)', 457.15, prices.MP),
         ('HP steam (42 bar, 254 C)', 527.15, prices.HP)]
COOL = [('Cooling water (30-40 C)', 303.15, 313.15, 5., prices.CW), ('Chilled water (5-15 C)', 278.15, 288.15, 5., prices.CHILLED),
        ('Refrigerant (-20 C)', 253.15, 253.15, 5., prices.R20), ('Refrigerant (-50 C)', 223.15, 223.15, 5., prices.R50)]


def econ(m, s, Dcol=None, hw=None):
    """Hydraulics, equipment size and cost. Pass Dcol/hw to rate an existing column (dict of fixed sizes)."""
    N, x, P, L, V = s['N'], s['x'], s['P'], s['L'], s['V']
    i = np.arange(1, N)                                       # column trays + reboiler vapour
    y = s['y'][i]
    Mv = y*m.MW[0]+(1-y)*m.MW[1]; Ml = x[i]*m.MW[0]+(1-x[i])*m.MW[1]
    rl, rv = m.get('rhoL', x[i], P[i]), m.get('rhoV', x[i], P[i])
    sg = np.maximum(m.get('sig', x[i], P[i]), 1e-3)
    mv, ml = V[i]*Mv/3600, L[i]*Ml/3600
    Flv = np.clip(ml/mv*np.sqrt(rv/rl), .01, 1.)
    C = .0105+8.127e-4*610**.755*np.exp(-1.463*Flv**.842)     # Fair chart, 610 mm tray spacing
    uf = C*(sg/.02)**.2*np.sqrt((rl-rv)/rv)
    An = mv/rv/uf                                             # net area at 100 % flood
    Dreq = float(np.sqrt(4*np.max(An[:-1])/.8/.88/np.pi))
    rated = hw is not None
    Dc = hw['Dcol'] if rated else max(Dreq, .3)
    flood = float(np.max(An[:-1])/(np.pi/4*Dc**2*.88))
    al = np.exp(m.get('lna', x, P)); mu = m.get('mu', x, P)*1e3
    ae = np.maximum(al, 1/al)
    Eo = float(np.clip(.492*np.mean(mu*ae)**-.245, .3, 1.))
    trays = hw['trays'] if rated else int(np.ceil((N-2)/Eo))
    H = trays*.61*1.2
    Tc, Tr = s['T'][0], s['T'][-1]
    for cn, ti, to, app, cp in COOL:
        if Tc-to >= app: break
    a, b = Tc-ti, Tc-to
    dTc = min(a if abs(a-b) < 1e-9 else (a-b)/np.log(a/b), 35.)
    for sn, ts, sp in STEAM:
        if ts-Tr >= 20: break
    dTr = min(ts-Tr, 35.)
    Ac, Ar = s['Qc']/.852/dTc, max(s['Qr'], 1e-6)/.568/dTr
    if rated: Acost, Arcost = hw['Ac'], hw['Ar']
    else: Acost, Arcost = Ac, Ar
    pg = max(P[0]/BAR-1.013, 0)
    Fp = 1+max(0., .0074*(pg-3.48)+.00023*(pg-3.48)**2) if pg > 3.48 else 1.
    cs = 17640*Dc**1.066*H**.802*Fp; ct = 229*Dc**1.55*trays
    chx = 7296*(Acost**.65+Arcost**.65)
    cv = 0.
    if P[0] < .95e5:                                          # steam-jet vacuum system (Seider)
        t = P[0]/133.322; W = 5+(.0298+.03088*np.log(t)-5.733e-4*np.log(t)**2)*(np.pi/4*Dc**2*H/.0283168)**.66
        cv = 1640*(W/t)**.41
    cs, ct, chx, cv = (prices.ESC*q for q in (cs, ct, chx, cv))      # 2006 dollars to today
    cap = cs+ct+chx+cv
    ost, ocw = s['Qr']*3.6e-3*HOURS*sp, s['Qc']*3.6e-3*HOURS*cp
    op = ost+ocw
    kg = D_kg(m, s)
    r = dict(flood_pct=100*flood, tray_eff=Eo, actual_trays=trays, height_m=H, diameter_m=Dc, Ac_m2=Ac, Ar_m2=Ar,
             cooling_utility=cn, heating_utility=sn, cost_shell=cs, cost_trays=ct, cost_exchangers=chx, cost_vacuum=cv,
             capital=cap, steam_per_yr=ost, cooling_per_yr=ocw, opex_per_yr=op)
    r['TAC_3yr_payback'] = cap/3+op
    for n in (1, 5, 10, 20): r[f'cum_cost_{n}yr'] = cap+n*op
    r['PV_cost_20yr_10pct'] = cap+op*(1-1.1**-20)/.1
    r['utility_cost_per_t_distillate'] = op/(kg*HOURS/1000)
    r['TAC_per_t_distillate'] = r['TAC_3yr_payback']/(kg*HOURS/1000)
    return r


def D_kg(m, s): return s['D']*(s['xD']*m.MW[0]+(1-s['xD'])*m.MW[1])


class Col:
    def __init__(self, key):
        self.key = key; c = self.c = CASES[key]
        ps = np.array(c['P'])*BAR; extra = 1000*c['dP']*(260 if key == 'PP' else 150)
        self.m = Mixture(c['ids'], c['method'], ps[0]*.98, ps[-1]+extra, nP=13 if key != 'PP' else 7,
                         nx=81 if key != 'PP' else 41)
        self.D = F*(c['z']-c['xB'])/(c['xD']-c['xB'])
        self.dP = c['dP']*1e3

    def feed(self, spec, P):
        if isinstance(spec, str):
            Tb, Td = self.m.feed(self.c['z'], P, q=1.)[0], self.m.feed(self.c['z'], P, q=0.)[0]
            T = (Tb if spec[:4] == 'Tbub' else Td)+float(spec[4:])
            return self.m.feed(self.c['z'], P, T=T)
        return self.m.feed(self.c['z'], P, q=spec)

    def run(self, N, NF, R, Pt, spec, x0=None, h=None):
        if h is None: h = self.feed(spec, Pt+self.dP*(NF-2))
        s = solve(self.m, N, NF, self.D, R, F, self.c['z'], h[2], Pt, self.dP, x0)
        if s is None and x0 is not None: s = solve(self.m, N, NF, self.D, R, F, self.c['z'], h[2], Pt, self.dP)
        if s: s['Tf'], s['q'] = h[0], h[1]
        return s

    def req_R(self, N, NF, Pt, spec, guess=None):
        """Reflux ratio that meets xD (and so xB, since D is fixed). None if out of reach."""
        tgt = self.c['xD']; h = self.feed(spec, Pt+self.dP*(NF-2)); last = [None]
        g = lambda s: np.log((1-tgt)/max(1-s['xD'], 1e-12))
        def f(lr):
            s = self.run(N, NF, np.exp(lr), Pt, spec, last[0], h)
            if s is None: return -5.
            last[0] = s['x']; return g(s)
        lo, hi = np.log(.02), np.log(60.)
        if guess:
            a, b = np.log(guess*.93), np.log(guess*1.07)
            if f(a) < 0 < f(b): lo, hi = a, b
        if f(hi) < 0: return None
        return float(np.exp(brentq(f, lo, hi, xtol=1e-6)))

    def best(self, N, Pt, spec, frac=.5, guess=None):
        """Feed stage that needs the least reflux for a given N."""
        memo = {}
        def r(nf):
            nf = int(min(max(nf, 2), N-1))
            if nf not in memo: memo[nf] = self.req_R(N, nf, Pt, spec, guess) or 1e9
            return memo[nf], nf
        step = max(1, N//8); cur = r(round(frac*N))
        if cur[0] >= 1e9:
            cur = min(r(k) for k in range(2, N, max(1, N//10)))
        while True:
            n = min(r(cur[1]-step), r(cur[1]+step))
            if n[0] < cur[0]: cur = n
            elif step == 1: break
            else: step = max(1, step//2)
        return cur if cur[0] < 1e9 else None


def curve(col, Pt, spec):
    """R(N) with optimum feed stage, from few stages to an effectively infinite column."""
    big = 230 if col.key == 'PP' else 130 if col.key == 'EBS' else 90
    b = col.best(big, Pt, spec, .5); Rmin = b[0]; fr = b[1]/big
    rows = {}; N = big; g = Rmin
    step = 6 if col.key == 'PP' else 3 if col.key == 'EBS' else 1
    # coarse walk down in N until R exceeds 3.3 Rmin
    while N > 4:
        N = int(max(3, N-max(step, round(N*.08))))
        r = col.best(N, Pt, spec, fr, g)
        if r is None: break
        rows[N] = r; g = r[0]; fr = r[1]/N
        Rmin = min(Rmin, r[0])       # with a pressure drop, extra stages stop helping
        if r[0] > 3.3*Rmin and r[0] > Rmin+1.: break
    return Rmin, rows


def minN(col, Pt, spec, R, rows):
    """Smallest N (and its best feed stage) whose required reflux is <= R."""
    ns = sorted(rows)
    ok = [n for n in ns if rows[n][0] <= R]
    if not ok: return None
    hi = ok[0]; lo = max([n for n in ns if n < hi], default=2)
    while hi-lo > 1:
        mid = (hi+lo)//2
        if mid not in rows: rows[mid] = col.best(mid, Pt, spec, rows[hi][1]/hi, rows[hi][0]) or (1e9, 2)
        if rows[mid][0] <= R: hi = mid
        else: lo = mid
    return hi, rows[hi][1]


def summ(col, s, e, **k):
    c = col.c
    r = dict(mixture=c['name'], **k, N_stages=s['N'], feed_stage=s['NF'], reflux_ratio=s['R'], boilup_ratio=s['V'][-1]/s['B'],
             feed_T_C=s['Tf']-273.15, feed_q=s['q'], xD=s['xD'], xB=s['xB'], recovery_light=s['D']*s['xD']/(F*c['z']),
             T_top_C=s['T'][0]-273.15, T_bottom_C=s['T'][-1]-273.15, P_bottom_bar=s['P'][-1]/BAR,
             Q_cond_kW=s['Qc'], Q_reb_kW=s['Qr'], **e)
    return r


def job(key):
    col = Col(key); c = col.c; m = col.m
    vle, pt, rat, tray, prof, short, meta = [], [], [], [], [], [], []
    for P in c['P']:
        x = np.r_[0, np.linspace(.01, .99, 99), 1]
        y = m.y(x, P*BAR); T = m.get('T', x, P*BAR)-273.15
        a = np.exp(m.get('lna', x, P*BAR))
        for q in zip(x, y, T, a): vle.append(dict(mixture=c['name'], P_bar=P, x=q[0], y=q[1], T_C=q[2], rel_volatility=q[3]))
    Pb = c['P'][c['base']]
    Rm0, rows0 = curve(col, Pb*BAR, 1.0)
    Nb, NFb = minN(col, Pb*BAR, 1.0, 1.2*Rm0, rows0)
    # --- A: same column, pressure x feed condition
    base = col.run(Nb, NFb, 1.2*Rm0, Pb*BAR, 1.0); be = econ(m, base)
    hw = dict(Dcol=be['diameter_m'], trays=be['actual_trays'], Ac=be['Ac_m2'], Ar=be['Ar_m2'])
    for P in c['P']:
        for sp in FEEDS:
            tag = dict(P_top_bar=P, feed_spec=(f'q={sp}' if not isinstance(sp, str) else sp))
            s = col.run(Nb, NFb, 1.2*Rm0, P*BAR, sp)
            if s and s['Qr'] > 0: rat.append(summ(col, s, econ(m, s), **tag))
            R = col.req_R(Nb, NFb, P*BAR, sp)
            if R is None: pt.append(dict(mixture=c['name'], **tag, status='spec not reachable with this column')); continue
            s = col.run(Nb, NFb, R, P*BAR, sp)
            ok = s is not None and s['Qr'] > 0
            pt.append(dict(summ(col, s, econ(m, s), **tag), status='ok') if ok else dict(mixture=c['name'], **tag, status='no solution'))
    # --- B: trays vs reflux at each pressure (long run: column designed for each R)
    for P in c['P']:
        Rm, rows = (Rm0, rows0) if P == Pb else curve(col, P*BAR, 1.0)
        meta.append(dict(mixture=c['name'], P_top_bar=P, Rmin=Rm))
        for k in RMULT:
            n = minN(col, P*BAR, 1.0, k*Rm, rows)
            if n is None: continue
            s = col.run(n[0], n[1], k*Rm, P*BAR, 1.0); e = econ(m, s)
            tray.append(summ(col, s, e, P_top_bar=P, Rmin=Rm, R_over_Rmin=k))
            if P == Pb and k in (1.05, 1.2, 1.5, 2.0, 3.0):
                al = np.exp(m.get('lna', s['x'], s['P']))
                for i in range(s['N']):
                    prof.append(dict(mixture=c['name'], P_top_bar=P, R_over_Rmin=k, stage=i+1,
                        role='condenser' if i == 0 else 'reboiler' if i == s['N']-1 else 'feed' if i == s['NF']-1 else 'tray',
                        T_C=s['T'][i]-273.15, P_bar=s['P'][i]/BAR, x_light=s['x'][i], y_light=s['y'][i],
                        L_kmol_h=s['L'][i], V_kmol_h=s['V'][i], rel_volatility=al[i]))
    # --- C: short run: base column already built, reflux raised
    for k in [.8, .9, 1., 1.05, 1.1, 1.15, 1.2, 1.25, 1.3, 1.4, 1.5, 1.75, 2., 2.5, 3.]:
        s = col.run(Nb, NFb, k*Rm0, Pb*BAR, 1.0)
        if s is None: continue
        e = econ(m, s, hw=hw)
        r = summ(col, s, e, P_top_bar=Pb, Rmin=Rm0, R_over_Rmin=k)
        r['within_flood_limit'] = e['flood_pct'] <= 100
        r['meets_spec'] = s['xD'] >= c['xD']-1e-6
        r['extra_utility_vs_design_per_yr'] = e['opex_per_yr']-be['opex_per_yr']
        for w in ('TAC_3yr_payback','cum_cost_1yr','cum_cost_5yr','cum_cost_10yr','cum_cost_20yr','PV_cost_20yr_10pct','TAC_per_t_distillate'): r.pop(w)
        short.append(r)
    chk = max(base['mb'], base['eb'])
    print(key, 'Rmin %.4f N %d NF %d TAC %.0f chk %.1e' % (Rm0, Nb, NFb, be['TAC_3yr_payback'], chk), flush=True)
    return dict(vle=vle, pressure_feed_design=pt, pressure_feed_fixedR=rat, reflux_trays_longrun=tray, tray_profiles=prof,
                reflux_existing_column=short, rmin=meta)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    keys = sys.argv[1:] or list(CASES)
    with Pool(4) as p: res = p.map(job, keys, chunksize=1)
    for t in res[0]:
        pd.DataFrame([r for d in res for r in d[t]]).to_csv(os.path.join(OUT, t+'.csv'), index=False)
