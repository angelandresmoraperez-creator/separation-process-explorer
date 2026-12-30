"""Bubble-point flashes in Aspen across composition and pressure: the T-xy and y-x data behind the equilibrium graphs."""
import os, sys, numpy as np, pandas as pd
from study import CASES, OUT
from make_aspen_inputs import AL
dst = sys.argv[1]; X = np.r_[.0001, np.arange(.025, .99, .025), .9999]; idx = []
for k, c in CASES.items():
    nr = c['method'] == 'NRTL'; rows = [(P, x) for P in c['P'] for x in X]
    o = [f"TITLE '{c['name']} VLE'", "IN-UNITS SI MOLE-FLOW='kmol/hr' PRESSURE=bar TEMPERATURE=C ENTHALPY-FLO=kW PDROP=bar",
         'DEF-STREAMS CONVEN ALL', f"DATABANKS 'APV150 PURE40' / '{'APV150 VLE-IG' if nr else 'APV150 EOS-LIT'}'", 'COMPONENTS',
         f'    A {AL[k][0]} /', f'    B {AL[k][1]}', 'FLOWSHEET'] + [f'    BLOCK E{i} IN=F{i} OUT=V{i} L{i}' for i in range(len(rows))]
    o += [f"PROPERTIES {'NRTL' if nr else 'PENG-ROB'}"]
    for i, (P, x) in enumerate(rows): o += [f'STREAM F{i}', f'    SUBSTREAM MIXED PRES={P:g} VFRAC=0 MOLE-FLOW=100', f'    MOLE-FRAC A {x:.5g} / B {1-x:.5g}']
    for i, (P, x) in enumerate(rows):
        o += [f'BLOCK E{i} FLASH2', f'    PARAM PRES={P:g} VFRAC=0']; idx.append(dict(file=k, case=i, mixture=c['name'], P_bar=P, x=round(float(x), 5)))
    open(os.path.join(dst, k+'_vle.inp'), 'w', newline='\r\n').write('\n'.join(o)+'\n')
pd.DataFrame(idx).to_csv(os.path.join(OUT, '..', 'aspen', 'cases_vle.csv'), index=False); print(len(idx))
