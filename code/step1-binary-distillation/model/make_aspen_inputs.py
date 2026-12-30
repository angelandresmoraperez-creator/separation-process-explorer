"""Write one Aspen Plus input file per mixture holding every column case, plus a case index CSV."""
import os, sys, pandas as pd
from study import CASES, OUT, F
AL = {'BT':('C6H6','C7H8'),'MW':('CH4O','H2O'),'EW':('C2H6O-2','H2O'),'AC':('C3H6O-1','CHCL3'),'EBS':('C8H10-4','C8H8'),'PP':('C3H6-2','C3H8')}


def main(dst, spec=False):
    os.makedirs(dst, exist_ok=True)
    rd = lambda n: pd.read_csv(os.path.join(OUT, n+'.csv'))
    A, B, C = rd('pressure_feed_fixedR'), rd('reflux_trays_longrun'), rd('reflux_existing_column')
    A['set'], B['set'], C['set'] = 'pressure_feed_fixedR', 'reflux_trays_longrun', 'reflux_existing_column'
    idx = []
    if spec:                                               # Aspen finds the reflux ratio that meets xD
        A = rd('pressure_feed_design'); A = A[A.status == 'ok']; A['set'] = 'pressure_feed_design'; C = C.iloc[:0]
        B['set'] = 'reflux_trays_design'
    for k, c in CASES.items():
        d = pd.concat([x[x.mixture == c['name']] for x in (A, B, C)], ignore_index=True)
        prop = 'NRTL' if c['method'] == 'NRTL' else 'PENG-ROB'
        bank = 'APV150 VLE-IG' if prop == 'NRTL' else 'APV150 EOS-LIT'
        D = F*(c['z']-c['xB'])/(c['xD']-c['xB'])
        o = [f"TITLE '{c['name']}'", "IN-UNITS SI MOLE-FLOW='kmol/hr' PRESSURE=bar TEMPERATURE=C ENTHALPY-FLO=kW PDROP=bar",
             "DEF-STREAMS CONVEN ALL", f"DATABANKS 'APV150 PURE40' / '{bank}'", 'COMPONENTS',
             f'    A {AL[k][0]} /', f'    B {AL[k][1]}', 'FLOWSHEET']
        o += [f'    BLOCK C{i} IN=F{i} OUT=D{i} B{i}' for i in d.index]
        o += [f'PROPERTIES {prop}']
        for i, r in d.iterrows():
            Pf = r.P_top_bar+c['dP']*1e-2*(r.feed_stage-2)
            fs = r.feed_spec if isinstance(r.feed_spec, str) else 'q=1.0'
            cond = f'VFRAC={1-float(fs[2:]):g}' if fs.startswith('q=') else f'TEMP={r.feed_T_C:.5f}'
            o += [f'STREAM F{i}', f'    SUBSTREAM MIXED PRES={Pf:.6f} {cond} MOLE-FLOW={F:g}', f"    MOLE-FRAC A {c['z']:g} / B {1-c['z']:g}"]
        for i, r in d.iterrows():
            n = int(r.N_stages)
            o += [f'BLOCK C{i} RADFRAC', f'    PARAM NSTAGE={n} MAXOL=200 TOLOL=1E-6{" ALGORITHM=NONIDEAL" if k == "EW" else ""}', '    COL-CONFIG CONDENSER=TOTAL', f'    FEEDS F{i} {int(r.feed_stage)} ON-STAGE',
                  f'    PRODUCTS D{i} 1 L / B{i} {n} L', f'    P-SPEC 1 {r.P_top_bar:g}' + (f' / 2 {r.P_top_bar:g}' if c['dP'] else '')]
            if c['dP']: o += [f"    COL-SPECS DP-STAGE={c['dP']*1e-2:g} MOLE-D={D:.8f} MOLE-RR={r.reflux_ratio:.8f}"]
            else: o += [f'    COL-SPECS MOLE-D={D:.8f} MOLE-RR={r.reflux_ratio:.8f}']
            if spec: o += [f"    SPEC 1 MOLE-FRAC {c['xD']:g} COMPS=A STREAMS=D{i}", f'    VARY 1 MOLE-RR {r.reflux_ratio*.5:.5f} {r.reflux_ratio*8:.5f}']
            if r['set'] == 'reflux_trays_longrun' and r.P_top_bar == c['P'][c['base']] and r.R_over_Rmin in (1.05, 1.2, 1.5, 2.0, 3.0):
                o += ['    TRAY-REPORT TRAY-OPTION=ALL-TRAYS']
            idx.append(dict(file=k, case=i, **r[['set','mixture','P_top_bar','feed_spec','R_over_Rmin','N_stages','feed_stage','reflux_ratio']]))
        open(os.path.join(dst, k+('_spec' if spec else '')+'.inp'), 'w', newline='\r\n').write('\n'.join(o)+'\n')
    pd.DataFrame(idx).to_csv(os.path.join(dst, 'cases_spec.csv' if spec else 'cases.csv'), index=False)
    print(len(idx))


if __name__ == '__main__':
    main(sys.argv[1]); main(sys.argv[1], True)
