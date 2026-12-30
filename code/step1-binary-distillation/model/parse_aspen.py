"""Read Aspen Plus report files into tables: one row per column, plus stage profiles where all trays were printed."""
import re, sys, os, pandas as pd
def f(v): return float(re.sub(r'(?<=\d)([-+]\d{3})$', r'E\1', v.replace(',', '')))      # Aspen drops the E in 0.1-137
def parse(path):
    txt = re.sub(r'\n ASPEN PLUS +PLAT:[^\n]*\n[^\n]*\n[^\n]*\n', '\n', open(path, errors='replace').read().replace('\r', '').replace('\f', '\n'))
    m = re.search(r'BLOCKS? WERE +\*(.*?)All streams', txt.replace('Unit Operation blocks were', 'BLOCKS WERE'), re.S)
    bad = set(re.findall(r'\bC\d+\b', m.group(1))) if m else set()
    parts = re.split(r'\n BLOCK: +(C\d+) +MODEL: RADFRAC *\n', txt)
    out, prof = {}, {}
    for b, t in zip(parts[1::2], parts[2::2]):
        t = re.sub(r'\n BLOCK: +C\d+ +MODEL: RADFRAC \(CONTINUED\) *', '\n', t)
        g = lambda k: f(re.search(k+r'[^\n]*?(-?[\d.,]+(?:E[-+]\d+)?) *\n', t).group(1))
        res = t[t.index('SUMMARY OF KEY RESULTS'):]
        g2 = lambda k: f(re.search(k+r'[^\n]*?(-?[\d.,]+(?:E[-+]\d+)?) *\n', res).group(1))
        def table(h, stop=None):
            s = res[res.index(h)+1:]; s = s[s.index('\n')+1:]
            if stop: s = s[:s.index(stop)]
            rows = {}
            for l in s.split('\n'):
                p = l.split()
                if p and p[0].isdigit() and len(p) >= 3: rows[int(p[0])] = p
                elif rows and '****' in l and h not in l: break
            return rows
        X, Y = table('MOLE-X-PROFILE'), table('MOLE-Y-PROFILE')
        n = max(X)
        out[int(b[1:])] = dict(xD=f(X[1][1]), xB=f(X[n][1]), T_top_C=g2('TOP STAGE TEMPERATURE'), T_bottom_C=g2('BOTTOM STAGE TEMPERATURE'),
            reflux_ratio=g2('MOLAR REFLUX RATIO'), boilup_ratio=g2('MOLAR BOILUP RATIO'), Q_cond_kW=-g2('CONDENSER DUTY'), Q_reb_kW=g2('REBOILER DUTY'),
            aspen_status='completed with errors' if b in bad else 'converged')
        if len(X) == n:
            T = table('\n STAGE TEMPERATURE', 'STAGE     FLOW RATE'); s = res[res.index('STAGE     FLOW RATE'):]; s = s[:s.index('MASS FLOW')]
            fl = {int(p[0]): p for p in (l.split() for l in s.split('\n')) if p and p[0].isdigit()}
            prof[int(b[1:])] = [dict(stage=i, T_C=f(T[i][1]), P_bar=f(T[i][2]), x_light=f(X[i][1]), y_light=f(Y[i][1]), L_kmol_h=f(fl[i][1]), V_kmol_h=f(fl[i][2])) for i in range(1, n+1)]
    return out, prof
if __name__ == '__main__':
    for p in sys.argv[1:]:
        o, pr = parse(p); d = pd.DataFrame(o).T; print(os.path.basename(p), len(o), d.aspen_status.value_counts().to_dict(), sorted(pr)); print(d.iloc[[0, len(d)//2, -1]].to_string())
