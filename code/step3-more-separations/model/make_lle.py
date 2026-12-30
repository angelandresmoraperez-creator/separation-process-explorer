"""Liquid-liquid extraction of acetone from water with 3-methylhexane: extraction columns, crossflow decanters, tie lines,
and a solvent recovery column on every extract. Feed 100 kmol/h."""
COMPS = [('A', 'C3H6O-1'), ('W', 'H2O'), ('S', 'C7H16-3')]
BANKS = ['PURE40', 'VLE-RK', 'VLE-LIT', 'LLE-LIT', 'LLE-ASPEN']; T0 = 19.85
DEC = lambda T: [f'PARAM TEMP={T:g} PRES=1 L2-COMPS=W']
EXT = lambda n, f, s, e, r: [f'PARAM NSTAGE={n} MAXOL=200 TOLOL=1E-7', f'FEEDS {f} 1 / {s} {n}', f'PRODUCTS {e} 1 L2 / {r} {n} L1', 'P-SPEC 1 1', 'L1-COMPS W', 'L2-COMPS S', 'T-EST 1 20']


def extraction(File, dec=DEC, ext=EXT):
    f = File('LLE', 'Acetone extraction', BANKS, COMPS, 'UNIQ-RK'); i = 0
    SS = [20, 30, 40, 50, 60, 75, 100, 125, 150, 200, 300]
    rows = [('solvent', n, s, T0, 10) for n in (1, 2, 3, 5, 8) for s in SS]
    rows += [('stages', n, s, T0, 10) for s in (30, 50, 75, 100, 200) for n in range(1, 11)]
    rows += [('temp', n, 100, t, 10) for n in (1, 2, 3, 5) for t in (5, 10, 15, T0, 25, 30, 35, 40, 50)]
    rows += [('load', n, 100, T0, z) for n in (1, 2, 3, 5) for z in (1, 2.5, 5, 7.5, 10, 15, 20, 25)]
    rows += [('cross', -k, s, T0, 10) for k in (2, 3, 4) for s in SS]
    for st, n, s, t, z in rows:
        ex = []; k = max(1, -n)
        f.stream(f'F{i}', dict(A=z, W=100-z), TEMP=t, PRES=1); aq = f'F{i}'
        for j in range(k):
            sn, en, rn = f'S{i}X{j}', f'E{i}X{j}', f'R{i}' if j == k-1 else f'Q{i}X{j}'; ex.append(en)
            f.stream(sn, dict(S=s/k), TEMP=t, PRES=1)
            if n > 1: f.block(f'C{i}', 'EXTRACT', [aq, sn], [en, rn], ext(n, aq, sn, en, rn), tech='LLE', study=st, N=n, solvent=s, T=t, z=z/100, i=i)
            else: f.block(f'C{i}X{j}', 'DECANTER', [aq, sn], [en, rn], dec(t), tech='LLE', study=st, N=n, solvent=s, T=t, z=z/100, i=i)
            aq = rn
        # solvent recovery: 25 stages, solvent out the bottom with 0.02 % acetone, acetone overhead
        xa = min(z*.95, s*.35)/(s+z)
        f.block(f'K{i}', 'RADFRAC', ex, [f'D{i}', f'B{i}'], ['PARAM NSTAGE=25 MAXOL=200 TOLOL=1E-6', 'COL-CONFIG CONDENSER=TOTAL', 'FEEDS '+' / '.join(f'{e} 12 ON-STAGE' for e in ex),
            f'PRODUCTS D{i} 1 L / B{i} 25 L', 'P-SPEC 1 1', f'COL-SPECS MOLE-B={s:g} MOLE-RR={max(.5, .55/xa):.4g}', f'SPEC 1 MOLE-FRAC 0.0002 COMPS=A STREAMS=B{i}', 'VARY 1 MOLE-RR 0.05 100'], tech='LLE', study='recovery', i=i)
        f.block(f'H{i}', 'HEATER', [f'B{i}'], [f'G{i}'], [f'PARAM TEMP={max(t, 20):g} PRES=1'], tech='LLE', study='solvent cooler', i=i)
        i += 1
    for t in (5, T0, 35, 50):   # tie lines for the ternary diagram
        for a in (0, 2, 5, 10, 15, 20, 30, 40, 55, 70, 90, 110, 140, 170):
            f.stream(f'F{i}', dict(A=a, W=50, S=50), TEMP=t, PRES=1); f.block(f'C{i}', 'DECANTER', [f'F{i}'], [f'E{i}X0', f'R{i}'], dec(t), tech='LLE', study='tie', T=t, a=a, i=i); i += 1
    f.write()
