"""Aspen-only design study. Step 'grid': stages x feed position x pressure, Aspen solves the reflux that meets the spec.
Step 'final' (after the grid reports are back): long-run designs, the 1.2 Rmin base column, its pressure/feed sweep and
its short-run reflux sweep, all sized from Aspen's own results."""
import os, sys, numpy as np, pandas as pd
from study import CASES, OUT, F, FEEDS, RMULT
from make_aspen_inputs import AL
from parse_aspen import parse
A = os.path.join(OUT, '..', 'aspen'); REP = os.path.join(A, 'reports')
GRID = {'BT': ([12,14,16,18,20,23,26,30,35,45], [.44,.52,.6]), 'MW': ([9,11,13,15,17,20,24,28,34,45], [.7,.78,.86]),
        'EW': ([14,17,20,24,28,34,40,48,60,80], [.82,.88,.94]), 'AC': ([14,17,20,23,26,30,35,42,55,75], [.42,.5,.58]),
        'EBS': ([34,40,46,52,58,65,73,82,95,110], [.45,.52,.6]), 'PP': ([100,115,130,145,160,175,190,210,230,250], [.7,.76,.82])}


def emit(k, rows, tag, dst):
    c = CASES[k]; nr = c['method'] == 'NRTL'; D = F*(c['z']-c['xB'])/(c['xD']-c['xB'])
    o = [f"TITLE '{c['name']} {tag}'", "IN-UNITS SI MOLE-FLOW='kmol/hr' PRESSURE=bar TEMPERATURE=C ENTHALPY-FLO=kW PDROP=bar",
         'DEF-STREAMS CONVEN ALL', f"DATABANKS 'APV150 PURE40' / '{'APV150 VLE-IG' if nr else 'APV150 EOS-LIT'}'", 'COMPONENTS',
         f'    A {AL[k][0]} /', f'    B {AL[k][1]}', 'FLOWSHEET'] + [f'    BLOCK C{i} IN=F{i} OUT=D{i} B{i}' for i in range(len(rows))]
    o += [f"PROPERTIES {'NRTL' if nr else 'PENG-ROB'}"]
    for i, r in enumerate(rows):
        fs = r.get('feed_spec', 'q=1.0'); cond = f'VFRAC={1-float(fs[2:]):g}' if fs.startswith('q=') else f"TEMP={r['feed_T']:.5f}"
        o += [f'STREAM F{i}', f"    SUBSTREAM MIXED PRES={r['P']+c['dP']*1e-2*(r['NF']-2):.6f} {cond} MOLE-FLOW={F:g}", f"    MOLE-FRAC A {c['z']:g} / B {1-c['z']:g}"]
    for i, r in enumerate(rows):
        dp = f"DP-STAGE={c['dP']*1e-2:g} " if c['dP'] else ''; P = r['P']
        o += [f'BLOCK C{i} RADFRAC', f"    PARAM NSTAGE={r['N']} MAXOL=200 TOLOL=1E-6{' ALGORITHM=NONIDEAL' if k == 'EW' else ''}", '    COL-CONFIG CONDENSER=TOTAL',
              f"    FEEDS F{i} {r['NF']} ON-STAGE", f"    PRODUCTS D{i} 1 L / B{i} {r['N']} L", f'    P-SPEC 1 {P:g}' + (f' / 2 {P:g}' if c['dP'] else ''),
              f"    COL-SPECS {dp}MOLE-D={D:.8f} " + (f"MOLE-BR={r['BR']:g}" if r.get('BR') else f"MOLE-RR={r['R']:.8f}")]
        if r.get('lim'): o += [f"    SPEC 1 MOLE-FRAC {c['xD']:g} COMPS=A STREAMS=D{i}", f"    VARY 1 MOLE-RR {r['lim'][0]:.5f} {r['lim'][1]:.5f}"]
        if r.get('full'): o += ['    TRAY-REPORT TRAY-OPTION=ALL-TRAYS']
    open(os.path.join(dst, f'{k}_{tag}.inp'), 'w', newline='\r\n').write('\n'.join(o)+'\n')


def table(tag, cases):
    """Join a case index with its Aspen reports."""
    out = []
    for k, g in cases.groupby('file', sort=False):
        o, _ = parse(os.path.join(REP, f'{k}_{tag}.rep'))
        out.append(pd.concat([g.reset_index(drop=True), pd.DataFrame([o.get(i, dict(aspen_status='missing')) for i in g.case]).rename(columns={'reflux_ratio': 'R_aspen'})], axis=1))
    return pd.concat(out, ignore_index=True)


def final_table():
    """The final runs, with points Aspen could not solve at first replaced by their reruns (cases_replaced.csv)."""
    t = table('final', pd.read_csv(os.path.join(A, 'cases_final.csv'))); t['reflux_basis'] = np.where(t.set == 'pressure_feed_fixedR', 'held', '')
    p = os.path.join(A, 'cases_replaced.csv')
    if not os.path.exists(p): return t
    c = pd.read_csv(p)
    for (k, tag), g in c.groupby(['file', 'report']):
        o, _ = parse(os.path.join(REP, f'{k}_{tag}.rep'))
        for r in g.itertuples():
            i = t.index[(t.file == k) & (t.case == r.case)][0]; q = dict(o[r.report_case]); q['R_aspen'] = q.pop('reflux_ratio')
            for a, b in q.items(): t.loc[i, a] = b
            if t.set[i] == 'pressure_feed_fixedR': t.loc[i, 'reflux_basis'] = 'raised to near the lowest that runs'
    return t


def solved():
    """Every converged, on-spec Aspen design with a saturated-liquid feed: (file, P, N, NF, R)."""
    cr = pd.read_csv(os.path.join(A, 'cases_rmin.csv')); cs = pd.read_csv(os.path.join(A, 'cases_spec.csv'))
    t = [table('rmin', cr), table('spec', cs[(cs.set == 'reflux_trays_design')].copy())]
    if os.path.exists(os.path.join(A, 'cases_grid.csv')) and os.path.exists(os.path.join(REP, 'BT_grid.rep')): t.append(table('grid', pd.read_csv(os.path.join(A, 'cases_grid.csv'))))
    t = pd.concat(t, ignore_index=True)[['file','P_top_bar','N_stages','feed_stage','R_aspen','xD','aspen_status']]
    xs = t.file.map(lambda k: CASES[k]['xD'])
    return t[(t.aspen_status == 'converged') & ((t.xD-xs).abs() < 2e-4)]


def rmin(t): return t.groupby(['file','P_top_bar']).R_aspen.min()


def grid(dst):
    rm = rmin(solved()); print(rm.unstack().round(3).to_string()); idx = []
    for k, c in CASES.items():
        rows = []
        for P in c['P']:
            R0 = rm[k, P]
            for N in GRID[k][0]:
                for nf in sorted({min(N-1, max(2, round(N*f))) for f in GRID[k][1]}):
                    rows.append(dict(P=P, N=N, NF=nf, R=1.4*R0, lim=(.75*R0, 12*R0)))
                    idx.append(dict(file=k, case=len(rows)-1, mixture=c['name'], P_top_bar=P, N_stages=N, feed_stage=nf))
        emit(k, rows, 'grid', dst)
    pd.DataFrame(idx).to_csv(os.path.join(A, 'cases_grid.csv'), index=False); print(len(idx))


def pick(t, mult, R0):
    """Fewest stages (and best feed position) whose Aspen reflux is at most mult*R0, interpolated between solved columns."""
    b = t.loc[t.groupby('N_stages').R_aspen.idxmin()].sort_values('N_stages')
    n, r, f = b.N_stages.values.astype(float), np.minimum.accumulate(b.R_aspen.values)/R0, (b.feed_stage/b.N_stages).values
    if r.min() > mult or r.max() < mult: return None
    j = int(np.argmax(r <= mult))
    if j == 0: N = n[0]
    else: N = n[j-1]+(n[j]-n[j-1])*np.log(r[j-1]/mult)/np.log(r[j-1]/r[j])
    N = int(np.ceil(N-1e-9)); nf = int(round(np.interp(N, n, f)*N))
    return N, min(max(nf, 2), N-1)


def final(dst):
    t = solved(); rm = rmin(t); idx = []; rows = {}
    ft = pd.read_csv(os.path.join(OUT, 'pressure_feed_fixedR.csv')); fd = pd.read_csv(os.path.join(OUT, 'pressure_feed_design.csv'))
    for k, c in CASES.items():
        rows = []; Pb = c['P'][c['base']]
        def add(set_, P, N, NF, R, lim=None, full=False, fs='q=1.0', m=None, T=None):
            rows.append(dict(P=P, N=N, NF=NF, R=R, lim=lim, full=full, feed_spec=fs, feed_T=T))
            idx.append(dict(file=k, case=len(rows)-1, set=set_, mixture=c['name'], P_top_bar=P, feed_spec=fs, feed_T_C=T, Rmin=rm[k, P], R_over_Rmin_target=m, N_stages=N, feed_stage=NF))
        for P in c['P']:
            for m in RMULT:
                p = pick(t[(t.file == k) & (t.P_top_bar == P)], m, rm[k, P])
                if p: add('long_run', P, *p, m*rm[k, P], (.75*rm[k, P], 12*rm[k, P]), P == Pb and m in (1.05,1.2,1.5,2.,3.), m=m)
        N, NF = pick(t[(t.file == k) & (t.P_top_bar == Pb)], 1.2, rm[k, Pb]); print(k, N, NF, round(rm[k, Pb], 4))
        for P in c['P']:
            for sp in FEEDS:
                fs = f'q={sp}' if not isinstance(sp, str) else sp
                q = fd[(fd.mixture == c['name']) & (fd.P_top_bar == P) & (fd.feed_spec == fs)]; T = float(q.feed_T_C.iloc[0]) if len(q) else None
                add('pressure_feed_fixedR', P, N, NF, 1.2*rm[k, Pb], None, False, fs, T=T)
                add('pressure_feed_design', P, N, NF, 1.2*rm[k, P], (.02, 15*rm[k, P]), False, fs, T=T)
        for m in [.8,.9,1.,1.05,1.1,1.15,1.2,1.25,1.3,1.4,1.5,1.75,2.,2.5,3.]: add('short_run', Pb, N, NF, m*rm[k, Pb], m=m)
        emit(k, rows, 'final', dst)
    pd.DataFrame(idx).to_csv(os.path.join(A, 'cases_final.csv'), index=False); print(len(idx))


def fix(dst):
    """Vapour-rich feeds whose reflux search started below the reflux that needs any reboiler duty: restart higher."""
    c = pd.read_csv(os.path.join(A, 'cases_final.csv')); t = table('final', c)
    t = t[(t.set == 'pressure_feed_design') & (t.aspen_status != 'converged')].copy(); py = pd.read_csv(os.path.join(OUT, 'pressure_feed_design.csv'))
    idx = []
    for k, g in t.groupby('file'):
        rows = []
        for _, r in g.iterrows():
            R = float(py[(py.mixture == r.mixture) & (py.P_top_bar == r.P_top_bar) & (py.feed_spec == r.feed_spec)].reflux_ratio.iloc[0])
            for m in (1.15, 1.6, 2.4):
                rows.append(dict(P=r.P_top_bar, N=int(r.N_stages), NF=int(r.feed_stage), R=m*R, lim=(.8*R, 12*R), feed_spec=r.feed_spec, feed_T=r.feed_T_C))
                idx.append(dict(file=k, case=len(rows)-1, orig=r.case))
        emit(k, rows, 'fix', dst); print(k, len(rows))
    pd.DataFrame(idx).to_csv(os.path.join(A, 'cases_fix.csv'), index=False)


def low(dst):
    """Fixed-reflux points where the feed vapour alone exceeds (R+1)D, so no column can run: find the lowest reflux that does,
    by fixing a small boilup (0.05, with 0.1 as a fallback) in place of the reflux ratio."""
    t = table('final', pd.read_csv(os.path.join(A, 'cases_final.csv'))); t = t[(t.set == 'pressure_feed_fixedR') & (t.aspen_status != 'converged')]; idx = []
    for k, g in t.groupby('file'):
        rows = []
        for _, r in g.iterrows():
            for b in (.05, .1):
                rows.append(dict(P=r.P_top_bar, N=int(r.N_stages), NF=int(r.feed_stage), BR=b, feed_spec=r.feed_spec, feed_T=r.feed_T_C)); idx.append(dict(file=k, case=len(rows)-1, orig=r.case, boilup=b))
        emit(k, rows, 'low', dst); print(k, len(rows))
    pd.DataFrame(idx).to_csv(os.path.join(A, 'cases_low.csv'), index=False)


def replaced():
    """Index of which rerun stands in for which final case. Reruns must converge, close the component balance and meet their target."""
    f = pd.read_csv(os.path.join(A, 'cases_final.csv')); out = []
    for tag in ('fix', 'low', 'low2'):
        c = pd.read_csv(os.path.join(A, f'cases_{tag}.csv'))
        for k, g in c.groupby('file'):
            o, _ = parse(os.path.join(REP, f'{k}_{tag}.rep')); z, xD, xB = (CASES[k][q] for q in ('z', 'xD', 'xB')); D = (z-xB)/(xD-xB)
            for r in g.itertuples():
                q = o[r.case]; ok = q['aspen_status'] == 'converged' and q['xD'] > z and abs(D*q['xD']+(1-D)*q['xB']-z) < 1e-4
                ok &= abs(q['xD']-xD) < 2e-4 if tag == 'fix' else abs(q['boilup_ratio']-.05) < 1e-4
                if ok: out.append(dict(file=k, case=r.orig, report=tag, report_case=r.case))
    d = pd.DataFrame(out).drop_duplicates(['file', 'case']); d.to_csv(os.path.join(A, 'cases_replaced.csv'), index=False); print(len(d), d.report.value_counts().to_dict())


if __name__ == '__main__' and sys.argv[1] == 'replaced': replaced()
elif __name__ == '__main__': dict(low=low, grid=grid, final=final, fix=fix)[sys.argv[1]](sys.argv[2])
