"""Kern der Demo (numpy und scipy.sparse): Bestandssteuerung mit Lieferzeit als Markov-Entscheidungsproblem.

Eine Bestellung der Periode t kommt zu Beginn der Periode t + L an. Je Periode fallen h je Rest-Stück und p je fehlendem Stück am
Periodenende an (Bestellkosten 0). Zwei Stellungen des Umschalters:

  * **verloren**: nicht gelieferte Nachfrage verfällt, der Bestand bleibt bei mindestens 0; Zustand = (Bestand, Pipeline).
  * **Rückstand**: nicht gelieferte Nachfrage wird nachgeliefert, der Nettobestand darf negativ werden; Zustand = (Nettobestand, Pipeline)
    oder, gleich gut, die Bestandsposition (Nettobestand plus alles Bestellte) als eine Zahl.

Alle Rechenwege hängen an expliziten Grenzen: Bestellmenge je Periode höchstens Q, Bestand höchstens XM bzw. Nettobestand zwischen
xmin und xmax. Die Randmasse (Anteil der Zeit an den Grenzen) wird mitgeliefert, damit die Aussagen mit ihren Grenzen genannt werden.

Jede Rechenregel ist eine eigene Funktion mit expliziten Ein- und Ausgaben (DEMO-PLAYBOOK §1b); die Handbeispiel-Einheiten rechnen
mit exakten Brüchen. Die Rechnung der Demo und die Orakel in tests/ benutzen verschiedene Rechenwege.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction
from itertools import product

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

# ---------------------------------------------------------------------------------------------------------------------------------
# Nachfrage
# ---------------------------------------------------------------------------------------------------------------------------------


def poisson_pmf(mean: float, n: int) -> np.ndarray:
    """P(D = k) für k = 0..n-1 (Poisson, Rekursion p_k = p_(k-1) * mean / k); nichts wird abgeschnitten oder umverteilt."""
    pmf = np.empty(n)
    value = math.exp(-mean)
    for k in range(n):
        if k:
            value *= mean / k
        pmf[k] = value
    return pmf


def poisson_sf(mean: float, n: int) -> np.ndarray:
    """sf[k] = P(D >= k) für k = 0..n (Rest der Verteilung exakt als Summe über den langen Tail)."""
    tail = poisson_pmf(mean, n + 400)
    return np.array([tail[k:].sum() for k in range(n + 1)])


def poisson_pmf_dump(mean: float, dmax: int) -> np.ndarray:
    """Poisson auf 0..dmax, der Rest der Wahrscheinlichkeit liegt auf dmax (Rückstandsmodelle mit endlichem Nachfragebereich)."""
    pmf = poisson_pmf(mean, dmax + 1)
    pmf[-1] += 1.0 - pmf.sum()
    return pmf


HAND_PMF = (Fraction(1, 4), Fraction(1, 2), Fraction(1, 4))   # Handbeispiel: Nachfrage 0, 1, 2


def cost_one_period(x: int, pmf, h: float, p: float) -> float:
    """phi(x) = E[h (x - D)+ + p (D - x)+] bei Nettobestand x zu Periodenbeginn; pmf liefert P(D = d) für d = 0, 1, 2, ... (ganze Verteilung)."""
    return float(sum(pr * (h * max(x - d, 0) + p * max(d - x, 0)) for d, pr in enumerate(pmf)))


def convolve_power(pmf, k: int) -> np.ndarray:
    """Verteilung der Summe von k unabhängigen Nachfragen (k-fache Faltung)."""
    out = np.array([1.0])
    for _ in range(k):
        out = np.convolve(out, np.asarray(pmf, dtype=float))
    return out


def newsvendor_level(L: int, ratio: float, pmf) -> int:
    """Kleinster Wert S, für den die Summe der Nachfrage von L + 1 Perioden mit Wahrscheinlichkeit mindestens `ratio` höchstens S ist.

    Bei Rückstand ist das die optimale Anhebungsstufe (Base-Stock) mit ratio = p / (h + p); bei Lieferzeit L liegen L + 1 Perioden zwischen
    Bestellung und Kosten dieser Bestellung."""
    cdf = np.cumsum(convolve_power(pmf, L + 1))
    return int(np.searchsorted(cdf, ratio - 1e-12, side="left"))


def newsvendor_level_exact(L: int, ratio: Fraction, pmf) -> int:
    """Wie newsvendor_level, aber mit exakten Brüchen (pmf als Brüche); Handbeispiel: Binomial(6; 1/2), ratio 4/5 gibt 4."""
    conv = [Fraction(1)]
    for _ in range(L + 1):
        new = [Fraction(0)] * (len(conv) + len(pmf) - 1)
        for i, a in enumerate(conv):
            for j, b in enumerate(pmf):
                new[i + j] += a * b
        conv = new
    cdf = Fraction(0)
    for s, pr in enumerate(conv):
        cdf += pr
        if cdf >= ratio:
            return s
    return len(conv) - 1


# ---------------------------------------------------------------------------------------------------------------------------------
# Übergänge und Position (Einheiten)
# ---------------------------------------------------------------------------------------------------------------------------------


def position(x: int, pipe) -> int:
    """Bestandsposition: Bestand (bzw. Nettobestand) plus alles Bestellte, das noch unterwegs ist."""
    return int(x + sum(pipe))


def step_lost(x: int, pipe, a: int, d: int) -> tuple[int, tuple]:
    """Ein Periodenschritt bei verlorener Nachfrage: Zustand (x, pipe) vor der Bestellung, Bestellung a, Nachfrage d.

    pipe[0] kommt zu Beginn der nächsten Periode an, a ist der neue letzte Eintrag. Bei Lieferzeit 1 ist pipe leer und a kommt sofort an."""
    left = max(x - d, 0)
    if len(pipe) == 0:
        return left + a, ()
    return left + pipe[0], tuple(pipe[1:]) + (a,)


def step_backorder(x: int, pipe, a: int, d: int) -> tuple[int, tuple]:
    """Wie step_lost, aber der Nettobestand darf negativ werden (Rückstand)."""
    if len(pipe) == 0:
        return x - d + a, ()
    return x - d + pipe[0], tuple(pipe[1:]) + (a,)


# ---------------------------------------------------------------------------------------------------------------------------------
# Handbeispiel (exakte Brüche): drei Perioden, Lieferzeit 2, Nachfrage 0 / 1 / 2 mit 1/4, 1/2, 1/4, h = 1, p = 4
# ---------------------------------------------------------------------------------------------------------------------------------


def hand_phi(x: int, h=Fraction(1), p=Fraction(4)) -> Fraction:
    """phi(x) des Handbeispiels als exakter Bruch."""
    return sum((pr * (h * max(x - d, 0) + p * max(d - x, 0)) for d, pr in enumerate(HAND_PMF)), Fraction(0))


def three_period_values(x1: int, q: int, mode: str, amax: int = 4) -> dict[int, Fraction]:
    """Erwartete Kosten der dritten Periode in Abhängigkeit von der Bestellung a der ersten Periode (Handbeispiel, exakt).

    Zustand zu Beginn von Periode 1: Bestand x1, Bestellung q von „gestern“ (kommt zu Beginn von Periode 2 an). Die Bestellung a der
    Periode 1 kommt zu Beginn von Periode 3 an und wirkt nur auf deren Kosten. Zwischen den Perioden 1 und 2 verkauft der Bestand."""
    out = {}
    for a in range(amax + 1):
        total = Fraction(0)
        for d1, d2 in product(range(3), range(3)):
            if mode == "lost":
                x2 = max(x1 - d1, 0) + q
                x3 = max(x2 - d2, 0) + a
            elif mode == "backorder":
                x3 = (x1 - d1 + q) - d2 + a
            else:
                raise ValueError(mode)
            total += HAND_PMF[d1] * HAND_PMF[d2] * hand_phi(x3)
        out[a] = total
    return out


def best_action(values: dict[int, Fraction]) -> int:
    """Kleinste Bestellmenge mit minimalem Wert."""
    return min(values, key=lambda a: (values[a], a))


# ---------------------------------------------------------------------------------------------------------------------------------
# Markov-Entscheidungsproblem mit Durchschnittskosten
# ---------------------------------------------------------------------------------------------------------------------------------


class MDP:
    """Endlicher MDP: P[a] ist die Übergangsmatrix (CSR) der Aktion a, cost die erwarteten Kosten je (Zustand, Aktion)."""

    def __init__(self, P_list, cost):
        self.P = P_list
        self.c = cost
        self.S, self.A = cost.shape

    def q_values(self, h) -> np.ndarray:
        q = np.empty((self.S, self.A))
        for a in range(self.A):
            q[:, a] = self.c[:, a] + self.P[a] @ h
        return q

    def rvi(self, tol: float = 1e-10, maxit: int = 20000, ref: int = 0):
        """Relative Wertiteration: gibt (Kosten je Periode g, Politik, relative Werte h, Schritte)."""
        h = np.zeros(self.S)
        g = 0.0
        it = 0
        for it in range(maxit):
            v = self.q_values(h).min(axis=1)
            g = v[ref]
            h_new = v - g
            diff = float(np.max(np.abs(h_new - h)))
            h = h_new
            if diff < tol:
                break
        pol = self.q_values(h).argmin(axis=1)
        return float(g), pol, h, it

    def chain(self, policy):
        rows = [sp.diags((policy == a).astype(float)) @ self.P[a] for a in range(self.A)]
        Pp = sum(rows).tocsr()
        return Pp, self.c[np.arange(self.S), policy]


def reachable(mdp: MDP, pol, s0: int) -> np.ndarray:
    """Zustände, die die feste Politik pol vom Startzustand s0 aus erreicht (Breitensuche)."""
    seen = np.zeros(mdp.S, dtype=bool)
    seen[s0] = True
    frontier = np.array([s0])
    while frontier.size:
        news = []
        pf = pol[frontier]
        for a in np.unique(pf):
            news.append(mdp.P[a][frontier[pf == a]].indices)
        cols = np.unique(np.concatenate(news))
        cols = cols[~seen[cols]]
        seen[cols] = True
        frontier = cols
    return np.flatnonzero(seen)


def evaluate(mdp: MDP, pol, s0: int = 0) -> tuple[float, np.ndarray]:
    """Durchschnittskosten je Periode der festen Politik pol und ihre stationäre Verteilung (exakt über die erreichbaren Zustände).

    Kleine erreichbare Mengen: dünnes lineares System. Ab 3000 Zuständen die Potenzmethode auf der trägen Kette (P + I) / 2, die dieselbe
    stationäre Verteilung hat und weniger Speicher braucht."""
    R = reachable(mdp, pol, s0)
    n = R.size
    inv = np.full(mdp.S, -1, dtype=np.int64)
    inv[R] = np.arange(n)
    rr, cc, vv = [], [], []
    for a in np.unique(pol[R]):
        rows = R[pol[R] == a]
        M = mdp.P[a][rows]
        rr.append(np.repeat(inv[rows], np.diff(M.indptr)))
        cc.append(inv[M.indices])
        vv.append(M.data)
    Pr = sp.csr_matrix((np.concatenate(vv), (np.concatenate(rr), np.concatenate(cc))), shape=(n, n))
    if n == 1:
        pi_r = np.array([1.0])
    elif n > 3000:
        PT = ((Pr + sp.identity(n, format="csr")) * 0.5).T.tocsr()
        pi_r = np.full(n, 1.0 / n)
        for _ in range(200000):
            pn = PT @ pi_r
            if np.abs(pn - pi_r).sum() < 1e-14:
                pi_r = pn
                break
            pi_r = pn
        pi_r = np.maximum(pi_r, 0)
        pi_r /= pi_r.sum()
    else:
        A = (sp.identity(n, format="csr") - Pr.T).tolil()
        A[n - 1, :] = 1.0
        b = np.zeros(n)
        b[n - 1] = 1.0
        pi_r = spla.spsolve(A.tocsc(), b)
        pi_r = np.maximum(pi_r, 0)
        pi_r /= pi_r.sum()
    pi = np.zeros(mdp.S)
    pi[R] = pi_r
    cp = mdp.c[np.arange(mdp.S), pol]
    return float(pi @ cp), pi


def policy_iteration(mdp: MDP, pol0, s0: int = 0, maxit: int = 50, tol: float = 1e-9):
    """Politik-Iteration für Durchschnittskosten (zweiter Rechenweg neben rvi): löst g + h = c + P h mit h[s0] = 0 und verbessert die Politik,
    wobei bei Gleichstand die alte Aktion bleibt. Gibt (g, Politik, h, Zahl Verbesserungen) zurück."""
    S, A = mdp.S, mdp.A
    pol = np.array(pol0, copy=True)
    for it in range(maxit):
        Pp, cp = mdp.chain(pol)
        others = np.array([i for i in range(S) if i != s0])
        IminusP = (sp.identity(S, format="csr") - Pp).tocsc()
        M = sp.hstack([IminusP[:, others], sp.csc_matrix(np.ones((S, 1)))]).tocsc()
        sol = spla.spsolve(M, cp)
        h = np.zeros(S)
        h[others] = sol[:S - 1]
        g = float(sol[S - 1])
        q = mdp.q_values(h)
        cur = q[np.arange(S), pol]
        best = q.argmin(axis=1)
        better = q[np.arange(S), best] < cur - tol
        if not better.any():
            return g, pol, h, it
        pol = np.where(better, best, pol)
    return g, pol, h, maxit


# ---------------------------------------------------------------------------------------------------------------------------------
# Modell 1: verlorene Nachfrage, Zustand (Bestand, Pipeline)
# ---------------------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class LostSettings:
    mean: float = 3.0
    h: float = 1.0
    p: float = 9.0
    L: int = 2
    Q: int = 8        # Bestellgrenze: größte Bestellmenge je Periode
    XM: int = 26      # Bestandsgrenze: Bestand 0..XM
    demand: str = "poisson"   # "poisson" oder "hand" (Nachfrage 0 / 1 / 2 mit 1/4, 1/2, 1/4)


class LostModel:
    """Verlorene Nachfrage mit voller Pipeline. Zustandsindex: ((Bestand * (Q+1) + Pipeline[0]) * (Q+1) + ...); Zustand 0 = leer."""

    def __init__(self, st: LostSettings):
        self.st = st
        if st.L < 1:
            raise ValueError("Lieferzeit mindestens 1")
        self.npipe = st.L - 1
        dims = [st.XM + 1] + [st.Q + 1] * self.npipe
        self.dims = dims
        self.S = int(np.prod(dims))
        grid = np.indices(dims).reshape(len(dims), -1)
        self.x = grid[0]
        self.pipe = grid[1:]
        self.IP = self.x + (self.pipe.sum(axis=0) if self.npipe else 0)
        self.A = st.Q + 1
        if st.demand == "poisson":
            self.pmf = poisson_pmf(st.mean, st.XM + 1)
            self.sf = poisson_sf(st.mean, st.XM + 1)
            self.mean = st.mean
        elif st.demand == "hand":
            full = np.zeros(st.XM + 2)
            full[:3] = [0.25, 0.5, 0.25]
            self.pmf = full[:st.XM + 1]
            self.sf = full[::-1].cumsum()[::-1]
            self.mean = 1.0
        else:
            raise ValueError(st.demand)
        xs = np.arange(st.XM + 1)
        left = np.array([sum(self.pmf[d] * (x - d) for d in range(x)) for x in xs])   # E[(x - D)+]
        short = self.mean - xs + left                                                   # E[(D - x)+]
        self.ec1 = st.h * left + st.p * short

    def idx(self, xn, pn):
        i = np.minimum(xn, self.st.XM)
        for k in range(self.npipe):
            i = i * (self.st.Q + 1) + pn[k]
        return i

    def _arrive(self, left, pipe, a, n):
        if self.st.L == 1:
            return left + a, []
        return left + pipe[0], list(pipe[1:]) + [np.full(n, a)]

    def build(self) -> MDP:
        S, A, XM = self.S, self.A, self.st.XM
        x, pipe = self.x, self.pipe
        ec = self.ec1[x]
        rows_all = np.arange(S)
        Pl = []
        cost = np.zeros((S, A))
        for a in range(A):
            R, C, V = [], [], []
            for d in range(XM):
                m = x > d
                r = rows_all[m]
                xn, pn = self._arrive(x[m] - d, pipe[:, m], a, r.size)
                R.append(r)
                C.append(self.idx(xn, pn))
                V.append(np.full(r.size, self.pmf[d]))
            xn, pn = self._arrive(np.zeros(S, dtype=int), pipe, a, S)        # Nachfrage >= Bestand: Rest 0
            R.append(rows_all)
            C.append(self.idx(xn, pn))
            V.append(self.sf[x])
            M = sp.csr_matrix((np.concatenate(V), (np.concatenate(R), np.concatenate(C))), shape=(S, S))
            M.eliminate_zeros()
            Pl.append(M)
            cost[:, a] = ec
        self.mdp = MDP(Pl, cost)
        return self.mdp

    # Politiken als Aktion je Zustand -----------------------------------------------------------------------------------------
    def pol_base_stock(self, S_: int):
        return np.clip(S_ - self.IP, 0, self.st.Q).astype(int)

    def pol_capped(self, S_: int, cap: int):
        return np.minimum(np.clip(S_ - self.IP, 0, self.st.Q), cap).astype(int)

    def pol_const(self, q: int):
        return np.full(self.S, q, dtype=int)

    def pol_position(self, f):
        """f[Position] = Bestellmenge; über das Ende von f hinaus gilt der letzte Wert."""
        ip = np.minimum(self.IP, len(f) - 1)
        return np.asarray(f)[ip].astype(int)


def best_base_stock(m: LostModel, s_range) -> tuple[float, int]:
    """Beste Anhebungsstufe S der Regel „auf S auffüllen“ (höchstens Q je Periode), exakt ausgewertet."""
    best = (1e18, -1)
    for s in s_range:
        g, _ = evaluate(m.mdp, m.pol_base_stock(s))
        if g < best[0]:
            best = (g, s)
    return best


def best_capped(m: LostModel, s_range, caps) -> tuple[float, int, int]:
    """Beste Kombination (S, Kappe) der Regel „auf S auffüllen, aber höchstens Kappe je Periode“ (Capped Base-Stock)."""
    best = (1e18, -1, -1)
    for cap in caps:
        for s in s_range:
            g, _ = evaluate(m.mdp, m.pol_capped(s, cap))
            if g < best[0]:
                best = (g, s, cap)
    return best


def best_position_function(m: LostModel, f0, ips, sweeps: int = 6, tol: float = 1e-12):
    """Beste Regel der Form „Bestellmenge = f(Bestandsposition)“ per Koordinatenabstieg ab dem Startwert f0 (lokales Optimum, jede Auswertung exakt).

    ips: die Positionen, über die abgestiegen wird. Gibt (g, f, Zahl der Auswertungen) zurück. Ein entarteter Startwert („alles 2“) kann hängen
    bleiben: die Zahl ist die beste gefundene Kurve, also eine obere Schranke des Verlusts einer reinen Positionsregel."""
    f = np.array(f0, dtype=int)
    g, _ = evaluate(m.mdp, m.pol_position(f))
    nev = 1
    for _ in range(sweeps):
        improved = False
        for v in ips:
            keep = f[v]
            best_v, best_a = g, keep
            for a in range(m.st.Q + 1):
                if a == keep:
                    continue
                f[v] = a
                gg, _ = evaluate(m.mdp, m.pol_position(f))
                nev += 1
                if gg < best_v - tol:
                    best_v, best_a = gg, a
            f[v] = best_a
            if best_a != keep:
                g = best_v
                improved = True
        if not improved:
            break
    return g, f, nev


def all_position_functions(m: LostModel, ips, values) -> tuple[float, tuple]:
    """Aufzählung aller Funktionen der Position mit Werten in `values` (Orakel für best_position_function, nur für winzige Instanzen)."""
    best = (1e18, ())
    nip = int(m.IP.max()) + 1
    for f in product(values, repeat=len(ips)):
        full = np.zeros(nip, dtype=int)
        for v, a in zip(ips, f):
            full[v] = a
        g, _ = evaluate(m.mdp, m.pol_position(full))
        if g < best[0]:
            best = (g, f)
    return best


# ---------------------------------------------------------------------------------------------------------------------------------
# Zählweise „die Aktion hängt nur an der Position“
# ---------------------------------------------------------------------------------------------------------------------------------


def near_optimal_sets(mdp: MDP, h, tol: float):
    """Q-Werte, Optimum je Zustand und die Menge der Aktionen, die innerhalb von tol optimal sind."""
    q = mdp.q_values(h)
    v = q.min(axis=1)
    return q, v, q <= v[:, None] + tol


def position_groups(IP, pi, pol, q, v, near, eps: float) -> dict:
    """Gruppen gleicher Bestandsposition unter den erreichbaren Zuständen (stationäre Masse > eps).

    Eine Position ist **einheitlich** (naiv), wenn alle erreichbaren Zustände mit diesem Wert dieselbe argmin-Aktion haben; **streng**, wenn es
    eine Aktion gibt, die in allen diesen Zuständen innerhalb der Toleranz von `near` optimal ist. Gibt zurück: Zahl der Positionen (groups),
    naive und strenge Zahl, erreichbare Zustände, Masse der Positionen ohne gemeinsame Aktion, größter Zwangsverlust je Position (Q-Abstand der
    besten gemeinsamen Aktion, gewichtet über die Zustände der Position) und der über alle Positionen gewichtete Zwangsverlust."""
    reach = pi > eps
    ips = np.unique(IP[reach])
    naive = strict = 0
    mass_bad = worst = forced = 0.0
    for ipv in ips:
        sel = reach & (IP == ipv)
        naive += len(np.unique(pol[sel])) == 1
        w = pi[sel]
        loss_a = (w[:, None] * (q[sel] - v[sel][:, None])).sum(axis=0) / w.sum()
        gl = float(loss_a.min())
        if near[sel].all(axis=0).any():
            strict += 1
        else:
            mass_bad += float(w.sum())
        forced += float(w.sum()) * gl
        worst = max(worst, gl)
    return dict(groups=int(len(ips)), naive=int(naive), strict=int(strict), states=int(reach.sum()), mass_bad=float(mass_bad),
                worst_group_loss=float(worst), forced_loss=float(forced))


# ---------------------------------------------------------------------------------------------------------------------------------
# Modell 2: Rückstand. Position-DP (eine Zahl als Zustand) und volle Pipeline
# ---------------------------------------------------------------------------------------------------------------------------------


def position_dp(mean: float, h: float, p: float, L: int, Q: int, ipmin: int, ipmax: int, dmax: int):
    """Rückstand mit der Bestandsposition als einzigem Zustand (Werte ipmin..ipmax vor der Bestellung).

    Die Kosten der Periode t + L werden der Bestellung der Periode t zugeschrieben: c(y) = E[phi(y - D_L)] mit y = Position nach der Bestellung und
    D_L der Summe von L Nachfragen (L-fache Faltung); phi sind die Einperiodenkosten bei Nettobestand. Nachfrage: Poisson auf 0..dmax, Rest auf dmax.
    Gibt (MDP, Positionswerte) zurück."""
    pd_one = poisson_pmf_dump(mean, dmax)
    conv = convolve_power(pd_one, L)
    lo, hi = ipmin - L * dmax, ipmax + Q
    nets = np.arange(lo, hi + 1)
    d = np.arange(dmax + 1)
    phi = (pd_one[None, :] * (h * np.maximum(nets[:, None] - d[None, :], 0) + p * np.maximum(d[None, :] - nets[:, None], 0))).sum(axis=1)
    ys = np.arange(ipmin, ipmax + Q + 1)
    dl = np.arange(conv.size)
    cy = np.array([float((conv * phi[(y - dl) - lo]).sum()) for y in ys])
    ipv = np.arange(ipmin, ipmax + 1)
    n = ipv.size
    Pl = []
    cost = np.zeros((n, Q + 1))
    for a in range(Q + 1):
        R, C, V = [], [], []
        for dd, pr in zip(d, pd_one):
            R.append(np.arange(n))
            C.append(np.clip(ipv + a - dd, ipmin, ipmax) - ipmin)
            V.append(np.full(n, pr))
        M = sp.csr_matrix((np.concatenate(V), (np.concatenate(R), np.concatenate(C))), shape=(n, n))
        M.eliminate_zeros()
        Pl.append(M)
        cost[:, a] = cy[(ipv + a) - ipmin]
    return MDP(Pl, cost), ipv


@dataclass(frozen=True)
class BackorderSettings:
    mean: float = 3.0
    h: float = 1.0
    p: float = 9.0
    L: int = 3
    Q: int = 13
    dmax: int = 16
    xmin: int = -20
    xmax: int = 34


class BackorderModel:
    """Rückstand mit voller Pipeline: Zustand (Nettobestand xmin..xmax, Pipeline). Lieferzeit 0 heißt: die Bestellung kommt sofort an."""

    def __init__(self, st: BackorderSettings):
        self.st = st
        self.npipe = max(st.L - 1, 0)
        self.nx = st.xmax - st.xmin + 1
        dims = [self.nx] + [st.Q + 1] * self.npipe
        self.S = int(np.prod(dims))
        grid = np.indices(dims).reshape(len(dims), -1)
        self.x = grid[0] + st.xmin
        self.pipe = grid[1:]
        self.IP = self.x + (self.pipe.sum(axis=0) if self.npipe else 0)
        self.A = st.Q + 1
        self.pd = poisson_pmf_dump(st.mean, st.dmax)

    def idx(self, x, pipe):
        i = np.clip(x, self.st.xmin, self.st.xmax) - self.st.xmin
        for k in range(self.npipe):
            i = i * (self.st.Q + 1) + pipe[k]
        return i

    def start_state(self) -> int:
        return int((0 - self.st.xmin) * (self.st.Q + 1) ** self.npipe)

    def build(self) -> MDP:
        st, S, L = self.st, self.S, self.st.L
        Pl, cost = [], np.zeros((S, self.A))
        for a in range(self.A):
            rows, cols, vals = [], [], []
            y = self.x + a if L == 0 else self.x
            ec = np.zeros(S)
            for dd, pr in enumerate(self.pd):
                ec += pr * (st.h * np.maximum(y - dd, 0) + st.p * np.maximum(dd - y, 0))
                if L == 0:
                    xn, pn = y - dd, []
                elif L == 1:
                    xn, pn = y - dd + a, []
                else:
                    xn, pn = y - dd + self.pipe[0], list(self.pipe[1:]) + [np.full(S, a)]
                rows.append(np.arange(S))
                cols.append(self.idx(xn, pn))
                vals.append(np.full(S, pr))
            M = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(S, S))
            M.eliminate_zeros()
            Pl.append(M)
            cost[:, a] = ec
        self.mdp = MDP(Pl, cost)
        return self.mdp

    def pol_base_stock(self, S_: int):
        return np.clip(S_ - self.IP, 0, self.st.Q).astype(int)


# ---------------------------------------------------------------------------------------------------------------------------------
# Konstante Bestellmenge (reell, exakt auf einem Raster der Feinheit 1/M)
# ---------------------------------------------------------------------------------------------------------------------------------


def const_stationary(mean: float, j: int, M: int = 20, xmax: int = 120):
    """Stationäre Verteilung des Bestands bei verlorener Nachfrage, wenn in jeder Periode die Menge r = j / M ankommt (unabhängig von der Lieferzeit).

    Bestand x -> max(x - D, 0) + r; mit r = j / M liegt der Bestand auf dem Raster 1/M. Gibt (Bestandswerte, Verteilung) zurück."""
    n = xmax * M + 1
    i = np.arange(n)
    x = i / M
    dmax = int(mean * 12) + 40
    pmf = poisson_pmf(mean, dmax + 1)
    rows, cols, vals = [], [], []
    for d in range(dmax):
        m = i >= d * M
        rows.append(i[m])
        cols.append(np.minimum(i[m] - d * M + j, n - 1))
        vals.append(np.full(int(m.sum()), pmf[d]))
        m = i < d * M
        rows.append(i[m])
        cols.append(np.full(int(m.sum()), min(j, n - 1)))
        vals.append(np.full(int(m.sum()), pmf[d]))
    rows.append(i)
    cols.append(np.full(n, min(j, n - 1)))
    vals.append(np.full(n, float(poisson_sf(mean, dmax)[dmax])))
    P = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n))
    P = sp.csr_matrix(P.multiply(1.0 / np.asarray(P.sum(axis=1)).ravel()[:, None]))
    A = (sp.identity(n, format="csr") - P.T).tolil()
    A[n - 1, :] = 1.0
    b = np.zeros(n)
    b[n - 1] = 1.0
    pi = spla.spsolve(A.tocsc(), b)
    pi = np.maximum(pi, 0)
    return x, pi / pi.sum()


def cost_real_stock(x, mean: float, h: float, p: float) -> np.ndarray:
    """E[h (x - D)+ + p (D - x)+] für reelle Bestände x >= 0 (Poisson)."""
    x = np.asarray(x, dtype=float)
    pm = poisson_pmf(mean, int(x.max()) + 2)
    cum_pm = np.cumsum(pm)
    cum_dpm = np.cumsum(pm * np.arange(pm.size))
    k = np.maximum(np.ceil(x).astype(int) - 1, -1)
    kk = np.maximum(k, 0)
    left = np.where(k >= 0, x * cum_pm[kk] - cum_dpm[kk], 0.0)
    return h * left + p * (mean - x + left)


def const_order_cost(mean: float, r: float, p: float, h: float = 1.0, M: int = 20, xmax: int = 120) -> tuple[float, float]:
    """Kosten je Periode der konstanten Bestellmenge r (Vielfaches von 1/M) und Anteil der Zeit am Bestandsrand (xmax - 1 bis xmax)."""
    j = int(round(r * M))
    if abs(j / M - r) > 1e-12:
        raise ValueError("r muss ein Vielfaches von 1/M sein")
    if r >= mean:
        raise ValueError("r >= Mittel läuft an die Bestandsgrenze: kein gültiger Wert")
    x, pi = const_stationary(mean, j, M, xmax)
    return float(pi @ cost_real_stock(x, mean, h, p)), float(pi[-M:].sum())


def best_const_order(mean: float, ps, h: float = 1.0, M: int = 20, xmax: int = 120) -> dict:
    """Beste reelle konstante Bestellmenge r < Mittel (Raster 1/M) je p. Die stationäre Verteilung hängt nicht von p ab, nur die Kosten."""
    best = {p: (1e18, 0.0, 0.0) for p in ps}
    for j in range(0, int(round(mean * M))):
        x, pi = const_stationary(mean, j, M, xmax)
        edge = float(pi[-M:].sum())
        for p in ps:
            g = float(pi @ cost_real_stock(x, mean, h, p))
            if g < best[p][0]:
                best[p] = (g, j / M, edge)
    return {p: dict(g=g, r=r, edge=edge) for p, (g, r, edge) in best.items()}


# ---------------------------------------------------------------------------------------------------------------------------------
# Simulation mit eigenem ganzzahligem Zufallsgenerator (numpy-Ströme sind zwischen Versionen nicht stabil)
# ---------------------------------------------------------------------------------------------------------------------------------

_MASK = (1 << 64) - 1


def _mix(z: int) -> int:
    z = (z + 0x9E3779B97F4A7C15) & _MASK
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & _MASK
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & _MASK
    return z ^ (z >> 31)


class SplitMix64:
    """SplitMix64 (Steele, Lea, Flood 2014) vektorisiert über `paths` unabhängige Ströme; ganzzahlig, also auf jeder Plattform gleich.

    Die Anfangszustände der Ströme entstehen aus (Zufalls-Seed, Pfadnummer) durch einmaliges Mischen."""

    def __init__(self, seed: int, paths: int):
        self.state = np.array([_mix(_mix(int(seed) & _MASK) ^ i) for i in range(paths)], dtype=np.uint64)

    def next_uniform(self) -> np.ndarray:
        with np.errstate(over="ignore"):
            self.state = self.state + np.uint64(0x9E3779B97F4A7C15)
            z = self.state
            z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
            z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
            z = z ^ (z >> np.uint64(31))
        return (z >> np.uint64(11)).astype(np.float64) * (1.0 / 9007199254740992.0)


def sample_poisson(rng: SplitMix64, cdf: np.ndarray) -> np.ndarray:
    """Poisson-Stichprobe je Pfad über die Umkehrfunktion der Summenfunktion `cdf` (letzter Eintrag 1)."""
    return np.searchsorted(cdf, rng.next_uniform(), side="right")


def simulate_lost(st: LostSettings, pol, T: int, paths: int, burn: int, seed: int) -> tuple[float, float]:
    """Monte-Carlo der verlorenen Nachfrage mit der festen Politik pol (Aktion je Zustandsindex des LostModel).

    Gibt (Mittel der Kosten je Periode über die Pfade, Standardfehler des Mittels) zurück. Die Pfade starten leer; die ersten `burn` Perioden
    zählen nicht (Einschwingzeit)."""
    rng = SplitMix64(seed, paths)
    pmf = poisson_pmf(st.mean, 200)
    cdf = np.cumsum(pmf)
    cdf[-1] = 1.0
    L = st.L
    x = np.zeros(paths, dtype=np.int64)
    pipe = np.zeros((paths, max(L - 1, 0)), dtype=np.int64)
    total = np.zeros(paths)
    pol = np.asarray(pol)
    for t in range(T + burn):
        idx = x.copy()
        for k in range(L - 1):
            idx = idx * (st.Q + 1) + pipe[:, k]
        a = pol[idx]
        d = sample_poisson(rng, cdf)
        if t >= burn:
            total += st.h * np.maximum(x - d, 0) + st.p * np.maximum(d - x, 0)
        left = np.maximum(x - d, 0)
        if L == 1:
            x = np.minimum(left + a, st.XM)
        else:
            x = np.minimum(left + pipe[:, 0], st.XM)
            pipe = np.concatenate([pipe[:, 1:], a[:, None]], axis=1)
    per = total / T
    return float(per.mean()), float(per.std(ddof=1) / np.sqrt(paths))
