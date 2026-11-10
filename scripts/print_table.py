"""Druckt die Messreihe aus lzp_data.json im Format der README-Tabelle (zum Nachlesen und für tests/test_claims.py).

Aufruf: python scripts/print_table.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import lzp_constants as C  # noqa: E402
import lzp_evaluation as ev  # noqa: E402

if __name__ == "__main__":
    print("p L Zustände DP-Kosten | Base-Stock | Capped | f(Position) | konstant (r) | einheitliche Positionen (eps 1e-9) | Randmasse")
    for p in C.P_VALUES:
        for r in ev.rules_rows(p, 9):
            print(f"{p:>2} {r['L']} {r['states']:>7} {r['g_dp']:.3f} | {r['bs_gap']:+.2f} | {r['cap_gap']:+.2f} | {r['fpos_gap']:+.2f} | {r['const_gap']:+.1f} ({r['const_r']:.2f}) | "
                  f"{r['strict']}/{r['groups']} | {r['edge_stock']:.1e} {r['edge_order']:.1e}")
    print("Rückstand")
    for p in C.P_VALUES:
        for L in range(0, 6):
            r = ev.backorder_row(p, L, 9)
            pipe = r["pipe"]
            print(p, L, r["pos_states"], f"{r['g_pos']:.4f}", r["S_bs"], r["S_dp"], r["S_news"], r["bs_is_dp"], f"{r['bs_gap']:+.5f}",
                  (pipe["states"], f"{pipe['diff']:.1e}", f"{pipe['strict']}/{pipe['groups']}", f"{pipe['edge_order']:.1e}") if pipe else "-")
    print("Literatur")
    for r in ev.literature_rows():
        print(r["p"], r["L"], r["states"], f"{r['opt']:.4f} ({r['lit_opt']})", f"{r['bs']:.4f} ({r['lit_bs']})", f"{r['cap']:.4f} ({r['lit_cap']})")
