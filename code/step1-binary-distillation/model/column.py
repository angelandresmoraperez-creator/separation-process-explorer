"""Rigorous equilibrium-stage model for binary distillation (MESH equations).

Stage convention follows Aspen RadFrac: stage 1 = total condenser, stage N = kettle reboiler.
Fixed N, feed stage, distillate rate and reflux ratio give the product compositions.
"""
import numpy as np
from scipy.interpolate import RectBivariateSpline
from scipy.linalg import solve_banded
from scipy.optimize import brentq
from thermo import (ChemicalConstantsPackage, CEOSGas, CEOSLiquid, FlashVL, PRMIX)
from thermo.nrtl import NRTL
from thermo.interaction_parameters import IPDB

R = 8.314462618


class Mixture:
    """Tie-line properties tabulated on (liquid mole fraction, ln P) and splined."""

    def __init__(self, ids, method, Pmin, Pmax, nP=9, nx=61):
        self.ids, self.method = ids, method
        self.c, self.p = ChemicalConstantsPackage.from_IDs(ids)
        self.MW = np.array(self.c.MWs)
        if method == 'NRTL':
            self.b = IPDB.get_ip_asymmetric_matrix('ChemSep NRTL', self.c.CASs, 'bij')
            self.a = IPDB.get_ip_asymmetric_matrix('ChemSep NRTL', self.c.CASs, 'alphaij')
        else:
            k = IPDB.get_ip_asymmetric_matrix('ChemSep PR', self.c.CASs, 'kij')
            self.kij = k[0][1]
            kw = dict(Tcs=self.c.Tcs, Pcs=self.c.Pcs, omegas=self.c.omegas, kijs=k)
            g = CEOSGas(PRMIX, kw, HeatCapacityGases=self.p.HeatCapacityGases)
            l = CEOSLiquid(PRMIX, kw, HeatCapacityGases=self.p.HeatCapacityGases)
            self.fl = FlashVL(self.c, self.p, liquid=l, gas=g)
        th = np.linspace(0, np.pi, nx)
        self.xg = np.clip((1 - np.cos(th)) / 2, 1e-6, 1 - 1e-6)
        self.lp = np.linspace(np.log(Pmin), np.log(Pmax), nP)
        names = ['T', 'lna', 'hL', 'hV', 'rhoL', 'rhoV', 'sig', 'mu']
        tab = {n: np.zeros((nx, nP)) for n in names}
        for j, lp in enumerate(self.lp):
            for i, x in enumerate(self.xg):
                for n, v in zip(names, self._tie(x, np.exp(lp))):
                    tab[n][i, j] = v
        self.s = {n: RectBivariateSpline(self.xg, self.lp, tab[n], kx=3, ky=3) for n in names}

    # ---- pure thermodynamic functions (J/mol, Pa, K) ----
    def _act(self, x, T):
        return NRTL(T=T, xs=[x, 1 - x], tau_bs=self.b, alpha_cs=self.a)

    def _hig(self, T):
        return [h.T_dependent_property_integral(298.15, T) for h in self.p.HeatCapacityGases]

    def _hliq(self, x, T):
        h = self._hig(T)
        hv = [e(T) for e in self.p.EnthalpyVaporizations]
        return x * (h[0] - hv[0]) + (1 - x) * (h[1] - hv[1]) + self._act(x, T).HE()

    def _tie(self, x, P):
        zs = [x, 1 - x]
        if self.method == 'NRTL':
            def f(T):
                g = self._act(x, T).gammas()
                return x*g[0]*self.p.VaporPressures[0](T) + (1-x)*g[1]*self.p.VaporPressures[1](T) - P
            T = brentq(f, 230, 520, xtol=1e-9)
            g = self._act(x, T).gammas()
            a = g[0]*self.p.VaporPressures[0](T) / (g[1]*self.p.VaporPressures[1](T))
            y = a*x/(1+(a-1)*x)
            h = self._hig(T)
            hL, hV = self._hliq(x, T), y*h[0] + (1-y)*h[1]
            rhoV = P/(R*T)*(y*self.MW[0] + (1-y)*self.MW[1])/1000
        else:
            r = self.fl.flash(P=P, VF=0, zs=zs)
            T, ys = r.T, r.gas.zs
            a = ys[0]*(1-x)/(ys[1]*x)
            hL, hV = r.liquid0.H(), r.gas.H()
            rhoV = r.gas.rho_mass()
        vl = [v.T_dependent_property(T) for v in self.p.VolumeLiquids]
        rhoL = (x*self.MW[0] + (1-x)*self.MW[1])/1000/(x*vl[0] + (1-x)*vl[1])
        st = [s.T_dependent_property(T) for s in self.p.SurfaceTensions]
        mu = [m.T_dependent_property(T) for m in self.p.ViscosityLiquids]
        sig = x*st[0] + (1-x)*st[1]
        muL = np.exp(x*np.log(mu[0]) + (1-x)*np.log(mu[1]))
        return T, np.log(a), hL, hV, rhoL, rhoV, sig, muL

    def get(self, n, x, P, dx=0):
        return self.s[n].ev(np.clip(x, 1e-6, 1-1e-6), np.log(P), dx=dx)

    def y(self, x, P):
        a = np.exp(self.get('lna', x, P))
        return a*x/(1+(a-1)*x)

    def ydy(self, x, P):
        a = np.exp(self.get('lna', x, P)); da = a*self.get('lna', x, P, 1)
        d = 1+(a-1)*x
        return a*x/d, (a + x*(1-x)*da)/d**2

    # ---- feed ----
    def feed(self, z, P, q=None, T=None):
        """Return (T, q, h). Give q in [0,1] for a saturated/two-phase feed, or T."""
        Tb = float(self.get('T', z, P))
        xd = brentq(lambda x: float(self.y(x, P)) - z, 1e-6, 1-1e-6)
        Td = float(self.get('T', xd, P))
        if T is not None:
            if T <= Tb: h = self._single(z, T, P, 'l')
            elif T >= Td: h = self._single(z, T, P, 'g')
            else:
                x = brentq(lambda x: float(self.get('T', x, P)) - T, min(z, xd), max(z, xd))
                yy = float(self.y(x, P)); q = (yy-z)/(yy-x)
                h = q*float(self.get('hL', x, P)) + (1-q)*float(self.get('hV', x, P))
        else:
            f = lambda x: q*x + (1-q)*float(self.y(x, P)) - z
            x = z if q == 1 else xd if q == 0 else brentq(f, min(z, xd), max(z, xd))
            T = float(self.get('T', x, P))
            h = q*float(self.get('hL', x, P)) + (1-q)*float(self.get('hV', x, P))
        hb = float(self.get('hL', z, P)); hd = float(self.get('hV', xd, P))
        return T, (hd-h)/(hd-hb), h

    def _single(self, z, T, P, ph):
        if self.method == 'NRTL':
            if ph == 'l': return self._hliq(z, T)
            h = self._hig(T); return z*h[0] + (1-z)*h[1]
        return self.fl.flash(T=T, P=P, zs=[z, 1-z]).H()


def solve(m, N, NF, D, RR, F, z, hF, Ptop, dP, x0=None, tol=1e-10, itmax=150):
    """Solve the column. Flows kmol/h, NF and stages 1-based. Returns dict or None."""
    P = Ptop + dP*np.maximum(np.arange(N)-1, 0)       # condenser and top tray at Ptop
    B = F - D
    n = np.arange(N)
    zb = np.clip((F*z)/D, 0, 1)
    if x0 is None:
        x = np.linspace(min(.98, zb*.98+.01), .02, N) if x0 is None else x0
        x = np.linspace(min(.97, zb), max(.02, (F*z-D*min(.97, zb))/B), N)
    else:
        x = np.interp(np.linspace(0, 1, N), np.linspace(0, 1, len(x0)), x0)
    below = (n >= NF-1)                                # envelopes 1..i that include the feed
    V = np.full(N, (RR+1)*D); V[0] = 0
    Vold = None
    for it in range(itmax):
        # energy balance -> flows
        hL, hV = m.get('hL', x, P), m.get('hV', x, P)
        V2 = (RR+1)*D
        Qc = V2*(hV[1]-hL[0])
        Fi = np.where(below, F, 0.)
        Vn = V.copy()
        Vn[1] = V2
        i = n[1:-1]
        Vn[i+1] = (D*hL[0] + Qc - Fi[i]*hF + (Fi[i]-D)*hL[i])/(hV[i+1]-hL[i])
        if np.any(Vn[1:] <= 0): Vn[1:] = np.maximum(Vn[1:], 1e-3*D)
        V = Vn if it < 30 else .5*V+.5*Vn
        L = np.empty(N)
        L[:-1] = V[1:] + Fi[:-1] - D
        L[0] = RR*D; L[-1] = B
        if np.any(L <= 0): return None
        # component balances, Newton on x (tridiagonal)
        y, dy = m.ydy(x, P)
        f = np.zeros(N); lo = np.zeros(N); di = np.zeros(N); up = np.zeros(N)
        f[1:] += L[:-1]*x[:-1]; lo[:-1] = L[:-1]
        f[:-1] += V[1:]*y[1:]; up[1:] = V[1:]*dy[1:]
        f[NF-1] += F*z
        f -= L*x; di -= L
        f[0] -= D*x[0]; di[0] -= D
        f[1:] -= V[1:]*y[1:]; di[1:] -= V[1:]*dy[1:]
        try: dx = solve_banded((1, 1), np.vstack([up, di, lo]), -f)
        except Exception: return None
        if not np.all(np.isfinite(dx)): return None
        # keep every composition inside (0,1)
        t = min(1., .25/max(np.max(np.abs(dx)), 1e-30)) if it < 60 else .5
        xn = x + t*dx
        xn = np.where(xn <= 0, x*.1, np.where(xn >= 1, 1-(1-x)*.1, xn))
        err = np.max(np.abs(xn-x)); ev = 1 if Vold is None else np.max(np.abs(V-Vold))/V2
        Vold = V.copy(); x = xn
        if err < tol and ev < 1e-9 and it > 2: break
    else:
        return None
    y = m.y(x, P); T = m.get('T', x, P)
    hL, hV = m.get('hL', x, P), m.get('hV', x, P)
    Qc = V[1]*(hV[1]-hL[0])/3600                       # kW (kmol/h * J/mol = kJ/h)
    Qr = (D*hL[0]+B*hL[-1]-F*hF)/3600 + Qc
    return dict(x=x, y=y, T=T, P=P, L=L, V=V, Qc=Qc, Qr=Qr, xD=x[0], xB=x[-1], N=N, NF=NF, R=RR, D=D, B=B,
                mb=abs(D*x[0]+B*x[-1]-F*z)/F, eb=abs(V[-1]*(hV[-1]-hL[-1]) + L[-2]*(hL[-1]-hL[-2]) - Qr*3600)/(abs(Qr)*3600))
