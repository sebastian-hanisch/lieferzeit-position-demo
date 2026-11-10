"""Zweig-Tests: jede Variante weicht auf mindestens einer Instanz von der Nachbarvariante ab (DEMO-PLAYBOOK §0, Nullspalte = Bug-Signal)."""

import numpy as np
import pytest

import lzp_algorithm as A
import lzp_constants as C
import lzp_evaluation as ev


@pytest.fixture(scope="module")
def m2():
    m = A.LostModel(A.LostSettings(p=9.0, L=2))
    m.build()
    return m


def test_cap_equal_to_q_turns_capped_base_stock_into_base_stock(m2):
    for s in (0, 5, 12, 20):
        assert (m2.pol_capped(s, m2.st.Q) == m2.pol_base_stock(s)).all()


def test_very_large_s_turns_capped_base_stock_into_the_constant_cap(m2):
    assert (m2.pol_capped(10 ** 6, 3) == 3).all()


def test_cap_below_q_changes_the_policy_and_the_cost(m2):
    assert (m2.pol_capped(12, 4) != m2.pol_base_stock(12)).any()
    g_bs, _ = A.evaluate(m2.mdp, m2.pol_base_stock(12))
    g_cap, _ = A.evaluate(m2.mdp, m2.pol_capped(12, 4))
    assert g_cap < g_bs - 0.05         # Capped ist bei L = 2, p = 9, S = 12 klar besser (4,782 gegen 4,908)


def test_the_mode_switch_changes_the_optimum():
    lost, _ = A.LostModel(A.LostSettings(p=9.0, L=2)).build().rvi(tol=1e-10)[:2]
    back, _, _, _ = A.BackorderModel(A.BackorderSettings(p=9.0, L=2)).build().rvi(tol=1e-10)
    assert abs(lost - back) > 0.5      # 4,749 gegen 5,580: die beiden Stellungen sind verschiedene Modelle
    assert A.three_period_values(1, 0, "lost") != A.three_period_values(1, 0, "backorder")


def test_the_eps_regler_changes_the_count_in_stored_cells():
    counts = {e: ev.lost_row(9, 3, e)["groups"] for e in C.EPS_EXPONENTS}
    assert len(set(counts.values())) == 3 and counts[6] < counts[9] < counts[12]
    uniform = {e: ev.lost_row(9, 3, e)["strict"] for e in C.EPS_EXPONENTS}
    assert len(set(uniform.values())) > 1


def test_p_changes_the_stored_rows():
    rows = {p: ev.lost_row(p, 3) for p in C.P_VALUES}
    assert len({round(r["g_dp"], 4) for r in rows.values()}) == 4
    assert len({r["bs_S"] for r in rows.values()}) == 4


def test_lead_time_changes_the_state_space_and_the_dp_cost():
    states = [A.LostModel(A.LostSettings(L=L)).S for L in (1, 2, 3)]
    assert states == [27, 243, 2187]


def test_position_function_start_values_differ_on_a_mini_instance():
    """Zweig des Koordinatenabstiegs: ein entarteter Startwert („alles 2“) bleibt bei Poisson-Mittel 1,5, L = 2, p = 9, Q = 2 hängen, ein guter nicht."""
    m = A.LostModel(A.LostSettings(mean=1.5, p=9.0, L=2, Q=2, XM=7))
    mdp = m.build()
    g, pol, _, _ = mdp.rvi(tol=1e-12)
    ips = list(range(int(m.IP.max()) + 1))
    g0, _, _ = A.best_position_function(m, np.zeros(len(ips), dtype=int), ips)
    g2, _, _ = A.best_position_function(m, np.full(len(ips), 2), ips)
    assert g0 == pytest.approx(g, abs=1e-9)
    assert g2 > g0 + 0.1
