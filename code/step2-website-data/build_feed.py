"""Feed-line properties for the 3D view: liquid and vapour density and viscosity of each feed (thermo package, not Aspen).
Temperatures come from Aspen's equilibrium tables and the step 1 case list."""
import os, json, numpy as np, pandas as pd
from thermo import ChemicalConstantsPackage
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, '..', '..', 'data')
M = dict(BT=(['benzene','toluene'],.5), MW=(['methanol','water'],.4), EW=(['ethanol','water'],.1), AC=(['acetone','chloroform'],.6), EBS=(['ethylbenzene','styrene'],.58), PP=(['propylene','propane'],.6))
V = json.load(open(os.path.join(D, 'vle.json'))); out = []
for k, (ids, z) in M.items():
    c, p = ChemicalConstantsPackage.from_IDs(ids); mw = z*c.MWs[0]+(1-z)*c.MWs[1]
    rows = json.load(open(os.path.join(D, k+'.json')))
    for v in [v for v in V if v['k'] == k]:
        tb = float(np.interp(z, v['x'], v['T'])); td = float(np.interp(z, v['y'], v['T'])) if np.all(np.diff(v['y']) > 0) else None
        for f in dict.fromkeys(r['f'] for r in rows):
            ft = next((r['ft'] for r in rows if r['f'] == f and r['P'] == v['P'] and 'ft' in r), None)
            tl = min(ft, tb) if ft is not None else tb                       # liquid ahead of any heater
            T = tl+273.15; vl = [q.T_dependent_property(T) for q in p.VolumeLiquids]; mu = [q.T_dependent_property(T) for q in p.ViscosityLiquids]
            th = ft if ft is not None else tb                                # after the heater
            rv = v['P']*1e5*mw/1000/(8.314*(th+273.15))*(1/.8 if k == 'PP' else 1)   # ideal gas; Z about 0.8 for propylene/propane
            out.append(dict(k=k, P=v['P'], f=f, T=round(tl, 1), mw=round(mw, 2), rl=round(mw/1000/(z*vl[0]+(1-z)*vl[1]), 1), mu=float('%.3g' % np.exp(z*np.log(mu[0])+(1-z)*np.log(mu[1]))), rv=round(rv, 3)))
open(os.path.join(D, 'feed.json'), 'w').write('[\n'+',\n'.join(json.dumps(q, separators=(',', ':')) for q in out)+'\n]\n')
d = pd.DataFrame(out); print(len(d), d.isna().sum().sum()); print(d[d.f.isin(['Tbub-40','q=1.0'])].to_string())
