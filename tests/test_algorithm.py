"""Einheiten gegen Handrechnung (Handbeispiel aus dem Plan: Nachfrage 0 / 1 / 2 mit 1/4, 1/2, 1/4, h = 1, p = 4).

Die Erwartungswerte stehen als Rechnung im Test, nicht als Abschrift des Codes."""

from fractions import Fraction as F

import numpy as np
import pytest

import lzp_algorithm as A

PMF = (0.25, 0.5, 0.25)


def test_cost_one_period_hand_values():
    # phi(x) = 1/4 (x)+ ... : x = 0: 4 * (1/2 * 1 + 1/4 * 2) = 4; x = 1: 1/4 * 1 + 4 * 1/4 = 5/4; x = 2: 1/2 * 1 + 1/4 * 2 = 1; x = 3: 3/4 + 1/2 + 1/4 = 3 - 1 = 2
    assert A.cost_one_period(0, PMF, 1.0, 4.0) == pytest.approx(4.0)
    assert A.cost_one_period(1, PMF, 1.0, 4.0) == pytest.approx(5 / 4)
    assert A.cost_one_period(2, PMF, 1.0, 4.0) == pytest.approx(1.0)
    assert A.cost_one_period(3, PMF, 1.0, 4.0) == pytest.approx(2.0)
    assert A.cost_one_period(-1, PMF, 1.0, 4.0) == pytest.approx(8.0)   # Nettobestand -1: p * (E[D] + 1) = 4 * 2


def test_hand_phi_is_exact_fractions():
    assert [A.hand_phi(x) for x in (-1, 0, 1, 2, 3, 4)] == [F(8), F(4), F(5, 4), F(1), F(2), F(3)]


def test_step_lost_and_backorder_follow_the_pipeline():
    assert A.step_lost(1, (0,), 2, 0) == (1, (2,))        # Bestand 1 bleibt, gestern bestellte 0 kommt an, neue Bestellung 2 rückt in die Pipeline
    assert A.step_lost(0, (1,), 1, 2) == (1, (1,))        # Nachfrage 2 bei Bestand 0 verfällt, die gestern bestellte 1 kommt an
    assert A.step_backorder(0, (1,), 3, 2) == (-1, (3,))  # Rückstand: 0 - 2 + 1 = -1
    assert A.step_lost(2, (), 3, 1) == (4, ())            # Lieferzeit 1: die Bestellung kommt sofort an
    assert A.step_backorder(2, (), 3, 4) == (1, ())


def test_position_is_stock_plus_pipeline():
    assert A.position(1, (0,)) == 1 and A.position(0, (1,)) == 1
    assert A.position(-3, (2, 4)) == 3
    assert A.position(5, ()) == 5


def test_three_period_values_lost():
    a_vals = A.three_period_values(1, 0, "lost")            # Zustand A: Bestand 1, gestern 0
    b_vals = A.three_period_values(0, 1, "lost")            # Zustand B: Bestand 0, gestern 1
    assert a_vals[2] == F(17, 16) and a_vals[1] == F(79, 64)
    assert b_vals[1] == F(19, 16) and b_vals[2] == F(5, 4)
    assert A.best_action(a_vals) == 2 and A.best_action(b_vals) == 1


def test_three_period_values_backorder_same_for_both_states():
    a_vals = A.three_period_values(1, 0, "backorder")
    b_vals = A.three_period_values(0, 1, "backorder")
    assert a_vals == b_vals
    assert a_vals[3] == F(13, 8) and a_vals[2] == F(75, 32) and a_vals[4] == F(133, 64)
    assert A.best_action(a_vals) == 3


def test_three_period_values_rejects_unknown_mode():
    with pytest.raises(ValueError):
        A.three_period_values(1, 0, "unbekannt")


def test_newsvendor_level_hand_binomial():
    # Summe dreier Nachfragen ~ Binomial(6; 1/2): F(3) = 21/32 < 4/5 <= F(4) = 57/64, also S = 4
    assert A.newsvendor_level_exact(2, F(4, 5), A.HAND_PMF) == 4
    assert A.newsvendor_level(2, 0.8, PMF) == 4
    assert A.newsvendor_level(0, 0.5, PMF) == 1        # F(0) = 1/4 < 1/2 <= F(1) = 3/4


def test_poisson_pmf_normalises_and_has_the_right_mean():
    pmf = A.poisson_pmf(3.0, 80)
    assert pmf.sum() == pytest.approx(1.0, abs=1e-14)
    assert (pmf * np.arange(80)).sum() == pytest.approx(3.0, abs=1e-12)
    assert pmf[0] == pytest.approx(np.exp(-3.0))
    sf = A.poisson_sf(3.0, 10)
    assert sf[0] == pytest.approx(1.0) and sf[1] == pytest.approx(1 - np.exp(-3.0))


def test_poisson_pmf_dump_keeps_the_rest_on_the_last_value():
    pd = A.poisson_pmf_dump(3.0, 16)
    assert pd.sum() == pytest.approx(1.0, abs=1e-15) and pd[-1] > A.poisson_pmf(3.0, 17)[-1]


def test_always_order_nothing_costs_phi_of_zero(hand_model):
    g, pi = A.evaluate(hand_model.mdp, hand_model.pol_const(0))
    assert g == pytest.approx(4.0)                         # Bestand 0 bleibt: p * E[D] = 4
    assert pi[0] == pytest.approx(1.0)


def test_rvi_and_policy_iteration_agree_on_the_hand_instance(hand_model):
    g, pol, h, _ = hand_model.mdp.rvi(tol=1e-12)
    g_pi, pol_pi, _, _ = A.policy_iteration(hand_model.mdp, np.zeros(hand_model.S, dtype=int))
    assert g == pytest.approx(g_pi, abs=1e-8)
    assert g == pytest.approx(1.3105590062, abs=1e-9)      # Wert der Aufzählung aller 3^12 Politiken (tests/test_oracle_lieferzeit_position.py)


def test_evaluate_of_the_optimal_policy_equals_rvi(lost_p9_l2):
    m, mdp, g, pol, _ = lost_p9_l2
    g_eval, pi = A.evaluate(mdp, pol)
    assert g_eval == pytest.approx(g, abs=1e-8)
    assert pi.sum() == pytest.approx(1.0) and (pi > 1e-9).sum() == 60


def test_position_groups_counts_a_two_state_example():
    # Zwei Zustände mit derselben Position 1, optimale Aktionen 2 und 1 -> keine einheitliche Position; Position 3 hat nur einen Zustand
    IP = np.array([1, 1, 3])
    pi = np.array([0.25, 0.25, 0.5])
    pol = np.array([2, 1, 0])
    q = np.array([[5.0, 1.0, 0.0], [5.0, 0.0, 1.0], [0.0, 3.0, 3.0]])
    v = q.min(axis=1)
    near = q <= v[:, None] + 1e-8
    out = A.position_groups(IP, pi, pol, q, v, near, 1e-9)
    assert (out["groups"], out["naive"], out["strict"], out["states"]) == (2, 1, 1, 3)
    assert out["mass_bad"] == pytest.approx(0.5)
    # Zwangsverlust der Position 1: gemeinsame Aktion 1 kostet im ersten Zustand 1 (gewichtet 1/2), im zweiten 0 -> 0,5; mit Masse 0,5 gewichtet -> 0,25
    assert out["worst_group_loss"] == pytest.approx(0.5) and out["forced_loss"] == pytest.approx(0.25)


def test_best_position_function_hand_instance_reaches_the_dp_cost(hand_model):
    g, _, _, _ = hand_model.mdp.rvi(tol=1e-12)
    ips = list(range(int(hand_model.IP.max()) + 1))
    g_f, f, nev = A.best_position_function(hand_model, np.zeros(len(ips), dtype=int), ips)
    assert g_f == pytest.approx(g, abs=1e-9) and nev > 0


def test_const_order_cost_for_zero_order_and_edge_cases():
    g, edge = A.const_order_cost(3.0, 0.0, 9.0)
    assert g == pytest.approx(27.0) and edge == 0.0         # Bestand bleibt 0: p * Mittel = 27
    with pytest.raises(ValueError):
        A.const_order_cost(3.0, 3.0, 9.0)                    # r >= Mittel ist kein gültiger Wert
    with pytest.raises(ValueError):
        A.const_order_cost(3.0, 2.03, 9.0)                   # kein Vielfaches von 1/20


def test_cost_real_stock_matches_integer_formula():
    for x in (0, 1, 2, 5):
        assert A.cost_real_stock(np.array([float(x)]), 3.0, 1.0, 9.0)[0] == pytest.approx(A.cost_one_period(x, A.poisson_pmf(3.0, 200), 1.0, 9.0), abs=1e-9)


def test_splitmix64_reference_value_and_vector_stream():
    assert A._mix(0) == 0xE220A8397B1DCDAF                  # bekannter Ausgabewert von SplitMix64 mit Zustand 0
    rng = A.SplitMix64(7, 3)
    start = [int(s) for s in rng.state]
    u = rng.next_uniform()
    for i, s in enumerate(start):
        assert u[i] == (A._mix(s) >> 11) / 2.0 ** 53        # derselbe Strom in reiner Python-Arithmetik
    assert ((u >= 0) & (u < 1)).all()


def test_simulation_is_reproducible_for_a_seed():
    st = A.LostSettings(p=9.0, L=1)
    m = A.LostModel(st)
    pol = m.pol_base_stock(9)
    a = A.simulate_lost(st, pol, 50, 20, 10, seed=3)
    assert a == A.simulate_lost(st, pol, 50, 20, 10, seed=3)
    assert a != A.simulate_lost(st, pol, 50, 20, 10, seed=4)
