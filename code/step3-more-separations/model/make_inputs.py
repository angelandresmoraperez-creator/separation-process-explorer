"""Write the Aspen Plus V15 input files for absorption, stripping, extraction and flash, plus cases.csv (one row per block).
Every technique uses a 100 kmol/h feed like step 1. Each study varies one setting around a reference case."""
import os, sys, json
DST = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'aspen')
ATM = 1.01325; idx = []
UNITS = "IN-UNITS SI MOLE-FLOW='kmol/hr' PRESSURE=bar TEMPERATURE=C ENTHALPY-FLO=kW PDROP=bar POWER=kW"


class File:
    def __init__(s, name, title, banks, comps, method, extra=()):
        s.name, s.head = name, [f"TITLE '{title}'", UNITS, 'DEF-STREAMS CONVEN ALL', 'DATABANKS '+' / '.join(f"'APV150 {b}'" for b in banks), 'COMPONENTS']
        s.head += [f'    {a} {b}'+(' /' if i < len(comps)-1 else '') for i, (a, b) in enumerate(comps)]
        s.method, s.extra, s.fs, s.st, s.bl, s.n = method, list(extra), [], [], [], 0
    def stream(s, n, comp, **k):
        s.st += [f'STREAM {n}', '    SUBSTREAM MIXED '+' '.join(f'{a.replace("_","-")}={v:.7g}' if not isinstance(v, str) else f'{a}={v}' for a, v in k.items()),
                 '    MOLE-FLOW '+' / '.join(f'{c} {v:.8g}' for c, v in comp.items() if v)]
    def block(s, n, model, ins, outs, lines, **case):
        s.fs.append(f"    BLOCK {n} IN={' '.join(ins)} OUT={' '.join(outs)}"); s.bl += [f'BLOCK {n} {model}']+['    '+l for l in lines]
        if case: idx.append(dict(file=s.name, block=n, **case))
    def write(s):
        o = s.head+['FLOWSHEET']+s.fs+[f'PROPERTIES {s.method}']+s.extra+s.st+s.bl
        open(os.path.join(DST, s.name+'.inp'), 'w', newline='\r\n').write('\n'.join(o)+'\n'); print(s.name, len(s.bl), len(s.fs))


AWA = [('A', 'C3H6O-1'), ('W', 'H2O'), ('AIR', 'AIR')]
def rad(n, P, liq, gas): return [f'PARAM NSTAGE={n} ALGORITHM=SUM-RATES MAXOL=75 TOLOL=1E-6', 'COL-CONFIG CONDENSER=NONE REBOILER=NONE', f'FEEDS {liq} 1 / {gas} {n} ON-STAGE',
    f'PRODUCTS {{v}} 1 V / {{l}} {n} L', f'P-SPEC 1 {P:g}', 'COL-SPECS Q1=0 QN=0', 'TRAY-REPORT TRAY-OPTION=ALL-TRAYS']

# ---------- absorber: 100 kmol/h air + acetone at 10 C, washed with water. Reference: 6 stages, 2 bar, 100 kmol/h water, 3.2 % acetone, 10 C
def absorber():
    f = File('ABS', 'Acetone absorber', ['PURE40'], AWA, 'UNIFAC'); PS = [1, 1.5, 2, 3, 5]; i = 0
    rows = [('water', P, 6, w, .032, 10) for P in PS for w in (30, 40, 50, 60, 70, 80, 90, 100, 120, 140, 170, 200, 250, 300)]
    rows += [('stages', P, n, 100, .032, 10) for P in PS for n in (2, 3, 4, 5, 6, 7, 8, 10, 12, 15)]
    rows += [('temp', P, 6, 100, .032, t) for P in PS for t in (5, 10, 15, 20, 25, 30, 35, 40, 50)]
    rows += [('load', P, 6, 100, y, 10) for P in PS for y in (.005, .01, .02, .032, .045, .06, .08)]
    for st, P, n, w, y, t in rows:
        f.stream(f'G{i}', dict(A=100*y, AIR=100*(1-y)), TEMP=10, PRES=P); f.stream(f'W{i}', dict(W=w), TEMP=t, PRES=P)
        f.block(f'C{i}', 'RADFRAC', [f'W{i}', f'G{i}'], [f'V{i}', f'L{i}'], [l.format(v=f'V{i}', l=f'L{i}') for l in rad(n, P, f'W{i}', f'G{i}')], tech='ABS', study=st, P=P, N=n, water=w, y_in=y, Tw=t); i += 1
    for j, P in enumerate(PS[1:]):   # gas compressor from 1 atm, then a cooler back to 10 C
        f.stream(f'KF{j}', dict(A=3.2, AIR=96.8), TEMP=10, PRES=ATM)
        f.block(f'K{j}', 'COMPR', [f'KF{j}'], [f'KO{j}'], [f'PARAM TYPE=ISENTROPIC PRES={P:g} SEFF=0.72 MEFF=0.95'], tech='ABS', study='compressor', P=P)
        f.block(f'H{j}', 'HEATER', [f'KO{j}'], [f'HO{j}'], [f'PARAM TEMP=10 PRES={P:g}'], tech='ABS', study='gas cooler', P=P)
    f.write()

# ---------- steam stripper: the reference absorber's liquid at 85 C. Reference: 6 stages, 1 bar, 20 and 7.8 kmol/h saturated steam, 15 kmol/h at 83 C
FEED = dict(A=2.6927, W=99.154, AIR=.06913)
def stripper():
    f = File('STR', 'Acetone steam stripper', ['PURE40'], AWA, 'UNIFAC'); PS = [1, 1.5, 2, 3, 5]; i = 0
    rows = [('steam', P, 6, s, 85, 'V1') for P in PS for s in (3, 4, 5, 6, 7, 7.4, 7.8, 8, 9, 10, 12, 15, 20, 25, 30, 40)]; SS = [6, 7.8, 10, 15, 20]
    rows += [('stages', 1, n, s, 85, 'V1') for s in SS for n in (2, 3, 4, 5, 6, 7, 8, 10, 12, 15)]
    rows += [('feedT', 1, 6, s, t, 'V1') for s in SS for t in (25, 40, 55, 65, 75, 80, 85, 90, 95)]
    rows += [('quality', 1, 6, 15, 85, q) for q in ('T83', 'V0.25', 'V0.5', 'V0.75', 'V1', 'T101', 'T120', 'T150', 'T200')]
    for st, P, n, s, t, q in rows:
        f.stream(f'F{i}', FEED, TEMP=t, PRES=P); f.stream(f'S{i}', dict(W=s), **{'VFRAC' if q[0] == 'V' else 'TEMP': float(q[1:])}, PRES=P)
        f.block(f'C{i}', 'RADFRAC', [f'F{i}', f'S{i}'], [f'V{i}', f'L{i}'], [l.format(v=f'V{i}', l=f'L{i}') for l in rad(n, P, f'F{i}', f'S{i}')], tech='STR', study=st, P=P, N=n, steam=s, Tf=t, q=q)
        f.block(f'K{i}', 'HEATER', [f'V{i}'], [f'D{i}'], [f'PARAM TEMP=40 PRES={P:g}'], tech='STR', study='overhead condenser', of=i); i += 1
    for j, t in enumerate((25, 40, 55, 65, 75, 80, 85, 90, 95)):   # feed preheater from the absorber's outlet temperature
        f.stream(f'HF{j}', FEED, TEMP=14.7, PRES=5); f.block(f'H{j}', 'HEATER', [f'HF{j}'], [f'HO{j}'], [f'PARAM TEMP={t} PRES=5'], tech='STR', study='preheater', Tf=t)
    f.stream('LAB2', dict(W=20), TEMP=101, PRES=ATM); f.stream('LABF', FEED, TEMP=85, PRES=1)
    f.block('C900', 'RADFRAC', ['LABF', 'LAB2'], ['V900', 'L900'], [l.format(v='V900', l='L900') for l in rad(6, 1, 'LABF', 'LAB2')], tech='STR', study='lab', P=1, N=6, steam=20, Tf=85, q='T101')
    f.write()

# ---------- flash of 45/55 butane / hexane and three-phase flash of 55/45 benzene / water
def flash():
    def two(name, method, banks, full):
        f = File(name, 'Butane hexane flash', ['PURE40']+banks, [('B', 'C4H10-1'), ('H', 'C6H14-1')], method); i = 0
        PS = [.5, .8, 1, 2, 4] if full else [.8]; VF = [.05, .1, .2, .3, .4, .5, .6, .7, .8, .9, .95] if full else [.2, .4, .6, .8]
        rows = [('vf', P, 45, v) for P in PS for v in VF]
        if full: rows += [('comp', P, z, .4) for P in PS for z in (10, 20, 30, 40, 45, 50, 60, 70, 80, 90)]
        for st, P, z, v in rows:   # P in atm; feed is a boiling liquid at 1 atm
            f.stream(f'F{i}', dict(B=z, H=100-z), PRES=ATM, VFRAC=0)
            f.block(f'C{i}', 'FLASH2', [f'F{i}'], [f'V{i}', f'L{i}'], [f'PARAM PRES={P*ATM:.6g} VFRAC={v:g}'], tech='FL2', study=st, P=P, z=z/100, vf=v, method=method); i += 1
        if full:
            for Pf in (5, 10, 15):
                for r in (.9, .75, .6, .45, .3, .2, .1, .06):
                    f.stream(f'F{i}', dict(B=45, H=55), PRES=Pf*ATM, VFRAC=0)
                    f.block(f'C{i}', 'FLASH2', [f'F{i}'], [f'V{i}', f'L{i}'], [f'PARAM PRES={Pf*r*ATM:.6g} DUTY=0'], tech='FL2', study='letdown', P=Pf, Pd=round(Pf*r, 4), z=.45, method=method); i += 1
            for P in PS:
                for x in [.001]+[k/20 for k in range(1, 20)]+[.999]:   # bubble points for the T-xy diagram
                    f.stream(f'F{i}', dict(B=100*x, H=100*(1-x)), PRES=P*ATM, VFRAC=0)
                    f.block(f'C{i}', 'FLASH2', [f'F{i}'], [f'V{i}', f'L{i}'], [f'PARAM PRES={P*ATM:.6g} VFRAC=0'], tech='FL2', study='vle', P=P, z=x, method=method); i += 1
        f.write()
    def three(name, method, banks, full):
        f = File(name, 'Benzene water flash', ['PURE40']+banks, [('B', 'C6H6'), ('W', 'H2O')], method, ['SIM-OPTIONS NPHASE=3'] if False else []); i = 0
        TS = [80, 100, 120, 140] if full else [120]; VF = [.05, .1, .2, .3, .4, .5, .6, .7, .8, .9, .95] if full else [.2, .4, .6, .8]
        rows = [('vf', T, 55, v) for T in TS for v in VF]
        if full: rows += [('comp', T, z, .4) for T in TS for z in (10, 20, 30, 40, 50, 55, 60, 70, 80, 90)]
        for st, T, z, v in rows:   # T in C; feed is a boiling liquid at 5 atm
            f.stream(f'F{i}', dict(B=z, W=100-z), PRES=5*ATM, VFRAC=0, NPHASE='3')
            f.block(f'C{i}', 'FLASH3', [f'F{i}'], [f'V{i}', f'L{i}', f'M{i}'], [f'PARAM TEMP={T:g} VFRAC={v:g}'], tech='FL3', study=st, T=T, z=z/100, vf=v, method=method); i += 1
        f.write()
    # method scan at the reference conditions, to compare property models
    for k, (m, b) in enumerate([('PENG-ROB', ['EOS-LIT']), ('NRTL', ['VLE-IG']), ('UNIFAC', []), ('RK-SOAVE', ['EOS-LIT']), ('WILSON', ['VLE-IG'])]): two(f'F2S{k}', m, b, False)
    for k, (m, b) in enumerate([('NRTL', ['VLE-IG', 'LLE-ASPEN']), ('NRTL', ['LLE-ASPEN']), ('UNIF-LL', []), ('UNIFAC', []), ('PENG-ROB', ['EOS-LIT']), ('RK-SOAVE', ['EOS-LIT'])]): three(f'F3S{k}', m, b, False)
    two('FL2', 'PENG-ROB', ['EOS-LIT'], True); three('FL3', 'NRTL', ['VLE-IG', 'LLE-ASPEN'], True)


if __name__ == '__main__':
    absorber(); stripper(); flash()
    try: from make_lle import extraction; extraction(File)
    except ImportError: pass
    json.dump(idx, open(os.path.join(DST, 'cases.json'), 'w'), indent=0); print(len(idx), 'cases')
