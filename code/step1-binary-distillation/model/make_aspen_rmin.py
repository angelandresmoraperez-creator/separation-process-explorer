"""Very tall columns in Aspen, one per pressure and feed position, to find Aspen's own minimum reflux."""
import os, sys, pandas as pd
from study import CASES, OUT, F
from make_aspen_inputs import AL
dst = sys.argv[1]; rm = pd.read_csv(os.path.join(OUT, 'rmin.csv')); idx = []
for k, c in CASES.items():
    D = F*(c['z']-c['xB'])/(c['xD']-c['xB']); nr = c['method'] == 'NRTL'; rows = []
    Ns = [60, 80, 110] if c['dP'] else [240] if k == 'PP' else [100]
    for P in c['P']:
        R0 = float(rm[(rm.mixture == c['name']) & (rm.P_top_bar == P)].Rmin.iloc[0])
        for N in Ns:
            for fr in ([.4, .5, .6] if c['dP'] else [.35, .5, .65, .75, .9]): rows.append((P, N, max(2, round(N*fr)), R0))
    o = [f"TITLE '{c['name']} minimum reflux'", "IN-UNITS SI MOLE-FLOW='kmol/hr' PRESSURE=bar TEMPERATURE=C ENTHALPY-FLO=kW PDROP=bar",
         'DEF-STREAMS CONVEN ALL', f"DATABANKS 'APV150 PURE40' / '{'APV150 VLE-IG' if nr else 'APV150 EOS-LIT'}'", 'COMPONENTS',
         f'    A {AL[k][0]} /', f'    B {AL[k][1]}', 'FLOWSHEET'] + [f'    BLOCK C{i} IN=F{i} OUT=D{i} B{i}' for i in range(len(rows))]
    o += [f"PROPERTIES {'NRTL' if nr else 'PENG-ROB'}"]
    for i, (P, N, NF, R0) in enumerate(rows):
        o += [f'STREAM F{i}', f"    SUBSTREAM MIXED PRES={P+c['dP']*1e-2*(NF-2):.6f} VFRAC=0 MOLE-FLOW={F:g}", f"    MOLE-FRAC A {c['z']:g} / B {1-c['z']:g}"]
    for i, (P, N, NF, R0) in enumerate(rows):
        dp = f"DP-STAGE={c['dP']*1e-2:g} " if c['dP'] else ''
        o += [f'BLOCK C{i} RADFRAC', f"    PARAM NSTAGE={N} MAXOL=200 TOLOL=1E-6{' ALGORITHM=NONIDEAL' if k == 'EW' else ''}", '    COL-CONFIG CONDENSER=TOTAL',
              f'    FEEDS F{i} {NF} ON-STAGE', f'    PRODUCTS D{i} 1 L / B{i} {N} L', f'    P-SPEC 1 {P:g}' + (f' / 2 {P:g}' if c['dP'] else ''),
              f'    COL-SPECS {dp}MOLE-D={D:.8f} MOLE-RR={R0*1.1:.6f}', f"    SPEC 1 MOLE-FRAC {c['xD']:g} COMPS=A STREAMS=D{i}", f'    VARY 1 MOLE-RR {R0*.5:.5f} {R0*8:.5f}']
        idx.append(dict(file=k, case=i, mixture=c['name'], P_top_bar=P, N_stages=N, feed_stage=NF))
    open(os.path.join(dst, k+'_rmin.inp'), 'w', newline='\r\n').write('\n'.join(o)+'\n')
pd.DataFrame(idx).to_csv(os.path.join(dst, 'cases_rmin.csv'), index=False); print(len(idx))
