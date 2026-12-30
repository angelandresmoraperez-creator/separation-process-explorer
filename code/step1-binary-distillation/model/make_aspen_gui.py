"""One single-column Aspen input file per mixture (base case, R = 1.2 Rmin) for viewing in the Aspen Plus window."""
import os, sys, pandas as pd
from study import CASES, OUT, F
from make_aspen_inputs import AL
from aspen_params import read
NAME = {'BT':('BENZENE','TOLUENE'),'MW':('METHANOL','WATER'),'EW':('ETHANOL','WATER'),'AC':('ACETONE','CHLOROFO'),'EBS':('EBENZENE','STYRENE'),'PP':('PROPENE','PROPANE')}
dst = sys.argv[1]; os.makedirs(dst, exist_ok=True)
t = pd.read_csv(os.path.join(OUT, 'reflux_trays_longrun.csv'))
for k, c in CASES.items():
    P = c['P'][c['base']]; r = t[(t.mixture == c['name']) & (t.P_top_bar == P) & (t.R_over_Rmin == 1.2)].iloc[0]
    a, b = NAME[k]; n, nf = int(r.N_stages), int(r.feed_stage); D = F*(c['z']-c['xB'])/(c['xD']-c['xB'])
    nr = c['method'] == 'NRTL'
    dp = f"DP-STAGE={c['dP']*1e-2:g} " if c['dP'] else ''
    # the Aspen window does not fetch databank pairs for an opened .inp, so write Aspen's own values into the file
    v = read(os.path.join(dst, '..', 'par_reports', f'{k}_par.rep'), 'NRTL' if nr else 'PRKBV')
    q = lambda j: ' '.join(f'{v[e][j]:.9g}' for e in sorted(v))
    pname, pset = ('NRTL', 'NRTL-1') if nr else ('PRKBV', 'PRKBV-1')
    o = f"""TITLE '{c['name']} base case'
IN-UNITS MET MOLE-FLOW='kmol/hr' PRESSURE=bar TEMPERATURE=C ENTHALPY-FLO=kW PDROP=bar
DEF-STREAMS CONVEN ALL
DATABANKS 'APV150 PURE40' / '{'APV150 VLE-IG' if nr else 'APV150 EOS-LIT'}'
COMPONENTS
    {a} {AL[k][0]} /
    {b} {AL[k][1]}
FLOWSHEET
    BLOCK COLUMN IN=FEED OUT=DIST BOTTOMS
PROPERTIES {'NRTL' if nr else 'PENG-ROB'}
PROP-DATA {pset}
    IN-UNITS SI
    PROP-LIST {pname}
    BPVAL {a} {b} {q(0)}
    BPVAL {b} {a} {q(1)}
STREAM FEED
    SUBSTREAM MIXED PRES={P+c['dP']*1e-2*(nf-2):.6g} VFRAC=0 MOLE-FLOW={F:g}
    MOLE-FRAC {a} {c['z']:g} / {b} {1-c['z']:g}
BLOCK COLUMN RADFRAC
    PARAM NSTAGE={n} MAXOL=200 TOLOL=1E-6
    COL-CONFIG CONDENSER=TOTAL
    FEEDS FEED {nf} ON-STAGE
    PRODUCTS DIST 1 L / BOTTOMS {n} L
    P-SPEC 1 {P:g}{f' / 2 {P:g}' if c['dP'] else ''}
    COL-SPECS {dp}MOLE-D={D:.6f} MOLE-RR={r.reflux_ratio:.6f}
"""
    open(os.path.join(dst, f'{k}_base.inp'), 'w', newline='\r\n').write(o)
