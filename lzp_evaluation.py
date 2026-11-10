"""Kennzahlen, Verdikt-Logik und Live-Rechnungen der Demo.

Alle Verdikte sind reine Funktionen `verdict_*(...) -> (Art, Text)`; die App ruft `getattr(st, Art)(Text)`. Sie bekommen Zeilen (Wörterbücher aus den
Zellen der vorgerechneten Messreihe oder aus Live-Rechnungen), nie Zufalls-Seeds. Zahlen im Text stehen mit deutschem Dezimalkomma."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

import numpy as np

import lzp_algorithm as A
import lzp_constants as C
import lzp_scenario as S

EPS_KEY = {6: "1e-06", 9: "1e-09", 12: "1e-12"}


@dataclass(frozen=True)
class Settings:
    mode: str = C.DEFAULT_MODE
    L: int = C.DEFAULT_L
    p: int = C.DEFAULT_P
    eps_exp: int = C.DEFAULT_EPS_EXP
    seed: int = C.DEFAULT_SEED


# ---------------------------------------------------------------------------------------------------------------------------------
# Formatierung
# ---------------------------------------------------------------------------------------------------------------------------------


def fmt(x: float, nd: int = 2) -> str:
    """Zahl mit deutschem Dezimalkomma."""
    return f"{x:.{nd}f}".replace(".", ",")


def fmt_signed(x: float, nd: int = 2) -> str:
    return f"{x:+.{nd}f}".replace(".", ",")


def fmt_int(n: int) -> str:
    """Ganze Zahl mit Punkt als Tausendertrenner."""
    return f"{int(n):,}".replace(",", ".")


def fmt_sci(x: float) -> str:
    """Wissenschaftliche Schreibweise mit Komma, z. B. 1,3e-10."""
    mant, exp = f"{x:.1e}".split("e")
    return f"{mant.replace('.', ',')}e{int(exp)}"


def gap_pct(g: float, ref: float) -> float:
    """Abstand von g zur Referenz in Prozent der Referenz (Bezug: die exakte DP); ohne Referenzkosten gibt es keinen Abstand."""
    if ref <= 0:
        return 0.0
    value = 100.0 * (g / ref - 1.0)
    return 0.0 if abs(value) < 1e-7 else value      # Rundungsreste der Auswertung (1e-12) sind kein Abstand


# ---------------------------------------------------------------------------------------------------------------------------------
# Zeilen aus der vorgerechneten Messreihe
# ---------------------------------------------------------------------------------------------------------------------------------


def lost_row(p: int, L: int, eps_exp: int = C.DEFAULT_EPS_EXP) -> dict:
    c = S.lost_cell(p, L)
    g = c["g_dp"]
    grp = c["groups"][EPS_KEY[eps_exp]]
    const = S.const_cell(p)
    return dict(
        p=p, L=L, states=c["states"], reachable=c["reachable"], g_dp=g, edge_stock=c["edge_stock"], edge_order=c["edge_order"],
        bs_S=c["base_stock"]["S"], bs_gap=gap_pct(c["base_stock"]["g"], g),
        cap_S=c["capped"]["S"], cap_cap=c["capped"]["cap"], cap_gap=gap_pct(c["capped"]["g"], g),
        fpos_gap=gap_pct(c["position_fn"]["g"], g), proj_gap=gap_pct(c["projection_g"], g),
        const_r=const["r"], const_gap=gap_pct(const["g"], g),
        groups=grp["groups"], strict=grp["strict"], naive=grp["naive"], mass_bad=grp["mass_bad"],
        forced_pct=100.0 * grp["forced_loss"] / g if g > 0 else 0.0, worst_group_loss=grp["worst_group_loss"],
    )


def rules_rows(p: int, eps_exp: int = C.DEFAULT_EPS_EXP) -> list[dict]:
    return [lost_row(p, L, eps_exp) for L in range(C.L_MIN, C.L_MAX + 1)]


def backorder_row(p: int, L: int, eps_exp: int = C.DEFAULT_EPS_EXP) -> dict:
    c = S.backorder_cell(p, L)
    pos, pipe = c["pos"], c["pipe"]
    row = dict(
        p=p, L=L, Q=c["Q"], pos_states=pos["states"], g_pos=pos["g"], S_bs=pos["S_base_stock"], S_dp=pos["S_dp"], S_news=pos["S_newsvendor"],
        g_bs=pos["g_base_stock"], bs_gap=gap_pct(pos["g_base_stock"], pos["g"]), bs_is_dp=pos["base_stock_is_dp"], pipe=None,
    )
    if pipe is not None:
        grp = pipe["groups"][EPS_KEY[eps_exp]]
        row["pipe"] = dict(states=pipe["states"], g=pipe["g"], diff=pipe["diff_to_position"], groups=grp["groups"], strict=grp["strict"],
                           naive=grp["naive"], reachable=pipe["reachable"], edge_order=pipe["edge_order"], edge_stock=pipe["edge_stock"])
    return row


def uniform_rows(mode: str, p: int, eps_exp: int) -> list[dict]:
    """Je Lieferzeit: Zahl der erreichbaren Positionen und wie viele davon eine gemeinsame optimale Aktion haben."""
    if mode == C.MODE_LOST:
        return [dict(L=r["L"], groups=r["groups"], strict=r["strict"]) for r in rules_rows(p, eps_exp)]
    rows = []
    for L in range(0, C.L_MAX + 1):
        row = backorder_row(p, L, eps_exp)
        if row["pipe"] is not None:
            rows.append(dict(L=L, groups=row["pipe"]["groups"], strict=row["pipe"]["strict"]))
    return rows


def literature_rows() -> list[dict]:
    """Zipkin-Testbett (Poisson, Mittel 5): eigene Werte gegen die Tabelle der Literatur, je Zelle (p, L)."""
    rows = []
    for p in C.P_VALUES:
        lit = S.LITERATURE[p]
        for L in C.ZIPKIN_L:
            c = S.zipkin_cell(p, L)
            rows.append(dict(
                p=p, L=L, states=c["states"], opt=c["g_dp"], bs=c["base_stock"]["g"], cap=c["capped"]["g"],
                lit_opt=lit["opt"][L - 1], lit_bs=lit["bs"][L - 1], lit_cap=lit["cap"][L - 1],
                bs_gap=gap_pct(c["base_stock"]["g"], c["g_dp"]), cap_gap=gap_pct(c["capped"]["g"], c["g_dp"]),
            ))
    return rows


def agreement(rows: list[dict], key: str, lit_key: str) -> tuple[int, int, float]:
    """(Zahl der Zellen, in denen der auf zwei Stellen gerundete eigene Wert gleich dem Literaturwert ist, größte Abweichung)."""
    n = len(rows)
    equal = sum(abs(round(r[key], 2) - r[lit_key]) < 0.005 for r in rows)
    worst = max(abs(round(r[key], 2) - r[lit_key]) for r in rows)
    return n, int(equal), float(worst)


# ---------------------------------------------------------------------------------------------------------------------------------
# Live-Rechnungen (klein genug für Streamlit Cloud)
# ---------------------------------------------------------------------------------------------------------------------------------


def hand_example() -> dict:
    """Das Handbeispiel mit exakten Brüchen (siehe lzp_algorithm.three_period_values)."""
    out = {"phi": {x: A.hand_phi(x) for x in range(-1, 5)}}
    for mode in (C.MODE_LOST, C.MODE_BACKORDER):
        for name, (x1, q) in {"A": (1, 0), "B": (0, 1)}.items():
            vals = A.three_period_values(x1, q, mode)
            out[(mode, name)] = dict(values=vals, best=A.best_action(vals), position=x1 + q)
    out["newsvendor"] = A.newsvendor_level_exact(2, Fraction(4, 5), A.HAND_PMF)
    conv = A.convolve_power([float(v) for v in A.HAND_PMF], 3)
    out["cdf3"] = [float(v) for v in np.cumsum(conv)]
    return out


def action_map(mode: str, p: int) -> dict:
    """Karte der optimalen Bestellmenge über (Bestand, Bestelltes) bei Lieferzeit 2, live gerechnet (243 bzw. 770 Zustände).

    Nur erreichbare Zustände (Aufenthaltsmasse > 1e-9 unter der optimalen Politik, Start leer) tragen eine Aktion."""
    if mode == C.MODE_LOST:
        model = A.LostModel(A.LostSettings(p=float(p), L=2, Q=C.Q_LOST, XM=C.XM_LOST))
        mdp = model.build()
        s0 = 0
    else:
        model = A.BackorderModel(A.BackorderSettings(p=float(p), L=2, Q=C.Q_BACKORDER, dmax=C.BACKORDER_DMAX, xmin=C.BACKORDER_X[0], xmax=C.BACKORDER_X[1]))
        mdp = model.build()
        s0 = model.start_state()
    g, pol, h, _ = mdp.rvi(tol=1e-10)
    _, pi = A.evaluate(mdp, pol, s0)
    reach = pi > 1e-9
    qm, v, near = A.near_optimal_sets(mdp, h, 1e-8)
    grp = A.position_groups(model.IP, pi, pol, qm, v, near, 1e-9)
    xs, qs = model.x[reach], model.pipe[0][reach]
    x_values = list(range(int(xs.min()), int(xs.max()) + 1))
    q_values = list(range(int(qs.min()), int(qs.max()) + 1))
    action = [[None] * len(x_values) for _ in q_values]
    mass = [[0.0] * len(x_values) for _ in q_values]
    for i in np.flatnonzero(reach):
        action[int(model.pipe[0][i]) - q_values[0]][int(model.x[i]) - x_values[0]] = int(pol[i])
        mass[int(model.pipe[0][i]) - q_values[0]][int(model.x[i]) - x_values[0]] = float(pi[i])
    uniform, mixed = [], []
    for ipv in np.unique(model.IP[reach]):
        acts = np.unique(pol[reach & (model.IP == ipv)])
        (uniform if len(acts) == 1 else mixed).append(int(ipv))
    return dict(mode=mode, p=p, g=g, x_values=x_values, q_values=q_values, action=action, mass=mass, uniform=uniform, mixed=mixed,
                groups=grp["groups"], strict=grp["strict"], reachable=int(reach.sum()), states=int(model.S))


def live_lost_check(p: int, L: int, seed: int) -> dict:
    """Live-Nachrechnung einer Zelle der verlorenen Nachfrage (nur L <= LIVE_LOST_L_MAX): DP, bester Base-Stock, bester Capped Base-Stock,
    jeweils exakt ausgewertet und per Simulation (Zufalls-Seed `seed`) gegengeprüft."""
    if not 1 <= L <= C.LIVE_LOST_L_MAX:
        raise ValueError("Live nur für L <= 3")
    st = A.LostSettings(p=float(p), L=L, Q=C.Q_LOST, XM=C.XM_LOST)
    m = A.LostModel(st)
    mdp = m.build()
    g, pol, _, _ = mdp.rvi(tol=1e-10)
    g_eval, pi = A.evaluate(mdp, pol)
    smax = int(m.IP[pi > 1e-12].max()) + 6
    gb, sb = A.best_base_stock(m, range(0, smax + 1))
    gc, sc, cap = A.best_capped(m, range(0, smax + 1), range(1, C.Q_LOST + 1))
    rules = {"DP": (pol, g_eval), f"Base-Stock (S = {sb})": (m.pol_base_stock(sb), gb), f"Capped Base-Stock (S = {sc}, Kappe {cap})": (m.pol_capped(sc, cap), gc)}
    sims = []
    for name, (policy, exact) in rules.items():
        mean, se = A.simulate_lost(st, policy, C.SIM_T, C.SIM_PATHS, C.SIM_BURN, seed)
        sims.append(dict(name=name, exact=exact, sim=mean, se=se, z=(mean - exact) / se if se > 0 else 0.0))
    return dict(p=p, L=L, g_dp=g, base_stock=dict(g=gb, S=sb), capped=dict(g=gc, S=sc, cap=cap), sims=sims, seed=seed)


def live_pipe_check(p: int, L: int) -> dict:
    """Live-Nachrechnung beim Rückstand: Position-DP (76 Zustände) gegen volle Pipeline-DP (bis 10.780 Zustände, nur L <= LIVE_PIPE_L_MAX)."""
    if not 0 <= L <= C.LIVE_PIPE_L_MAX:
        raise ValueError("Live nur für L <= 3")
    mdp1, _ = A.position_dp(C.MEAN, C.H, float(p), L, C.Q_BACKORDER, C.BACKORDER_IP[0], C.BACKORDER_IP[1], C.BACKORDER_DMAX)
    g1, _, _, _ = mdp1.rvi(tol=1e-11)
    bm = A.BackorderModel(A.BackorderSettings(p=float(p), L=L, Q=C.Q_BACKORDER, dmax=C.BACKORDER_DMAX, xmin=C.BACKORDER_X[0], xmax=C.BACKORDER_X[1]))
    mdp = bm.build()
    g, _, _, _ = mdp.rvi(tol=1e-10)
    return dict(p=p, L=L, pos_states=int(mdp1.S), pipe_states=int(bm.S), g_pos=g1, g_pipe=g, diff=abs(g - g1))


# ---------------------------------------------------------------------------------------------------------------------------------
# Verdikte (reine Funktionen)
# ---------------------------------------------------------------------------------------------------------------------------------


def verdict_core_lost(row: dict, eps_exp: int = C.DEFAULT_EPS_EXP) -> tuple[str, str]:
    """Kernfrage bei verlorener Nachfrage für die gewählte Zelle (Mittel 3, h = 1, Q = 8, vorgerechnet)."""
    head = f"Verlorene Nachfrage, p = {row['p']}, L = {row['L']}"
    rules = (f"die Regel „auf S auffüllen“ liegt {fmt_signed(row['bs_gap'])} %, Capped Base-Stock {fmt_signed(row['cap_gap'])} % über den Kosten der exakten DP "
             f"({fmt(row['g_dp'], 3)} je Periode)")
    if row["L"] == 1:
        return "success", (f"{head}: Bei Lieferzeit 1 ist die Pipeline leer, die Position ist der ganze Zustand; alle {row['groups']} erreichbaren Positionen haben "
                           f"eine einheitliche Aktion, und die beste Funktion der Position ist die DP selbst. Trotzdem gilt: {rules}. Dieser Abstand liegt an der Form der Regel, nicht am Zustand.")
    if row["strict"] == row["groups"]:
        return "success", (f"{head}: In dieser Zelle haben alle {row['groups']} erreichbaren Positionen (ε = 1e-{eps_exp}) eine gemeinsame optimale Aktion; {rules}.")
    return "info", (f"{head}: Die optimale Bestellmenge hängt nicht nur an der Position: nur {row['strict']} von {row['groups']} erreichbaren Positionen (ε = 1e-{eps_exp}) "
                    f"haben eine gemeinsame optimale Aktion. Dem steht gegenüber: die beste gefundene Funktion der Position liegt "
                    f"{fmt_signed(row['fpos_gap'])} % über der DP (obere Schranke); {rules}.")


def verdict_core_backorder(row: dict, eps_exp: int = C.DEFAULT_EPS_EXP) -> tuple[str, str]:
    """Kernfrage beim Rückstand für die gewählte Zelle (Mittel 3, h = 1, Q = 13)."""
    head = f"Rückstand, p = {row['p']}, L = {row['L']}"
    base = (f"Base-Stock mit S = {row['S_bs']} {'ist' if row['bs_is_dp'] else 'ist nicht'} die DP-Politik auf allen erreichbaren Positionen (Newsvendor-Quantil über "
            f"{row['L'] + 1} Perioden: S = {row['S_news']})")
    pipe = row["pipe"]
    if pipe is None:
        return "info", (f"{head}: Die Position-DP ({fmt_int(row['pos_states'])} Zustände) kostet {fmt(row['g_pos'], 3)} je Periode; {base}. "
                        f"Die volle Pipeline-DP ist für diese Zelle nicht gerechnet (zu viele Zustände), der Vergleich ist hier nicht belegt.")
    if pipe["diff"] <= 1e-8 and pipe["strict"] == pipe["groups"]:
        return "success", (f"{head}: Die Position genügt. Position-DP ({fmt_int(row['pos_states'])} Zustände) und Pipeline-DP ({fmt_int(pipe['states'])} Zustände) liefern dieselben Kosten "
                           f"(Differenz {fmt_sci(pipe['diff'])}), alle {pipe['groups']} erreichbaren Positionen (ε = 1e-{eps_exp}) haben eine einheitliche Aktion; {base}.")
    return "warning", (f"{head}: Position-DP und Pipeline-DP weichen ab (Differenz {fmt_sci(pipe['diff'])}), {pipe['strict']} von {pipe['groups']} erreichbaren Positionen sind einheitlich; "
                       f"Grenzen der Rechnung prüfen.")


def verdict_hand(hand: dict) -> tuple[str, str]:
    """Verdikt des Handbeispiels: zwei Zustände mit derselben Position 1, verschiedene beste Bestellung bei verlorener Nachfrage."""
    a, b = hand[(C.MODE_LOST, "A")], hand[(C.MODE_LOST, "B")]
    ra, rb = hand[(C.MODE_BACKORDER, "A")], hand[(C.MODE_BACKORDER, "B")]
    lost_part = (f"Bei verlorener Nachfrage ist die beste Bestellung in A {a['best']} (erwartete Kosten der dritten Periode {a['values'][a['best']]}) und in B {b['best']} "
                 f"({b['values'][b['best']]})")
    if a["best"] != b["best"] and ra["best"] == rb["best"]:
        return "success", (f"Beide Zustände haben die Position {a['position']}. {lost_part}: gleiche Position, verschiedene Bestellung. "
                           f"Bei Rückstand ist sie in beiden {ra['best']} (Kosten {ra['values'][ra['best']]}).")
    return "warning", f"Das Handbeispiel zeigt hier keinen Unterschied zwischen A und B. {lost_part}; Rückstand: A {ra['best']}, B {rb['best']}."


def verdict_uniform(rows: list[dict], mode: str, eps_exp: int, p: int) -> tuple[str, str]:
    """Verdikt der Zählung „einheitliche Positionen“ je Lieferzeit (rows: L, groups, strict)."""
    detail = ", ".join(f"L = {r['L']}: {r['strict']} von {r['groups']}" for r in rows)
    cond = f"p = {p}, Mittel 3, erreichbare Positionen mit Aufenthaltsmasse über 1e-{eps_exp}"
    if all(r["strict"] == r["groups"] for r in rows):
        return "success", f"{'Rückstand' if mode == C.MODE_BACKORDER else 'Verlorene Nachfrage'}: In jeder Zelle haben alle erreichbaren Positionen eine einheitliche Aktion ({detail}; {cond})."
    deeper = [r for r in rows if r["L"] >= 2]
    lo = min(100.0 * r["strict"] / r["groups"] for r in deeper)
    hi = max(100.0 * r["strict"] / r["groups"] for r in deeper)
    return "info", (f"Verlorene Nachfrage: Bei L = 1 sind alle Positionen einheitlich, ab L = 2 nur {fmt(lo, 0)} bis {fmt(hi, 0)} % ({detail}; {cond}). "
                    "Die Zahl hängt an der Schwelle ε: Sie ändert die Zahl der Positionen und damit den Anteil.")


def verdict_rules(rows: list[dict], p: int) -> tuple[str, str]:
    """Verdikt der Regelvergleiche über L = 1..5 bei festem p (verlorene Nachfrage, Mittel 3, Q = 8)."""
    def span(key):
        vals = [r[key] for r in rows]
        return f"{fmt_signed(min(vals))} bis {fmt_signed(max(vals))} %"

    def rising(key):
        vals = [r[key] for r in rows]
        return all(b >= a for a, b in zip(vals, vals[1:]))

    bs_trend = " und wächst mit L" if rising("bs_gap") else " und wächst nicht in jedem Schritt mit L"
    cap_trend = "wächst nicht monoton mit L" if not rising("cap_gap") else "wächst mit L"
    return "info", (f"Über L = 1 bis {rows[-1]['L']} (p = {p}, verlorene Nachfrage, Mittel 3): „auf S auffüllen“ liegt {span('bs_gap')} über der exakten DP{bs_trend}; "
                    f"Capped Base-Stock {span('cap_gap')} ({cap_trend}); die beste gefundene Funktion der Position {span('fpos_gap')} (obere Schranke); "
                    f"die beste reelle konstante Bestellmenge (r = {fmt(rows[0]['const_r'], 2)}) {span('const_gap')}.")


def verdict_states(rows: list[dict]) -> tuple[str, str]:
    """Verdikt des Vergleichs Position gegen Pipeline beim Rückstand (rows aus backorder_row, nur Zeilen mit Pipeline-DP)."""
    with_pipe = [r for r in rows if r["pipe"] is not None]
    if not with_pipe:
        return "warning", "Für diese Auswahl liegt keine Pipeline-DP vor."
    worst = max(r["pipe"]["diff"] for r in with_pipe)
    big = max(with_pipe, key=lambda r: r["pipe"]["states"])
    ok = worst <= 1e-8
    text = (f"Rückstand, p = {with_pipe[0]['p']}: In {len(with_pipe)} Zellen mit gerechneter Pipeline-DP (L = {with_pipe[0]['L']} bis {with_pipe[-1]['L']}) ist der Kostenunterschied zur Position-DP "
            f"höchstens {fmt_sci(worst)}. Der Zustand schrumpft bei L = {big['L']} von {fmt_int(big['pipe']['states'])} auf {fmt_int(big['pos_states'])} Positionswerte "
            f"(beide Zahlen hängen an den gewählten Grenzen).")
    return ("success" if ok else "warning"), text


def verdict_literature(rows: list[dict]) -> tuple[str, str]:
    """Verdikt der Literaturprobe (Zipkin-Testbett, Poisson Mittel 5, verlorene Nachfrage): Zählung der Übereinstimmungen auf zwei Stellen."""
    n, eq_opt, w_opt = agreement(rows, "opt", "lit_opt")
    _, eq_bs, w_bs = agreement(rows, "bs", "lit_bs")
    _, eq_cap, w_cap = agreement(rows, "cap", "lit_cap")
    kind = "success" if eq_opt == n else "warning"
    return kind, (f"Optimum: {eq_opt} von {n} Zellen auf zwei Stellen gleich der Tabelle (größte Abweichung {fmt(w_opt)}). Base-Stock: {eq_bs} von {n} (größte Abweichung {fmt(w_bs)}), "
                  f"Capped Base-Stock: {eq_cap} von {n} (größte Abweichung {fmt(w_cap)}). Die Abweichungen bei den Heuristiken sind nicht geklärt; die konstante Bestellmenge der Tabelle ist nicht reproduziert.")


def verdict_sim(sims: list[dict]) -> tuple[str, str]:
    """Verdikt des Simulationsvergleichs: |Abweichung| in Standardfehlern für jede Regel."""
    worst = max(abs(s["z"]) for s in sims)
    detail = "; ".join(f"{s['name']}: {fmt(s['z'], 1)} Standardfehler" for s in sims)
    if worst <= C.SIM_Z_LIMIT:
        return "success", f"Simulation und exakte Auswertung stimmen überein (größte Abweichung {fmt(worst, 1)} Standardfehler, Grenze {fmt(C.SIM_Z_LIMIT, 0)}): {detail}."
    return "warning", f"Simulation und exakte Auswertung weichen um mehr als {fmt(C.SIM_Z_LIMIT, 0)} Standardfehler ab: {detail}."


# ---------------------------------------------------------------------------------------------------------------------------------
# README-Tabelle (tests/test_readme.py prüft, dass die README genau diese Tabelle enthält)
# ---------------------------------------------------------------------------------------------------------------------------------


def lost_table_markdown() -> str:
    """Messreihe der verlorenen Nachfrage (20 Zellen) als Markdown-Tabelle; Abstände in Prozent der DP-Kosten, einheitliche Positionen bei ε = 1e-9."""
    lines = ["| p | L | Zustände | DP-Kosten | Base-Stock | Capped | beste f(Position) | konstant (r) | einheitlich |", "|---|---|---|---|---|---|---|---|---|"]
    for p in C.P_VALUES:
        for r in rules_rows(p, 9):
            lines.append(f"| {p} | {r['L']} | {fmt_int(r['states'])} | {fmt(r['g_dp'], 3)} | {fmt_signed(r['bs_gap'])} | {fmt_signed(r['cap_gap'])} | {fmt_signed(r['fpos_gap'])} | "
                         f"{fmt_signed(r['const_gap'], 1)} ({fmt(r['const_r'])}) | {r['strict']} von {r['groups']} |")
    return "\n".join(lines)
