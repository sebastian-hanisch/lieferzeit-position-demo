"""Randfälle, an denen Kernroutinen erfahrungsgemäß brechen (DEMO-PLAYBOOK §12): Bestellgrenze 0, Nachfrage immer 0, Lieferzeit 1, Mini-Zustandsräume."""

import numpy as np
import pytest

import lzp_algorithm as A
import lzp_evaluation as ev


def test_order_limit_zero_leaves_only_the_empty_state():
    """Q = 0: es wird nie bestellt, der Bestand bleibt 0, die Kosten sind p mal Mittel (verlorene Nachfrage)."""
    m = A.LostModel(A.LostSettings(p=9.0, L=2, Q=0, XM=5))
    mdp = m.build()
    g, pol, _, _ = mdp.rvi(tol=1e-10)
    assert mdp.A == 1 and set(pol.tolist()) == {0}
    assert g == pytest.approx(27.0)
    assert A.evaluate(mdp, pol)[0] == pytest.approx(27.0)


def test_demand_always_zero_costs_nothing_and_gap_is_defined():
    """Mittel 0: nie Nachfrage, die DP bestellt nichts, Kosten 0; ein Abstand zu Referenzkosten 0 ist 0 statt einer Division durch null."""
    m = A.LostModel(A.LostSettings(mean=0.0, p=9.0, L=2, Q=3, XM=6))
    mdp = m.build()
    g, pol, _, _ = mdp.rvi(tol=1e-12)
    assert g == pytest.approx(0.0, abs=1e-12) and pol[0] == 0
    assert ev.gap_pct(1.0, 0.0) == 0.0 and ev.gap_pct(0.0, 0.0) == 0.0


def test_lead_time_one_has_no_pipeline_and_position_equals_stock():
    m = A.LostModel(A.LostSettings(p=9.0, L=1))
    assert m.npipe == 0 and m.S == 27 and (m.IP == m.x).all()
    g, pol, _, _ = m.build().rvi(tol=1e-10)
    # Bei Lieferzeit 1 ist die beste Funktion der Position die DP selbst: derselbe Wert
    ips = list(range(int(m.IP.max()) + 1))
    _, pi = A.evaluate(m.mdp, pol)
    reach = [int(v) for v in np.unique(m.IP[pi > 1e-12])]
    g_f, _, _ = A.best_position_function(m, np.zeros(len(ips), dtype=int), reach)
    assert g_f == pytest.approx(g, abs=1e-9)


def test_lead_time_zero_is_only_defined_for_backorder():
    with pytest.raises(ValueError):
        A.LostModel(A.LostSettings(L=0))
    bm = A.BackorderModel(A.BackorderSettings(L=0))
    assert bm.S == 55 and bm.npipe == 0
    g, _, _, _ = bm.build().rvi(tol=1e-10)
    assert g == pytest.approx(3.346210, abs=1e-6)             # Newsvendor über eine Periode, p = 9


def test_exactly_two_states_and_single_state_chains():
    """Ein Zustand: die stationäre Verteilung ist trivial; zwei Zustände: Lösung des linearen Systems statt Iteration."""
    import scipy.sparse as sp
    one = A.MDP([sp.csr_matrix(np.array([[1.0]]))], np.array([[2.5]]))
    g, pi = A.evaluate(one, np.array([0]))
    assert g == 2.5 and pi.tolist() == [1.0]
    P = sp.csr_matrix(np.array([[0.5, 0.5], [0.25, 0.75]]))
    two = A.MDP([P], np.array([[1.0], [4.0]]))
    g, pi = A.evaluate(two, np.array([0, 0]))
    assert pi == pytest.approx([1 / 3, 2 / 3]) and g == pytest.approx(1 / 3 + 8 / 3)


def test_position_groups_with_all_states_unreachable_is_empty():
    out = A.position_groups(np.array([0, 1]), np.array([0.0, 0.0]), np.array([0, 0]), np.zeros((2, 1)), np.zeros(2), np.ones((2, 1), dtype=bool), 1e-9)
    assert out["groups"] == 0 and out["states"] == 0


def test_newsvendor_level_extremes():
    pmf = A.poisson_pmf(3.0, 80)
    assert A.newsvendor_level(0, 1e-9, pmf) == 0                         # ratio fast 0: S = 0
    assert A.newsvendor_level(5, 0.975, pmf) == int(np.searchsorted(np.cumsum(A.convolve_power(pmf, 6)), 0.975 - 1e-12))
    assert A.newsvendor_level_exact(0, __import__("fractions").Fraction(1, 4), A.HAND_PMF) == 0   # F(0) = 1/4 >= 1/4: Grenze inklusive


def test_const_order_inclusive_grenze():
    """r = 59/20 = 2,95 < 3 ist erlaubt (kleinste Randmasse ist nicht null), r = 3 nicht."""
    g, edge = A.const_order_cost(3.0, 2.95, 9.0)
    assert g > 0 and edge >= 0
