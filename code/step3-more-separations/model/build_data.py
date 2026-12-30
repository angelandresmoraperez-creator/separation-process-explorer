"""Aspen reports -> the page's JSON files (one per unit) and CSV tables. Flows, compositions, temperatures and duties are Aspen's.
Sizes and costs are correlations on the step 1 basis (Luyben-type formulas in 2006 dollars, brought to today with prices.ESC, 8,000 h/yr)."""
import os, sys, json, csv, math, rep
sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'step1-binary-distillation', 'model')); import prices
HERE = os.path.dirname(os.path.abspath(__file__)); AS = os.path.join(HERE, '..', 'aspen'); RP = os.path.join(AS, 'reports')
OUT = os.path.join(HERE, '..', '..', '..', 'data'); CSV = os.path.join(HERE, '..', 'data')
HRS, GJ = 8000., 3.6e-3*8000               # kW -> GJ/yr
STEAM = [('LP steam (6 bar, 160 C)', 160, prices.LP, 2083), ('MP steam (11 bar, 184 C)', 184, prices.MP, 2000)]
COOL = [('Cooling water (30-40 C)', 30, 40, prices.CW), ('Chilled water (5-15 C)', 5, 15, prices.CHILLED), ('Refrigerant (-20 C)', -20, -20, prices.R20), ('Refrigerant (-50 C)', -50, -50, prices.R50)]
ELEC, WATER, SOLV, ACET = prices.ELEC, prices.WATER, 2.4, 1.0  # $/GJ; $/t process water; $/kg solvent; $/kg acetone. Looked up 2026-12-26: electricity 9.16 c/kWh, US industrial average Oct 2026 (EIA table 5.6.A); acetone US average Q4 2025 to Q3 2026 $987/t (ChemAnalyst); n-heptane US Q3 2026 $2,362/t (IMARC) to $2,600/t (ChemAnalyst), stands in for 3-methylhexane; water $3.86/kgal, large US industrial users 2021 (PNNL)
MW = dict(A=58.08, W=18.015, S=100.2, AIR=28.95, B=58.12, H=86.18)
g4 = lambda v, p=5: None if v is None else float(f'%.{p}g' % v)
cases = json.load(open(os.path.join(AS, 'cases.json')))
def load(n):
    t = rep.clean(os.path.join(RP, n+'.rep')); return rep.streams(t), rep.blocks(t), rep.problems(t)
def lm(a, b): return a if abs(a-b) < 1e-6 else (a-b)/math.log(a/b)
def cool(Ti, To, kw):
    """Cheapest coolant for a stream cooled from Ti to To: name, $/yr, area cost."""
    for n, ci, co, p in COOL:
        if To-ci >= 5 and Ti-co >= 3: break
    d = min(35, max(3, lm(Ti-co if co != ci else Ti-ci, To-ci))); return n, kw*GJ*p, 7296*(kw/.852/d)**.65
def heat(Ti, To, kw):
    for n, Ts, p, _ in STEAM:
        if Ts-To >= 15: break
    d = min(35, lm(Ts-Ti, Ts-To)); return n, kw*GJ*p, 7296*(kw/.568/d)**.65
def fair(V, L, rv, rl, sg):
    """Diameter for vapour V and liquid L in kg/s: Fair chart, 0.61 m spacing, 80 % of flooding, 88 % net area."""
    F = min(1, max(.01, L/V*math.sqrt(rv/rl))); C = .0105+8.127e-4*610**.755*math.exp(-1.463*F**.842)
    return math.sqrt(4*V/rv/(C*(sg/.02)**.2*math.sqrt((rl-rv)/rv))/.8/.88/math.pi)
def shell(D, H, P): pg = P-1.013; return 17640*D**1.066*H**.802*(1+max(0, .0074*(pg-3.48)+.00023*(pg-3.48)**2) if pg > 3.48 else 1)
def tower(N, D, P, eff):
    D = max(D, .3); tr = math.ceil(N/eff); H = tr*.61*1.2; return D, tr, H, shell(D, H, P)+229*D**1.55*tr
def oc_abs(K, M, mu, rho):                 # O'Connell absorber correlation: mu cP, rho kg/m3
    s = math.log10(max(K*M*mu/(rho/16.018), 1e-3)); return min(1, max(.1, 10**(1.597-.199*s-.0896*s*s)/100))
visc = lambda T: 2.414e-2*10**(247.8/(T+273.15-140))   # water, cP

def absorb():
    s, b, pr = load('ABS'); C = [c for c in cases if c['file'] == 'ABS']; comp = {1: (0, 0)}; out = []
    for c in C:
        if c['study'] == 'compressor': k = c['block'][1:]; comp[c['P']] = (b['K'+k]['W'], -b['H'+k]['Q'], s['KO'+k]['TEMP'])
    for c in C:
        if c['block'][0] != 'C': continue
        i = c['block'][1:]; V, L, G, B = s['V'+i], s['L'+i], s['G'+i], b['C'+i]; N, P = c['N'], c['P']
        T, X, Y, F = B['T'], B['X'], B['Y'], B['F']; K = sum(Y[n][0]/X[n][0] for n in X)/N; Tm = sum(T[n][0] for n in T)/N
        D, tr, H, cap = tower(N, fair(G['m'], L['m'], G['rho'], L['rho'], .06), P, oc_abs(K, 18, visc(Tm), 990)); it = []; ex = {}
        if P > 1: w = comp[P]; cn, cc, ca = cool(w[2], 10, w[1]); cap += 9460*w[0]**.82+ca; it += [['Gas compressor', w[0]*GJ*ELEC, 'e'], ['Gas cooler', cc, 'c']]; ex = dict(W=g4(w[0]))
        q = c['water']/3600*75.4*(20-c['Tw'])      # water supply taken at 20 C
        if q > .5: cn, cc, ca = cool(20, c['Tw'], q) if c['Tw'] >= 10 else ('Refrigerant (-20 C)', q*GJ*prices.R20, 7296*(q/.852/25)**.65); cap += ca; it.append(['Water chiller', cc, 'c'])
        elif q < -.5: hn, cc, ca = heat(20, c['Tw'], -q); cap += ca; it.append(['Water heater', cc, 's'])
        it.append(['Process water', c['water']*MW['W']*HRS/1000*WATER, 'm']); it.append(['Acetone lost in the gas', V['x']['A']*MW['A']*HRS*ACET, 'l'])
        out.append(dict(st=c['study'], P=P, N=N, w=c['water'], yi=c['y_in'], Tw=c['Tw'], rec=1-V['x']['A']/G['x']['A'], yo=V['x']['A']/V['n'], xo=L['x']['A']/L['n'], Tg=V['TEMP'], Tl=L['TEMP'], Gn=V['n'], Ln=L['n'],
            wl=V['x']['W'], Af=sum(1/(Y[n][0]/X[n][0])*F[n][0]/F[n][1] for n in X)/N, prof=prof(B, 0), D=D, H=H, tr=tr, eff=N/tr, cap=cap*prices.ESC, it=it, **ex))
    return out, pr
def prof(B, k): n = sorted(B['X']); return dict(T=[g4(B['T'][i][0]) for i in n], x=[g4(B['X'][i][k]) for i in n], y=[g4(B['Y'][i][k]) for i in n], L=[g4(B['F'][i][0]) for i in n], V=[g4(B['F'][i][1]) for i in n])

def strip():
    s, b, pr = load('STR'); C = [c for c in cases if c['file'] == 'STR']; pre = {c['Tf']: b[c['block']]['Q'] for c in C if c['study'] == 'preheater'}; out = []
    for c in C:
        if c['block'][0] != 'C': continue
        i = c['block'][1:]; V, L, B = s['V'+i], s['L'+i], b['C'+i]; N, P = c['N'], c['P']; S = s['S'+i if i != '900' else 'LAB2']; Fd = s['F'+i if i != '900' else 'LABF']
        r = dict(st=c['study'], P=P, N=N, S=c['steam'], Tf=c['Tf'], q=c['q'], Ts=S['TEMP'], vs=S['VFRAC'])
        if c['block'] in pr[0]: r['bad'] = 'completed with errors'
        r.update(rec=1-L['x']['A']/Fd['x']['A'], xo=L['x']['A']/L['n'], yo=V['x']['A']/V['n'], Tg=V['TEMP'], Tl=L['TEMP'], Gn=V['n'], Ln=L['n'], prof=prof(B, 0))
        X, Y, F = B['X'], B['Y'], B['F']; m = max(X, key=lambda n: F[n][1]); K = sum(Y[n][0]/X[n][0] for n in X)/N; Tm = sum(B['T'][n][0] for n in X)/N
        r['Sf'] = sum(Y[n][0]/X[n][0]*F[n][1]/F[n][0] for n in X)/N
        rv = V['rho'] or .6; Vm = max(F[n][1] for n in X)*22/3600
        D, tr, H, cap = tower(N, fair(max(Vm, 1e-3), L['m'], rv, L['rho'], .058), P, oc_abs(K, 18, visc(Tm), 950)); it = []
        hs = (S['H']-(-285830+75.4*(20-25))*c['steam']/3600)      # kW to raise the steam from 20 C water, Aspen steam enthalpy
        st = STEAM[0] if P < 4 else STEAM[0]; it.append(['Stripping steam', hs*GJ*st[2], 's'])
        q = pre[c['Tf']]; hn, cc, ca = heat(14.7, c['Tf'], q); cap += ca; it.append(['Feed heater', cc, 's'])
        qc = -b['K'+i]['Q'] if i != '900' else 0
        if qc > .1: cn, cc, ca = cool(max(V['TEMP'], 45), 40, qc); cap += ca; it.append(['Overhead condenser', cc, 'c'])
        it.append(['Acetone lost in the water', L['x']['A']*MW['A']*HRS*ACET, 'l'])
        r.update(D=D, H=H, tr=tr, eff=N/tr, cap=cap*prices.ESC, it=it, Qf=q, Qs=hs, Qc=qc); out.append(r)
    return out, pr

def drum(r, V, L, P, Q, Ti, To, liq2=None):
    """Vertical drum: Souders-Brown 0.107 m/s, 5 min of liquid, height at least 3 diameters; heater or cooler on the feed."""
    A = V['q']/(.107*math.sqrt(max(L['rho']-V['rho'], 1)/V['rho'])) if V['n'] > 0 else 0; vol = (L['q']+(liq2['q'] if liq2 else 0))*300; D = max(.3, math.sqrt(4*A/math.pi), (4*vol/math.pi/1.5)**(1/3))
    hl = vol/(math.pi/4*D*D); H = max(3*D, hl+1.5*D+.6); it = []; cap = shell(D, H, P)
    if Q > .5: n, c, a = heat(Ti, To, Q); cap += a; it.append(['Heating', c, 's']); r['hu'] = n
    elif Q < -.5: n, c, a = cool(max(Ti, To+1), To, -Q); cap += a; it.append(['Cooling', c, 'c']); r['hu'] = n
    r.update(D=D, H=H, hl=hl, cap=cap*prices.ESC, it=it, Q=Q)
def flash2():
    s, b, pr = load('FL2'); out = []; vle = {}
    for c in [c for c in cases if c['file'] == 'FL2']:
        i = c['block'][1:]; V, L, F = s['V'+i], s['L'+i], s['F'+i]; B = b['C'+i]
        if c['study'] == 'vle':
            y = float(re_vle(B['text'])); vle.setdefault(c['P'], []).append([g4(c['z']), g4(y), g4(L['TEMP'])]); continue
        Pd = c.get('Pd', c['P']); r = dict(st=c['study'], P=c['P'], Pd=Pd, z=c['z'], vf=V['n']/F['n'], T=L['TEMP'], Tf=F['TEMP'], x=L['x']['B']/L['n'] if L['n'] else None, y=V['x']['B']/V['n'] if V['n'] else None, V=V['n'], L=L['n'])
        r['rec'] = V['x']['B']/F['x']['B']; r['recH'] = L['x']['H']/F['x']['H']; drum(r, V, L, Pd*1.01325, B['Q'] or 0, F['TEMP'], L['TEMP']); out.append(r)
    return dict(rows=out, vle=[dict(P=P, pts=p) for P, p in vle.items()]), pr
def re_vle(t):
    import re; p = re.search(r'V-L PHASE EQUILIBRIUM.*?\n +B +(\S+) +(\S+) +(\S+)', t, re.S); return rep.num(p[3])
def flash3():
    s, b, pr = load('FL3'); out = []
    for c in [c for c in cases if c['file'] == 'FL3']:
        i = c['block'][1:]; V, L, M, F = s['V'+i], s['L'+i], s['M'+i], s['F'+i]; B = b['C'+i]; fr = lambda q: q['x']['B']/q['n'] if q['n'] > 1e-6 else None
        o, w = (L, M) if (fr(L) or 0) >= (fr(M) or 0) else (M, L)
        if o['n'] < 1e-6 and w['n'] > 0 and fr(w) > .5: o, w = w, o
        if w['n'] < 1e-6 and o['n'] > 0 and fr(o) < .5: o, w = w, o
        r = dict(st=c['study'], T=c['T'], P=V['PRES'], z=c['z'], vf=V['n']/F['n'], V=V['n'], O=o['n'], W=w['n'], y=fr(V), xo=fr(o), xw=fr(w), Tf=F['TEMP']); r['rec'] = w['x']['W']/F['x']['W'] if w['n'] else 0; r['recB'] = V['x']['B']/F['x']['B']
        l1, l2 = (o, w) if o['n'] > 1e-6 else (w, o); drum(r, V, l1, V['PRES'], B['Q'] or 0, F['TEMP'], c['T'], l2 if l2['n'] > 1e-6 else None); out.append(r)
    return dict(rows=out), pr

def lle():
    s, b, pr = load('LLE'); out = []; tie = {}; done = set()
    for c in [c for c in cases if c['file'] == 'LLE' and 'i' in c]:
        i = c['i']
        if c['study'] == 'tie':
            E, R = s[f'E{i}X0'], s[f'R{i}']
            if E['n'] > 1e-6 and R['n'] > 1e-6: tie.setdefault(c['T'], []).append([[g4(q['x'][k]/q['n']) for k in 'AWS'] for q in (E, R)])
            continue
        if c['study'] in ('recovery', 'solvent cooler') or i in done: continue
        done.add(i); k = max(1, -c['N']); Es = [s[f'E{i}X{j}'] for j in range(k)]; R, F = s[f'R{i}'], s[f'F{i}']; Dd, Bt, K = s[f'D{i}'], s[f'B{i}'], b[f'K{i}']; n = max(1, abs(c['N']))
        En = sum(e['n'] for e in Es); Ea = sum(e['x']['A'] for e in Es)
        r = dict(st=c['study'], N=c['N'], S=c['solvent'], T=c['T'], z=c['z'], rec=Ea/F['x']['A'], xr=R['x']['A']/R['n'], xe=Ea/En, En=En, Rn=R['n'], ws=sum(e['x']['W'] for e in Es), sl=R['x']['S'], Te=Es[0]['TEMP'], Tr=R['TEMP'],
                 ex=[g4(e['x']['A']/e['n']) for e in Es])
        if c['N'] > 1: r['prof'] = ext_prof(b[f'C{i}']['text'], n)
        elif c['N'] < -1: r['xs'] = [g4(s[f'Q{i}X{j}']['x']['A']/s[f'Q{i}X{j}']['n']) for j in range(k-1)]+[g4(r['xr'])]
        bad = [q for q in pr[0] if q in (f'K{i}',) or q == f'C{i}' or q.startswith(f'C{i}X')]
        if f'C{i}' in bad: r['bad'] = 'completed with errors'
        # extractor: stirred stages, 1 m per ideal stage plus 1 m each end, 25 m/h total liquid; decanters: 20 min hold-up
        qt = sum(s[f'S{i}X{j}']['q'] for j in range(k))+F['q']
        if c['N'] > 1: D = max(.3, math.sqrt(4*qt*3600/25/math.pi)); H = n*1.+2; cx = shell(D, H, 1)*1.5
        else:
            vol = (F['q']+s[f'S{i}X0']['q'])*1200/.8; D = max(.3, (4*vol/math.pi/3)**(1/3)); H = 3*D; cx = k*shell(D, H, 1)*1.25
        r.update(D=D, H=H); it = []; cap = cx; ok = f'K{i}' not in pr[0] and K.get('RR') is not None and abs(Bt['x']['A']/Bt['n']-.0002) < 2e-5
        if ok:
            Fl = K['F']; Vm = max(v[1] for v in Fl.values()); Tb = max(K['T']); Mb = 100.; rv = 1.013e5*Mb/1000/8.314/(Bt['TEMP']+273.15)
            Dc, tr, Hc, ct = tower(23, fair(Vm*Mb/3600, Vm*Mb/3600, rv, 620, .0135), 1., .6)
            h1, c1, a1 = heat(Bt['TEMP'], Bt['TEMP'], K['Qr']); h2, c2, a2 = cool(Dd['TEMP'], Dd['TEMP']-.5, K['Qc']); qh = -b[f'H{i}']['Q']; h3, c3, a3 = cool(Bt['TEMP'], max(c['T'], 20), qh)
            cap += ct+a1+a2+a3; it += [['Recovery reboiler', c1, 's'], ['Recovery condenser', c2, 'c'], ['Solvent cooler', c3, 'c']]
            r.update(RR=K['RR'], Qr=K['Qr'], Qc=K['Qc'], Qs=qh, Dc=Dc, Hc=Hc, pa=Dd['x']['A']/Dd['n'], Dn=Dd['n'], Td=Dd['TEMP'], Tb=Bt['TEMP'])
            lost = R['x']['A']
            it += [['Solvent make-up', (R['x']['S']+Dd['x']['S'])*MW['S']*HRS*SOLV, 'm'], ['Acetone lost in the water', lost*MW['A']*HRS*ACET, 'l']]
        else: r['norec'] = 1
        r.update(cap=cap*prices.ESC, it=it, cx=cx*prices.ESC); out.append(r)
    return dict(rows=out, tie=[dict(T=t, l=l) for t, l in tie.items()]), pr
def ext_prof(t, n):
    """Acetone in each liquid by stage. Aspen skips some stages when printing; those are filled in log scale and left out of 'pr'."""
    o = {}
    for k, h in (('x', 'LIQUID1 PROFILE'), ('y', 'LIQUID2 PROFILE')):
        q = rep.table(t, h); js = sorted(q); o['pr'] = js; v = []
        for j in range(1, n+1):
            if j in q: v.append(g4(q[j][0])); continue
            a, c = max(i for i in js if i < j), min(i for i in js if i > j); f = (j-a)/(c-a); v.append(g4(math.exp(math.log(q[a][0])*(1-f)+math.log(q[c][0])*f)))
        o[k] = v
    return o

def rnd(o): return {k: rnd(v) for k, v in o.items()} if isinstance(o, dict) else [rnd(v) for v in o] if isinstance(o, list) else g4(o) if isinstance(o, float) else o
def flat(r): return {k: v for k, v in r.items() if not isinstance(v, (list, dict))} | {('cost_'+a).lower().replace(' ', '_'): round(v) for a, v, _ in r.get('it', [])}
if __name__ == '__main__':
    os.makedirs(CSV, exist_ok=True)
    for k, f in dict(ABS=absorb, STR=strip, LLE=lle, FL2=flash2, FL3=flash3).items():
        if len(sys.argv) > 1 and k not in sys.argv[1:]: continue
        d, pr = f(); d = d if isinstance(d, dict) else dict(rows=d); d = rnd(d); json.dump(d, open(os.path.join(OUT, k+'.json'), 'w'), separators=(',', ':'))
        rows = [flat(r) for r in d['rows']]; h = list(dict.fromkeys(x for r in rows for x in r)); w = csv.DictWriter(open(os.path.join(CSV, k+'.csv'), 'w', newline=''), h); w.writeheader(); w.writerows(rows)
        print(k, len(rows), 'rows', os.path.getsize(os.path.join(OUT, k+'.json'))//1000, 'kB, errors', sorted(pr[0])[:12], len(pr[0]), 'warnings', len(pr[1]))
