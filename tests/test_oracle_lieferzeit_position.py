"""Orakel-Tests: die Kernrechnungen gegen einen UNABHÄNGIGEN Rechenweg (DEMO-PLAYBOOK §12, ORACLE-PLAYBOOK §5).

  1. Aufzählung aller 3^12 = 531.441 Politiken der Handinstanz mit eigener dichter Matrizenrechnung (kein Code aus lzp_algorithm) gegen Wertiteration und
     Politik-Iteration der Demo. Dieser Test braucht einige Sekunden (ausdrücklich der längste der Datei).
  2. Alle 3^6 = 729 Funktionen der Bestandsposition derselben Instanz gegen den Koordinatenabstieg der Demo.
  3. Rückstand: Kosten der Position-DP und der Pipeline-DP gegen die geschlossene Formel des Newsvendor-Modells (scipy.stats.poisson, Poisson-Additivität).
  4. Simulation (eigener ganzzahliger Generator) gegen die exakte Auswertung: 4 Zufalls-Seeds, 4 Standardfehler.
  5. Konstante Bestellmenge: gegen eine eigene dichte Kette auf dem ganzzahligen Gitter (r = 2) und gegen Simulation (r = 2,6).
Das Orakel (Teil 1) hängt nur von der Handinstanz ab, die der Plan mit Brüchen von Hand gerechnet hat."""

import itertools

import numpy as np
import pytest
from scipy.stats import poisson

import lzp_algorithm as A

# --------------------------------------------------------------------------------------------------------------------------------
# Eigene Handinstanz: Zustände (x, q) mit x = 0..3, q = 0..2, Index 3x + q; Nachfrage 0 / 1 / 2 mit 1/4, 1/2, 1/4; h = 1, p = 4; verlorene Nachfrage
# --------------------------------------------------------------------------------------------------------------------------------
PD = (0.25, 0.5, 0.25)
XMAX, QMAX = 3, 2


def _phi(x):
    return sum(pr * ((x - d if x > d else 0) + 4 * (d - x if d > x else 0)) for d, pr in enumerate(PD))


def _hand_chain():
    n = (XMAX + 1) * (QMAX + 1)
    Pa = np.zeros((QMAX + 1, n, n))
    cost = np.zeros(n)
    for x in range(XMAX + 1):
        for q in range(QMAX + 1):
            s = 3 * x + q
            cost[s] = _phi(x)
            for a in range(QMAX + 1):
                for d, pr in enumerate(PD):
                    x2 = min((x - d if x > d else 0) + q, XMAX)
                    Pa[a, s, 3 * x2 + a] += pr
    return Pa, cost


def _limit_costs(Pa, cost, block, squarings=14):
    """Durchschnittskosten je Politik (Zeilen von `block`) vom Startzustand 0 aus: Potenzen der trägen Kette (P + I) / 2 (gleiche stationäre Masse, aperiodisch)."""
    n = cost.size
    P = Pa[block, np.arange(n)[None, :], :]
    Pl = 0.5 * (P + np.eye(n)[None, :, :])
    for _ in range(squarings):
        Pl = np.matmul(Pl, Pl)
    return Pl[:, 0, :] @ cost


def test_enumeration_of_all_531441_policies_matches_value_and_policy_iteration(hand_model):
    Pa, cost = _hand_chain()
    best = 1e18
    it = itertools.product(range(3), repeat=12)
    total = 0
    while True:
        block = np.array(list(itertools.islice(it, 30000)), dtype=np.int8)
        if block.size == 0:
            break
        total += block.shape[0]
        best = min(best, float(_limit_costs(Pa, cost, block).min()))
    assert total == 3 ** 12
    g_rvi, _, _, _ = hand_model.mdp.rvi(tol=1e-12)
    g_pi, _, _, _ = A.policy_iteration(hand_model.mdp, np.zeros(hand_model.S, dtype=int))
    assert best == pytest.approx(g_rvi, abs=1e-8)
    assert best == pytest.approx(g_pi, abs=1e-8)
    assert best == pytest.approx(1.3105590062, abs=1e-8)


def test_all_729_position_functions_match_the_coordinate_descent(hand_model):
    Pa, cost = _hand_chain()
    funcs = np.array(list(itertools.product(range(3), repeat=6)), dtype=np.int64)          # f[Position], Positionen 0..5
    pos = np.array([x + q for x in range(XMAX + 1) for q in range(QMAX + 1)])
    block = funcs[:, pos].astype(np.int8)
    g_all = _limit_costs(Pa, cost, block)
    g_min = float(g_all.min())
    ips = list(range(6))
    g_cd, f, _ = A.best_position_function(hand_model, np.zeros(6, dtype=int), ips)
    assert g_cd == pytest.approx(g_min, abs=1e-9)
    g_dp, _, _, _ = hand_model.mdp.rvi(tol=1e-12)
    assert g_min == pytest.approx(g_dp, abs=1e-8)       # in der Handinstanz ist die beste Funktion der Position die DP selbst
    # die Auswertung der Demo stimmt für die gefundene Kurve mit der dichten Rechnung überein
    f_full = np.asarray(f)[pos].astype(np.int8)[None, :]
    assert float(_limit_costs(Pa, cost, f_full)[0]) == pytest.approx(g_cd, abs=1e-9)


# --------------------------------------------------------------------------------------------------------------------------------
# Rückstand: geschlossene Formel (Newsvendor über L + 1 Perioden, Poisson-Additivität)
# --------------------------------------------------------------------------------------------------------------------------------


def _newsvendor_cost(p, L, mean=3.0, h=1.0):
    """min_S E[h (S - X)+ + p (X - S)+] mit X ~ Poisson(mean (L + 1)), direkt aus der Poisson-Verteilung von scipy summiert."""
    lam = mean * (L + 1)
    k = np.arange(0, int(lam * 6 + 60))
    pm = poisson.pmf(k, lam)
    best = min(float((pm * (h * np.maximum(S - k, 0) + p * np.maximum(k - S, 0))).sum()) for S in range(0, len(k)))
    s_opt = poisson.ppf(p / (h + p), lam)
    return best, int(s_opt)


@pytest.mark.parametrize("p", [4, 9, 19, 39])
def test_position_dp_equals_the_newsvendor_formula_for_every_lead_time(p):
    for L in range(0, 6):
        mdp, ipv = A.position_dp(3.0, 1.0, float(p), L, 13, -30, 45, 16)
        g, pol, _, _ = mdp.rvi(tol=1e-11)
        g_closed, s_closed = _newsvendor_cost(p, L)
        assert g == pytest.approx(g_closed, abs=2e-5), (p, L)          # Abweichung nur durch die Begrenzung der Nachfrage auf 0..16 (Rest auf 16)
        assert A.newsvendor_level(L, p / (1.0 + p), A.poisson_pmf(3.0, 120)) == s_closed


@pytest.mark.parametrize("L", [0, 1, 2])
def test_backorder_pipeline_dp_equals_the_newsvendor_formula(L):
    bm = A.BackorderModel(A.BackorderSettings(p=9.0, L=L))
    g, _, _, _ = bm.build().rvi(tol=1e-10)
    assert g == pytest.approx(_newsvendor_cost(9, L)[0], abs=2e-5)


# --------------------------------------------------------------------------------------------------------------------------------
# Simulation gegen exakte Auswertung
# --------------------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("L", [1, 2])
def test_simulation_matches_the_exact_evaluation_within_four_standard_errors(L):
    st = A.LostSettings(p=9.0, L=L)
    m = A.LostModel(st)
    mdp = m.build()
    _, pol, _, _ = mdp.rvi(tol=1e-10)
    s_bs = {1: 9, 2: 12}[L]
    for name, policy in (("DP", pol), ("Base-Stock", m.pol_base_stock(s_bs))):
        exact, _ = A.evaluate(mdp, policy)
        means, ses = [], []
        for seed in range(4):
            mean, se = A.simulate_lost(st, policy, 400, 1500, 100, seed)
            means.append(mean)
            ses.append(se)
        se_all = float(np.sqrt(np.sum(np.square(ses))) / 4)
        assert abs(np.mean(means) - exact) <= 4 * se_all, (name, L, np.mean(means), exact, se_all)


# --------------------------------------------------------------------------------------------------------------------------------
# Konstante Bestellmenge
# --------------------------------------------------------------------------------------------------------------------------------


def test_const_order_integer_quantity_against_an_own_dense_chain():
    """r = 2, Mittel 3, p = 9: eigene Kette auf dem ganzzahligen Gitter 0..150 (Lindley-Rekursion x' = (x - D)+ + 2), Kosten mit scipy.stats.poisson."""
    n = 151
    d = np.arange(0, 80)
    pm = poisson.pmf(d, 3.0)
    P = np.zeros((n, n))
    for x in range(n):
        for dd, pr in zip(d, pm):
            P[x, min(max(x - dd, 0) + 2, n - 1)] += pr
        P[x, min(2, n - 1)] += 1.0 - pm.sum()
    A_ = np.vstack([P.T - np.eye(n), np.ones(n)])
    b = np.zeros(n + 1)
    b[-1] = 1.0
    pi = np.linalg.lstsq(A_, b, rcond=None)[0]
    phi = np.array([float((pm * (1.0 * np.maximum(x - d, 0) + 9.0 * np.maximum(d - x, 0))).sum()) for x in range(n)])
    g_own = float(pi @ phi)
    g, edge = A.const_order_cost(3.0, 2.0, 9.0)
    assert g == pytest.approx(g_own, abs=1e-7)
    assert edge < 1e-9


def test_const_order_real_quantity_against_simulation():
    """r = 2,6, p = 9: Bestand x' = (x - D)+ + 2,6 mit eigenem Zufallsgenerator simuliert, 4 Zufalls-Seeds, 5 Standardfehler."""
    cdf = np.cumsum(poisson.pmf(np.arange(0, 200), 3.0))
    cdf[-1] = 1.0
    exact, _ = A.const_order_cost(3.0, 2.6, 9.0)
    means = []
    for seed in range(4):
        rng = A.SplitMix64(seed, 2000)
        x = np.zeros(2000)
        total = np.zeros(2000)
        for t in range(1100):
            dem = A.sample_poisson(rng, cdf)
            if t >= 100:
                total += 1.0 * np.maximum(x - dem, 0) + 9.0 * np.maximum(dem - x, 0)
            x = np.maximum(x - dem, 0) + 2.6
        per = total / 1000
        means.append((per.mean(), per.std(ddof=1) / np.sqrt(2000)))
    se = float(np.sqrt(sum(s ** 2 for _, s in means)) / 4)
    assert abs(np.mean([m for m, _ in means]) - exact) <= 5 * se
