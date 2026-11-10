"""Eigenschaftstests: Skalierung, Monotonie, Verschiebung bei gleicher Position (ORACLE-PLAYBOOK §5)."""

import numpy as np
import pytest

import lzp_algorithm as A
import lzp_constants as C
import lzp_evaluation as ev


def test_costs_scale_with_h_and_p_and_the_policy_stays_the_same():
    """Kosten mal 2 bei (h, p) mal 2: dieselbe Politik, doppelte Kosten (L = 2, p = 9)."""
    m1 = A.LostModel(A.LostSettings(h=1.0, p=9.0, L=2))
    m2 = A.LostModel(A.LostSettings(h=2.0, p=18.0, L=2))
    g1, pol1, _, _ = m1.build().rvi(tol=1e-11)
    g2, pol2, _, _ = m2.build().rvi(tol=1e-11)
    assert g2 == pytest.approx(2 * g1, rel=1e-9)
    assert (pol1 == pol2).all()


def test_dp_costs_do_not_fall_with_lead_time_and_rise_with_p():
    g = {(p, L): ev.S.lost_cell(p, L)["g_dp"] for p in C.P_VALUES for L in range(1, 6)}
    for p in C.P_VALUES:
        assert all(g[(p, L)] <= g[(p, L + 1)] for L in range(1, 5)), p
    for L in range(1, 6):
        assert all(g[(a, L)] < g[(b, L)] for a, b in zip(C.P_VALUES, C.P_VALUES[1:])), L


def test_live_dp_costs_rise_with_lead_time_and_with_p():
    g = {(p, L): A.LostModel(A.LostSettings(p=float(p), L=L)).build().rvi(tol=1e-9)[0] for p in (4, 9) for L in (1, 2, 3)}
    assert g[(9, 1)] < g[(9, 2)] < g[(9, 3)] and g[(4, 1)] < g[(4, 2)] < g[(4, 3)]
    assert all(g[(4, L)] < g[(9, L)] for L in (1, 2, 3))


def test_backorder_action_depends_only_on_the_position_for_interior_states():
    """Rückstand, L = 2, p = 9: Zustände (Nettobestand, Bestelltes) mit gleicher Position haben dieselbe optimale Aktion, überall ohne Rand."""
    st = A.BackorderSettings(p=9.0, L=2)
    bm = A.BackorderModel(st)
    mdp = bm.build()
    _, pol, _, _ = mdp.rvi(tol=1e-10)
    inner = (bm.x >= st.xmin + st.dmax) & (bm.x <= st.xmax - st.Q)
    for ip in np.unique(bm.IP[inner]):
        assert len(set(pol[inner & (bm.IP == ip)].tolist())) == 1, ip


def test_backorder_shift_between_stock_and_pipeline_keeps_the_action():
    bm = A.BackorderModel(A.BackorderSettings(p=9.0, L=2))
    mdp = bm.build()
    _, pol, _, _ = mdp.rvi(tol=1e-10)
    def idx(x, q):
        return (x - bm.st.xmin) * (bm.st.Q + 1) + q
    assert pol[idx(2, 3)] == pol[idx(4, 1)] == pol[idx(5, 0)]        # Position 5


def test_stationary_hand_instance_orders_the_same_in_both_example_states(hand_model):
    """Dieselbe Position 1 in (Bestand 1, gestern 0) und (Bestand 0, gestern 1): in der stationären Handinstanz bestellt die DP in beiden 1; der Unterschied
    des Dreiperiodenfalls (test_algorithm) ist ein Mechanismus, kein Befund über die stationäre Politik."""
    a_state, b_state = 3 * 1 + 0, 3 * 0 + 1
    assert hand_model.IP[a_state] == hand_model.IP[b_state] == 1
    _, pol, _, _ = hand_model.mdp.rvi(tol=1e-12)
    assert pol[a_state] == pol[b_state] == 1
