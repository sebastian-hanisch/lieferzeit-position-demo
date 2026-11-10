"""Verdikte an von Hand gesetzten Zeilen (DEMO-PLAYBOOK §12): jede Schwelle der Art und jede Zahl im Text steht hier.

Ein Verdikt ist eine reine Funktion (Art, Text) und bekommt Zeilen, nicht Seeds."""

from fractions import Fraction as F

import lzp_evaluation as ev


def _lost_row(**kw):
    row = dict(p=9, L=3, states=2187, reachable=313, g_dp=5.0784, bs_S=15, bs_gap=5.03, cap_S=15, cap_cap=4, cap_gap=1.63, fpos_gap=0.25, proj_gap=0.4,
               const_r=2.6, const_gap=24.0, groups=14, strict=5, naive=5, mass_bad=0.526, forced_pct=0.263, worst_group_loss=0.1127, edge_stock=0.0, edge_order=0.0)
    row.update(kw)
    return row


def test_fmt_helpers_use_german_notation():
    assert ev.fmt(4.7493, 3) == "4,749" and ev.fmt_signed(5.03) == "+5,03" and ev.fmt_signed(-0.5, 1) == "-0,5"
    assert ev.fmt_int(10780) == "10.780" and ev.fmt_int(76) == "76"
    assert ev.fmt_sci(1.39e-11) == "1,4e-11" and ev.fmt_sci(2.36e-9) == "2,4e-9"


def test_core_lost_lead_time_one_is_success_and_names_the_form_gap():
    kind, text = ev.verdict_core_lost(_lost_row(L=1, groups=10, strict=10, bs_gap=1.75, cap_gap=0.10, fpos_gap=0.0))
    assert kind == "success" and "alle 10 erreichbaren Positionen" in text and "+1,75 %" in text and "+0,10 %" in text and "Form der Regel" in text


def test_core_lost_deeper_lead_time_is_info_with_all_numbers():
    kind, text = ev.verdict_core_lost(_lost_row())
    assert kind == "info"
    for part in ("p = 9, L = 3", "nur 5 von 14 erreichbaren Positionen", "ε = 1e-9", "+0,25 % über der DP (obere Schranke)", "+5,03 %", "+1,63 %", "5,078"):
        assert part in text, part


def test_core_lost_all_positions_uniform_beyond_lead_time_one_is_success():
    kind, text = ev.verdict_core_lost(_lost_row(L=2, groups=7, strict=7))
    assert kind == "success" and "alle 7 erreichbaren Positionen" in text


def _back_row(pipe):
    return dict(p=9, L=3, Q=13, pos_states=76, g_pos=6.45065, S_bs=17, S_dp=17, S_news=17, g_bs=6.45065, bs_gap=0.0, bs_is_dp=True, pipe=pipe)


def test_core_backorder_pipeline_equal_is_success():
    pipe = dict(states=10780, g=6.45065, diff=1.39e-11, groups=17, strict=17, naive=17, reachable=2589, edge_order=1.6e-5, edge_stock=8e-12)
    kind, text = ev.verdict_core_backorder(_back_row(pipe))
    assert kind == "success"
    for part in ("Die Position genügt", "76 Zustände", "10.780 Zustände", "1,4e-11", "alle 17 erreichbaren Positionen", "S = 17", "über 4 Perioden"):
        assert part in text, part


def test_core_backorder_difference_above_tolerance_is_warning():
    pipe = dict(states=10780, g=6.5, diff=1e-4, groups=17, strict=12, naive=12, reachable=2589, edge_order=0.0, edge_stock=0.0)
    kind, text = ev.verdict_core_backorder(_back_row(pipe))
    assert kind == "warning" and "12 von 17" in text and "1,0e-4" in text


def test_core_backorder_without_pipeline_says_not_computed():
    kind, text = ev.verdict_core_backorder(_back_row(None))
    assert kind == "info" and "nicht gerechnet" in text and "nicht belegt" in text


def test_hand_verdict_requires_different_lost_actions_and_equal_backorder_actions():
    def entry(best, vals):
        return dict(values=vals, best=best, position=1)
    hand = {("lost", "A"): entry(2, {1: F(79, 64), 2: F(17, 16)}), ("lost", "B"): entry(1, {1: F(19, 16), 2: F(5, 4)}),
            ("backorder", "A"): entry(3, {3: F(13, 8)}), ("backorder", "B"): entry(3, {3: F(13, 8)})}
    kind, text = ev.verdict_hand(hand)
    assert kind == "success" and "Position 1" in text and "in A 2" in text and "17/16" in text and "in B 1" in text and "19/16" in text and "in beiden 3" in text and "13/8" in text
    hand[("lost", "B")] = entry(2, {1: F(79, 64), 2: F(17, 16)})
    assert ev.verdict_hand(hand)[0] == "warning"


def test_uniform_verdict_all_uniform_and_mixed():
    rows = [dict(L=1, groups=10, strict=10), dict(L=2, groups=13, strict=7), dict(L=3, groups=14, strict=5)]
    kind, text = ev.verdict_uniform(rows, "lost", 9, 9)
    assert kind == "info" and "ab L = 2 nur 36 bis 54 %" in text and "L = 2: 7 von 13" in text and "p = 9" in text and "1e-9" in text and "Schwelle" in text
    kind, text = ev.verdict_uniform([dict(L=0, groups=17, strict=17), dict(L=1, groups=17, strict=17)], "backorder", 9, 9)
    assert kind == "success" and text.startswith("Rückstand: In jeder Zelle haben alle")


def test_rules_verdict_reports_spans_and_trend():
    rows = [_lost_row(L=1, bs_gap=1.75, cap_gap=0.10, fpos_gap=0.0, const_gap=48.1), _lost_row(L=2, bs_gap=3.35, cap_gap=0.69, fpos_gap=0.01, const_gap=32.6),
            _lost_row(L=3, bs_gap=5.03, cap_gap=0.5, fpos_gap=0.25, const_gap=24.0)]
    kind, text = ev.verdict_rules(rows, 9)
    assert kind == "info"
    for part in ("L = 1 bis 3", "+1,75 bis +5,03 % über der exakten DP und wächst mit L", "+0,10 bis +0,69 %", "wächst nicht monoton mit L", "+0,00 bis +0,25 %", "r = 2,60", "+24,00 bis +48,10 %"):
        assert part in text, part
    rows[1]["bs_gap"] = 1.0
    assert "wächst nicht in jedem Schritt mit L" in ev.verdict_rules(rows, 9)[1]


def test_states_verdict_threshold_is_inclusive_at_1e_minus_8():
    def row(L, diff):
        return dict(p=9, L=L, pos_states=76, pipe=dict(states=55 * 14 ** (L - 1) if L else 55, diff=diff))
    kind, text = ev.verdict_states([row(2, 1e-12), row(3, 1e-8)])
    assert kind == "success" and "höchstens 1,0e-8" in text and "von 10.780 auf 76" in text and "2 Zellen" in text
    assert ev.verdict_states([row(2, 1e-12), row(3, 2e-8)])[0] == "warning"
    assert ev.verdict_states([dict(p=9, L=5, pos_states=76, pipe=None)])[0] == "warning"


def test_literature_verdict_counts_cells():
    rows = [dict(opt=5.4382, lit_opt=5.44, bs=5.5475, lit_bs=5.55, cap=5.4812, lit_cap=5.48),
            dict(opt=6.0936, lit_opt=6.09, bs=6.3159, lit_bs=6.32, cap=6.1191, lit_cap=6.13)]
    kind, text = ev.verdict_literature(rows)
    assert kind == "success"
    assert "Optimum: 2 von 2" in text and "Base-Stock: 2 von 2" in text and "Capped Base-Stock: 1 von 2 (größte Abweichung 0,01)" in text
    rows[0]["lit_opt"] = 5.5
    kind, text = ev.verdict_literature(rows)
    assert kind == "warning" and "Optimum: 1 von 2" in text


def test_sim_verdict_threshold_is_inclusive_at_four_standard_errors():
    sims = [dict(name="DP", z=1.4), dict(name="Base-Stock", z=-4.0)]
    kind, text = ev.verdict_sim(sims)
    assert kind == "success" and "4,0 Standardfehler" in text and "DP: 1,4 Standardfehler" in text
    assert ev.verdict_sim([dict(name="DP", z=4.1)])[0] == "warning"
