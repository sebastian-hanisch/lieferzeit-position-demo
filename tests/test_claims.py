"""Jede Zahl der README (Abschnitt „Befunde“ und die Tabelle „Zahl → Test“) wird hier nachgerechnet, Band oder exakt wie dort angegeben.

Die Zahlen der Tabelle der verlorenen Nachfrage (20 Zellen) stammen aus `lzp_data.json` (scripts/precompute.py); `test_lost_table_matches_the_plan_values` hält sie gegen die
unabhängig in der Vormessung gemessene Tabelle des Plans, die Live-Tests rechnen die kleinen Zellen (L <= 3) neu. Zählaussagen („k von m Zellen“) zählen über das ganze Raster."""

import numpy as np
import pytest

import lzp_algorithm as A
import lzp_constants as C
import lzp_evaluation as ev
import lzp_scenario as S

PS = C.P_VALUES
LS = range(1, 6)

# Tabelle der Vormessung (PLAN-03): Abstände in % der DP-Kosten; je p die Werte für L = 1..5
PLAN = {
    4: dict(g=[3.155, 3.400, 3.552, 3.648, 3.712], bs=[2.19, 5.42, 7.76, 9.65, 11.14], cap=[0.40, 0.26, 0.37, 1.55, 2.35], fpos=[0.00, 0.02, 0.24, 0.50, 0.67],
            const=[23.7, 14.8, 9.9, 7.0, 5.2], r=2.40, pos=[(9, 9), (7, 12), (4, 13), (4, 14), (4, 15)]),
    9: dict(g=[4.252, 4.749, 5.078, 5.305, 5.468], bs=[1.75, 3.35, 5.03, 6.44, 7.63], cap=[0.10, 0.69, 1.63, 0.82, 0.36], fpos=[0.00, 0.01, 0.25, 0.39, 0.28],
            const=[48.1, 32.6, 24.0, 18.7, 15.2], r=2.60, pos=[(10, 10), (7, 13), (5, 14), (5, 16), (4, 16)]),
    19: dict(g=[5.252, 6.020, 6.529, 6.930, 7.250], bs=[0.71, 1.65, 3.42, 4.10, 4.88], cap=[0.06, 0.69, 0.64, 1.03, 1.53], fpos=[0.00, 0.05, 0.10, 0.25, 0.37],
             const=[83.1, 59.8, 47.3, 38.8, 32.7], r=2.70, pos=[(11, 11), (6, 15), (4, 15), (4, 15), (3, 16)]),
    39: dict(g=[6.164, 7.155, 7.886, 8.450, 8.928], bs=[0.42, 1.38, 1.47, 2.67, 3.00], cap=[0.13, 0.50, 0.53, 0.61, 0.55], fpos=[0.00, 0.04, 0.13, 0.15, 0.24],
             const=[130.1, 98.3, 79.9, 67.9, 58.9], r=2.80, pos=[(12, 12), (10, 16), (7, 17), (4, 16), (4, 16)]),
}
STATES = [27, 243, 2187, 19683, 190269]


def _rows(p):
    return [ev.lost_row(p, L, 9) for L in LS]


# --- C1 bis C4: Rückstand --------------------------------------------------------------------------------------------------------------------------


def test_c1_backorder_position_dp_equals_pipeline_dp_in_all_sixteen_cells():
    diffs = [S.backorder_cell(p, L)["pipe"]["diff_to_position"] for p in PS for L in range(0, 4)]
    assert len(diffs) == 16 and max(diffs) < 2e-10                     # größte gemessene Differenz 1,3e-10 (L = 3, p = 4)
    c = S.backorder_cell(9, 4)
    assert c["Q"] == 9 and 2e-9 < c["pipe"]["diff_to_position"] < 3e-9   # L = 4, p = 9, Q = 9: 2,4e-9


@pytest.mark.parametrize("L", [0, 1, 2, 3])
def test_c1_live_pipeline_equals_position_dp(L):
    out = ev.live_pipe_check(9, L)
    assert out["diff"] < 1e-8
    assert out["g_pos"] == pytest.approx(S.backorder_cell(9, L)["pos"]["g"], abs=1e-8)
    assert out["g_pipe"] == pytest.approx(S.backorder_cell(9, L)["pipe"]["g"], abs=1e-8)


def test_c2_state_counts_pipeline_against_position():
    assert [S.backorder_cell(9, L)["pipe"]["states"] for L in range(0, 4)] == [55, 55, 770, 10780]
    assert all(S.backorder_cell(p, L)["pos"]["states"] == 76 for p in PS for L in range(0, 6))
    assert A.BackorderModel(A.BackorderSettings(L=3)).S == 10780            # Nettobestand -20 bis 34 (55 Werte), Bestellmenge 0 bis 13 (14 Werte) hoch 2
    assert A.position_dp(3.0, 1.0, 9.0, 3, 13, -30, 45, 16)[1].size == 76    # Position -30 bis 45


def test_c3_backorder_actions_depend_only_on_the_position():
    cells = [(p, L) for p in PS for L in range(0, 4)] + [(9, 4)]
    assert len(cells) == 17
    for p, L in cells:
        grp = S.backorder_cell(p, L)["pipe"]["groups"]["1e-09"]
        assert grp["groups"] == 17 and grp["strict"] == 17 and grp["naive"] == 17, (p, L)       # 17 von 17 erreichbaren Positionen (ε = 1e-9)
    # alle Zustände ohne Rand
    expected = {0: 26, 1: 26, 2: 39, 3: 52}
    for p in PS:
        for L, n in expected.items():
            ga = S.backorder_cell(p, L)["pipe"]["groups_all"]
            assert ga["groups"] == n and ga["strict"] == n and ga["naive"] == n, (p, L)


def test_c3_live_map_backorder_all_positions_uniform():
    mp = ev.action_map(C.MODE_BACKORDER, 9)
    assert mp["groups"] == 17 and mp["strict"] == 17 and mp["mixed"] == [] and mp["states"] == 770 and mp["reachable"] == 224


def test_c4_base_stock_is_the_dp_policy_and_s_is_the_newsvendor_quantile_in_24_of_24_cells():
    n = 0
    for p in PS:
        for L in range(0, 6):
            pos = S.backorder_cell(p, L)["pos"]
            assert pos["base_stock_is_dp"] and pos["S_base_stock"] == pos["S_dp"] == pos["S_newsvendor"], (p, L)
            assert abs(pos["g_base_stock"] / pos["g"] - 1) < 1e-9
            n += 1
    assert n == 24


@pytest.mark.parametrize("L", [0, 1, 2, 3, 4, 5])
def test_c4_live_base_stock_equals_dp_for_p9(L):
    mdp, ipv = A.position_dp(3.0, 1.0, 9.0, L, 13, -30, 45, 16)
    g, pol, _, _ = mdp.rvi(tol=1e-11)
    s_news = A.newsvendor_level(L, 0.9, A.poisson_pmf(3.0, 120))
    g_bs, _ = A.evaluate(mdp, np.clip(s_news - ipv, 0, 13).astype(int), s0=30)
    assert g_bs == pytest.approx(g, abs=1e-9)
    _, pi = A.evaluate(mdp, pol, s0=30)
    reach = pi > 1e-9
    assert (pol[reach] == np.clip(s_news - ipv[reach], 0, 13)).all()


# --- C5 bis C8: verlorene Nachfrage, 20 Zellen -----------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("p", PS)
def test_lost_table_matches_the_plan_values(p):
    plan, rows = PLAN[p], _rows(p)
    for i, r in enumerate(rows):
        assert r["L"] == i + 1 and r["states"] == STATES[i]
        assert round(r["g_dp"], 3) == plan["g"][i], (p, r["L"])
        assert round(r["bs_gap"], 2) == pytest.approx(plan["bs"][i], abs=0.0051), (p, r["L"])
        assert round(r["cap_gap"], 2) == pytest.approx(plan["cap"][i], abs=0.0051), (p, r["L"])
        assert round(r["fpos_gap"], 2) == pytest.approx(plan["fpos"][i], abs=0.0051), (p, r["L"])
        assert round(r["const_gap"], 1) == pytest.approx(plan["const"][i], abs=0.051), (p, r["L"])
        assert r["const_r"] == pytest.approx(plan["r"])
        assert (r["strict"], r["groups"]) == plan["pos"][i], (p, r["L"])


def test_c6_spans_and_means_over_the_20_cells():
    rows = [r for p in PS for r in _rows(p)]
    assert len(rows) == 20
    for key, lo, hi, mean in (("bs_gap", 0.42, 11.14, 4.20), ("cap_gap", 0.06, 2.35, 0.74), ("fpos_gap", 0.00, 0.67, 0.18)):
        vals = [r[key] for r in rows]
        assert round(min(vals), 2) == pytest.approx(lo, abs=0.0051) and round(max(vals), 2) == pytest.approx(hi, abs=0.0051), key
        assert round(float(np.mean(vals)), 2) == pytest.approx(mean, abs=0.0051), key


def test_c7_trends_base_stock_rises_with_l_and_falls_with_p_capped_is_not_monotone():
    for p in PS:
        bs = [r["bs_gap"] for r in _rows(p)]
        assert all(a < b for a, b in zip(bs, bs[1:])), p                                   # 4 Reihen über L
    for L in LS:
        bs = [ev.lost_row(p, L)["bs_gap"] for p in PS]
        assert all(a > b for a, b in zip(bs, bs[1:])), L                                   # 5 Reihen über p
    cap9 = [r["cap_gap"] for r in _rows(9)]
    assert not all(a <= b for a, b in zip(cap9, cap9[1:]))                                  # p = 9: 0,10 / 0,69 / 1,63 / 0,82 / 0,36
    monotone = [all(a <= b for a, b in zip(*[[r["fpos_gap"] for r in _rows(p)][:-1], [r["fpos_gap"] for r in _rows(p)][1:]])) for p in PS]
    assert monotone == [True, False, True, True]                                            # drei der vier p-Reihen steigen mit L, p = 9 fällt bei L = 5


def test_c8_constant_order_gap_falls_with_l_and_rises_with_p():
    for p in PS:
        g = [r["const_gap"] for r in _rows(p)]
        assert all(a > b for a, b in zip(g, g[1:])), p
    for L in LS:
        g = [ev.lost_row(p, L)["const_gap"] for p in PS]
        assert all(a < b for a, b in zip(g, g[1:])), L
    assert min(r["const_gap"] for p in PS for r in _rows(p)) > 5.0 and max(r["const_gap"] for p in PS for r in _rows(p)) < 131.0     # +5,2 bis +130,1 %


def test_c8_live_best_real_constant_quantity_for_p9():
    best = {j / 20: A.const_order_cost(3.0, j / 20, 9.0)[0] for j in (51, 52, 53)}
    assert min(best, key=best.get) == 2.6
    assert best[2.6] == pytest.approx(S.const_cell(9)["g"], abs=1e-9) and round(best[2.6], 4) == 6.2980


# --- C9: Zählweise ------------------------------------------------------------------------------------------------------------------------------------


def test_c9_strict_count_equals_simple_count_in_all_20_cells_and_all_three_thresholds():
    for p in PS:
        for L in LS:
            c = S.lost_cell(p, L)
            assert all(g["strict"] == g["naive"] for g in c["groups"].values()), (p, L)
            assert c["groups_tol1e6"]["strict"] == c["groups"]["1e-09"]["strict"], (p, L)


def test_c9_all_positions_uniform_only_at_lead_time_one():
    for p in PS:
        c1 = S.lost_cell(p, 1)
        assert all(g["strict"] == g["groups"] for g in c1["groups"].values()), p
        for L in range(2, 6):
            c = S.lost_cell(p, L)
            assert all(g["strict"] < g["groups"] for g in c["groups"].values()), (p, L)      # 16 Zellen mit L >= 2, alle drei Schwellen


def test_c9_count_depends_on_the_threshold_p9_l3():
    g = S.lost_cell(9, 3)["groups"]
    assert (g["1e-06"]["strict"], g["1e-06"]["groups"]) == (4, 12)
    assert (g["1e-09"]["strict"], g["1e-09"]["groups"]) == (5, 14)
    assert (g["1e-12"]["strict"], g["1e-12"]["groups"]) == (7, 16)


def test_c9_time_in_positions_without_a_common_action_p9():
    mass = [S.lost_cell(9, L)["groups"]["1e-09"]["mass_bad"] for L in range(2, 6)]
    assert min(mass) == pytest.approx(0.47, abs=0.005) and max(mass) == pytest.approx(0.88, abs=0.005)      # „47 bis 88 %“


def test_c9_forced_loss_p9_and_all_states_count():
    forced = [round(S.lost_cell(9, L)["groups"]["1e-09"]["forced_loss"] / S.lost_cell(9, L)["g_dp"] * 100, 2) for L in range(2, 6)]
    assert forced == [0.02, 0.26, 0.32, 0.28]                              # Schätzung (Verteilung der DP): Q-Abstand der besten gemeinsamen Aktion, in % der DP-Kosten
    worst = [S.lost_cell(9, L)["groups"]["1e-09"]["worst_group_loss"] for L in range(2, 6)]
    assert round(min(worst), 2) == 0.06 and round(max(worst), 2) == 0.16
    alle = [(S.lost_cell(9, L)["groups_all"]["strict"], S.lost_cell(9, L)["groups_all"]["groups"]) for L in range(2, 6)]
    assert alle == [(25, 34), (30, 42), (34, 50), (41, 60)]                # alle Zustände unterhalb der Bestandsgrenze, auch unerreichbare


def _forced_policy_cost_pct(p: int, L: int) -> float:
    """Kosten der erzwungenen Politik in % der DP-Kosten, exakt ausgewertet: je Position die beste gemeinsame Aktion (kleinster mit der Aufenthaltsmasse
    der DP gewichteter Q-Abstand über die erreichbaren Zustände der Position, ε = 1e-9); Positionen ohne erreichbare Masse nehmen die Aktion der nächsten."""
    XM = C.XM_LOST_L5 if L == 5 else C.XM_LOST
    m = A.LostModel(A.LostSettings(p=float(p), L=L, Q=C.Q_LOST, XM=XM))
    mdp = m.build()
    g, pol, h, _ = mdp.rvi(tol=1e-10)
    _, pi = A.evaluate(mdp, pol)
    q, v, _ = A.near_optimal_sets(mdp, h, 1e-8)
    reach = pi > 1e-9
    ips = np.unique(m.IP[reach])
    f = np.zeros(int(m.IP.max()) + 1, dtype=int)
    for ip in range(len(f)):
        near_ip = ips[np.abs(ips - ip).argmin()]
        sel = reach & (m.IP == near_ip)
        w = pi[sel]
        f[ip] = int(((w[:, None] * (q[sel] - v[sel][:, None])).sum(axis=0) / w.sum()).argmin())
    g_forced, _ = A.evaluate(mdp, m.pol_position(f))
    return 100.0 * (g_forced - g) / g


def test_c9_forced_policy_exact_cost_p9():
    # „exakt ausgewertet 0,015 / 0,25 / 0,39 / 0,28 %“ (README): die erzwungene Politik wird wirklich gerechnet; die gespeicherten Werte der Tests oben sind eine
    # Schätzung erster Ordnung (Q-Abstand mit der Verteilung der DP gewichtet) und liegen bei L = 4 um rund ein Fünftel zu niedrig (0,32 gegen 0,39 %)
    exact = [_forced_policy_cost_pct(9, L) for L in range(2, 6)]
    assert exact == pytest.approx([0.015, 0.250, 0.388, 0.280], abs=6e-4)
    stored = [S.lost_cell(9, L)["groups"]["1e-09"]["forced_loss"] / S.lost_cell(9, L)["g_dp"] * 100 for L in range(2, 6)]
    assert exact[2] > 1.15 * stored[2]


def test_c9_live_map_lost_l2_p9():
    mp = ev.action_map(C.MODE_LOST, 9)
    assert (mp["strict"], mp["groups"], mp["states"], mp["reachable"]) == (7, 13, 243, 60)
    assert len(mp["mixed"]) == 6 and mp["g"] == pytest.approx(S.lost_cell(9, 2)["g_dp"], abs=1e-9)


# --- C10: beste Funktion der Position als obere Schranke -----------------------------------------------------------------------------------------


def test_c10_degenerate_start_stays_stuck_on_the_mini_instance():
    m = A.LostModel(A.LostSettings(mean=1.5, p=9.0, L=2, Q=2, XM=7))
    mdp = m.build()
    g, _, _, _ = mdp.rvi(tol=1e-12)
    ips = list(range(int(m.IP.max()) + 1))
    g2, _, _ = A.best_position_function(m, np.full(len(ips), 2), ips)
    assert 100 * (g2 / g - 1) == pytest.approx(14.6, abs=0.1)              # „alles 2“ bleibt bei +14,6 % hängen (Poisson 1,5, L = 2, p = 9, Q = 2)


def test_c10_the_three_starts_of_the_search_end_at_the_same_value_in_the_stored_p9_cells():
    for L in range(1, 6):
        pf = S.lost_cell(9, L)["position_fn"]
        assert pf["g_start_capped"] == pytest.approx(pf["g_start_projection"], abs=1e-9) == pytest.approx(pf["g"], abs=1e-9), L


# --- C11: Randmasse und Grenzen -----------------------------------------------------------------------------------------------------------------


def test_c11_boundary_mass_is_below_1e_minus_4_everywhere():
    for p in PS:
        for L in LS:
            c = S.lost_cell(p, L)
            assert c["edge_stock"] < 1e-4 and c["edge_order"] < 1e-4, (p, L)
            assert c["Q"] == 8 and c["XM"] == (28 if L == 5 else 26)
        for L in range(0, 6):
            b = S.backorder_cell(p, L)
            assert b["pos"]["edge_order"] < (1e-4 if not (p == 9 and L == 4) else 1e-2), (p, L)
            assert b["pos"]["edge_position"] < 1e-4
    for p in PS:
        for L in range(0, 4):
            assert S.backorder_cell(p, L)["pipe"]["edge_order"] < 1e-4 and S.backorder_cell(p, L)["pipe"]["edge_stock"] < 1e-4


def test_c11_order_limit_nine_costs_a_little_more_than_thirteen_at_l4_p9():
    c = S.backorder_cell(9, 4)
    assert c["pipe"]["edge_order"] == pytest.approx(3.8e-3, abs=0.05e-3)
    assert round(c["pos"]["g"], 4) == 7.1237 and round(c["pos13"]["g"], 4) == 7.1230
    assert S.backorder_cell(9, 3)["pos"]["edge_order"] == pytest.approx(1.6e-5, abs=0.05e-5)           # Bestellgrenze 13: 1,6e-5


# --- C12: Literaturprobe --------------------------------------------------------------------------------------------------------------------------------


def test_c12_literature_agreement_counts_and_mean_gaps():
    rows = ev.literature_rows()
    assert len(rows) == 16
    assert ev.agreement(rows, "opt", "lit_opt")[:2] == (16, 16) and ev.agreement(rows, "opt", "lit_opt")[2] == pytest.approx(0.0, abs=1e-9)
    n, eq, worst = ev.agreement(rows, "bs", "lit_bs")
    assert (n, eq) == (16, 15) and worst == pytest.approx(0.01, abs=1e-9)
    n, eq, worst = ev.agreement(rows, "cap", "lit_cap")
    assert (n, eq) == (16, 11) and worst == pytest.approx(0.01, abs=1e-9)
    assert round(float(np.mean([r["bs_gap"] for r in rows])), 2) == 3.69 and round(float(np.mean([r["cap_gap"] for r in rows])), 2) == 0.66
    assert S.zipkin_cell(9, 4)["states"] == 90077


def test_c12_constant_order_row_of_the_literature_is_not_reproduced():
    """Offener Punkt: eigene ganzzahlige konstante Menge q = 4 gibt 5,27 / 10,27 / 20,27 / 40,27 (L = 1), die Tabelle nennt bei p = 19, 39 andere Werte (15,78; 18,21)."""
    own = [round(S.zipkin_cell(p, 1)["const_q4"]["g"], 2) for p in PS]
    assert own == [5.27, 10.27, 20.27, 40.27]
    assert (own[2], own[3]) != (15.78, 18.21)


# --- C17: Live-Nachrechnung gleich Vorrechnung ----------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("L", [1, 2])
def test_c17_live_check_equals_the_stored_cell(L):
    out = ev.live_lost_check(9, L, 35)
    c = S.lost_cell(9, L)
    assert out["g_dp"] == pytest.approx(c["g_dp"], abs=1e-8)
    assert out["base_stock"]["S"] == c["base_stock"]["S"] and out["base_stock"]["g"] == pytest.approx(c["base_stock"]["g"], abs=1e-8)
    assert out["capped"]["S"] == c["capped"]["S"] and out["capped"]["cap"] == c["capped"]["cap"] and out["capped"]["g"] == pytest.approx(c["capped"]["g"], abs=1e-8)
    assert ev.verdict_sim(out["sims"])[0] == "success"


def test_gap_helper_ignores_rounding_residue():
    assert ev.gap_pct(1.0 + 1e-13, 1.0) == 0.0 and ev.gap_pct(1.01, 1.0) == pytest.approx(1.0)
