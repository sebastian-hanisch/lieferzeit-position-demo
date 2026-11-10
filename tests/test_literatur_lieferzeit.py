"""Literatur-Referenzwerte (ORACLE-PLAYBOOK §5.1): Zipkins Testbett (Poisson-Nachfrage, Mittel 5, h = 1, verlorene Nachfrage) nach van Jaarsveld und Arts,
Tabelle 1 (arXiv 2101.07519, Seite 28; Werte am 2026-11-10 mit pdftotext aus dem arXiv-PDF gelesen).

Gelesen und hier als Testwerte benutzt: die Zeilen „Optimal“ (alle vier p, L = 1 bis 4) und die Zeile „Base-stock“ bei p = 39, die im Textlayout eindeutig sind.
Die Zeilen Base-stock und Capped base-stock bei p = 4, 9, 19 stehen für L = 4 im Layout verschoben und sind hier keine Testwerte. Die Zeile „COP“ (konstante
Bestellmenge) stimmt bei p = 19 und 39 mit keinem eigenen Rechenweg überein und wird nicht getestet."""

import pytest

import lzp_algorithm as A
import lzp_scenario as S

OPTIMAL = {4: [4.04, 4.40, 4.60, 4.73], 9: [5.44, 6.09, 6.53, 6.84], 19: [6.68, 7.66, 8.36, 8.89], 39: [7.84, 9.11, 10.04, 10.79]}
BASE_STOCK_P39 = [7.86, 9.19, 10.22, 11.06]


def _solve(p, L):
    m = A.LostModel(A.LostSettings(mean=5.0, p=float(p), L=L, Q=12, XM=40))
    mdp = m.build()
    g, pol, _, _ = mdp.rvi(tol=1e-10)
    return m, mdp, g, pol


@pytest.mark.parametrize("p", [4, 9, 19, 39])
def test_optimal_values_for_lead_times_one_to_three_match_the_literature(p):
    for L in (1, 2, 3):
        _, _, g, _ = _solve(p, L)
        assert round(g, 2) == pytest.approx(OPTIMAL[p][L - 1], abs=0.005), (p, L, g)


def test_stored_optimal_values_for_all_sixteen_cells_match_the_literature():
    """Alle 16 Poisson-Zellen einschließlich L = 4 (vorgerechnet mit scripts/precompute.py, bei L = 4 sind es 90.077 Zustände)."""
    for p, vals in OPTIMAL.items():
        for L, lit in enumerate(vals, start=1):
            assert round(S.zipkin_cell(p, L)["g_dp"], 2) == pytest.approx(lit, abs=0.005), (p, L)


def test_base_stock_at_p39_for_lead_times_one_to_three_matches_the_literature():
    for L in (1, 2, 3):
        m, mdp, g, pol = _solve(39, L)
        _, pi = A.evaluate(mdp, pol)
        smax = int(m.IP[pi > 1e-12].max()) + 4
        gb, sb = A.best_base_stock(m, range(0, smax + 1))
        assert round(gb, 2) == pytest.approx(BASE_STOCK_P39[L - 1], abs=0.005), (L, gb, sb)


def test_stored_base_stock_at_p39_for_all_lead_times_matches_the_literature():
    for L, lit in enumerate(BASE_STOCK_P39, start=1):
        assert round(S.zipkin_cell(39, L)["base_stock"]["g"], 2) == pytest.approx(lit, abs=0.005), L


def test_stored_cells_have_no_boundary_mass():
    for p in OPTIMAL:
        for L in range(1, 5):
            c = S.zipkin_cell(p, L)
            assert c["edge_stock"] < 1e-4 and c["edge_order"] < 1e-4, (p, L)
