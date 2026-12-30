"""Read an Aspen Plus report: streams, RadFrac results and profiles, Extract profiles, duties, and blocks with errors."""
import re
def num(v):
    m = re.fullmatch(r'(-?[\d.,]+)([+-]\d+)', v)
    return float(m[1].replace(',', '')+'e'+m[2]) if m else float(v.replace(',', ''))
def clean(p):
    t = open(p, errors='replace').read().replace('\r', '').replace('\f', '\n')
    return re.sub(r'\n ASPEN PLUS +PLAT:[^\n]*\n[^\n]*\n[^\n]*\n', '\n', t)
def streams(t):
    out = {}
    for sec in re.split(r'\n (?=STREAM ID )', t)[1:]:
        L = sec.split('\n'); ids = L[0].split()[2:]; S = [out.setdefault(i, {'x': {}}) for i in ids]; mode = ''
        for l in L[1:]:
            if re.match(r' BLOCK:', l): break
            p = l.split(); h = l.strip()
            if h.endswith(':') or h.startswith('COMPONENTS'): mode = h; continue
            if h.startswith('PHASE:'): 
                for s, v in zip(S, p[1:]): s['phase'] = v
                continue
            if len(p) < len(ids)+1: continue
            v = p[-len(ids):]; k = ' '.join(p[:-len(ids)])
            try: v = [None if q in ('MISSING', '----') else num(q) for q in v]
            except ValueError: continue
            for s, q in zip(S, v):
                if mode.startswith('COMPONENTS'): s['x'][k] = q
                elif mode.startswith('TOTAL FLOW'): s[{'KMOL/HR': 'n', 'KG/SEC': 'm', 'CUM/SEC': 'q'}.get(k, k)] = q
                elif mode.startswith('STATE'): s[k.split()[0]] = q
                elif mode.startswith('ENTHALPY') and k == 'KW': s['H'] = q
                elif mode.startswith('DENSITY') and k == 'KG/CUM': s['rho'] = q
    return out
def table(t, h, n=None):
    if h not in t: return {}
    s = t[t.index(h):].split('\n')[1:]; r = {}
    for l in s:
        p = l.split()
        if p and p[0].isdigit() and len(p) >= 3:
            try: r[int(p[0])] = [num(q) for q in p[1:]]
            except ValueError: pass
        elif r and (('****' in l and h.strip() not in l) or ('FLOW RATE' in l and 'TEMPERATURE' in h)): break
    return r
def blocks(t):
    out = {}
    parts = re.split(r'\n BLOCK: +(\S+) +MODEL: (\w+) *(?=\n)', t)
    for b, m, s in zip(parts[1::3], parts[2::3], parts[3::3]):
        s = re.split(r'\n STREAM ID ', re.sub(r'\n BLOCK: +\S+ +MODEL: \w+ \(CONTINUED\) *', '\n', s))[0]
        d = dict(model=m, text=s)
        g = lambda k: (lambda q: num(q[1]) if q else None)(re.search(k+r'[^\n]*?(-?[\d.,]+(?:E[-+]\d+)?) *\n', s))
        if m == 'RADFRAC' and 'SUMMARY OF KEY' in s:
            r = s[s.index('SUMMARY OF KEY'):]; T = table(r, ' STAGE TEMPERATURE'); F = table(r, ' STAGE     FLOW RATE'); X = table(r, 'MOLE-X-PROFILE'); Y = table(r, 'MOLE-Y-PROFILE')
            d.update(T=T, F=F, X=X, Y=Y); g2 = lambda k: num(re.search(k+r'[^\n]*?(-?[\d.,]+(?:E[-+]\d+)?) *\n', r)[1])
            d['Qc'], d['Qr'] = -g2('CONDENSER DUTY'), g2('REBOILER DUTY')
            try: d['RR'] = g2('MOLAR REFLUX RATIO')
            except TypeError: pass
        elif m in ('HEATER', 'FLASH2', 'FLASH3', 'DECANTER'): d['Q'] = g('HEAT DUTY +KW'); d['T'] = g('OUTLET TEMPERATURE +C'); d['P'] = g('OUTLET PRESSURE +BAR')
        elif m == 'COMPR': d['W'] = g('BRAKE +HORSEPOWER REQUIREMENT')
        out[b] = d
    return out
def problems(t):
    """Names of the blocks that Aspen lists as completed with errors, and with warnings."""
    e, w = set(), set(); cur = None
    if '\n BLOCK STATUS ' not in t: return e, w
    for l in t[t.rindex('\n BLOCK STATUS '):].split('\n')[1:]:
        if 'errors:' in l: cur = e
        elif 'warnings:' in l: cur = w
        elif 'normally' in l: cur = None
        elif cur is not None: cur.update(re.findall(r'\b[A-Z]+\d+(?:X\d+)?\b', l))
    return e, w
