"""Lieferzeit: reicht die Bestandsposition als Zustand? - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Stück 3 der Reihe „Bestandspolitiken“: Bestand plus Bestelltes (die Bestandsposition) als Zustand der Bestandssteuerung, gemessen gegen die exakte
Rückwärtsrechnung, bei Rückstand und bei verlorener Nachfrage. Die Messreihe liegt vorgerechnet in lzp_data.json (scripts/precompute.py).

Lauffähig mit: streamlit run app.py
"""

import streamlit as st

import lzp_constants as C
import lzp_evaluation as ev
import lzp_texts as T
from lzp_layout import dunkles_design, kopf_css
from lzp_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from lzp_visualization import (
    build_action_map,
    build_const_bars,
    build_gap_bars,
    build_hand_chart,
    build_position_curve,
    build_state_counts,
    build_uniform_bars,
)
import lzp_scenario as S

st.set_page_config(page_title="Lieferzeit und Bestandsposition – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _hand():
    return ev.hand_example()


@st.cache_data(show_spinner=False)
def _map(mode, p):
    return ev.action_map(mode, p)


@st.cache_data(show_spinner=False)
def _live_lost(p, L, seed):
    return ev.live_lost_check(p, L, seed)


@st.cache_data(show_spinner=False)
def _live_pipe(p, L):
    return ev.live_pipe_check(p, L)


def _table(rows):
    st.dataframe(rows, hide_index=True, width="stretch")


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in lzp_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("📦 Lieferzeit: reicht die Bestandsposition als Zustand?")
st.markdown(T.INTRO_MARKDOWN)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/reicht-die-bestandszahl-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Wenn Ware erst später ankommt, muss man beim Bestellen wissen, was im Regal liegt und was schon unterwegs ist. Bequem ist es, beides zu einer Zahl zusammenzuzählen, der **Bestandsposition**. Die Demo prüft, ob diese Zahl genügt. Warten Kunden auf die Nachlieferung (**Rückstand**), ergibt sie in den verglichenen Fällen dieselben Kosten wie die Rechnung mit allen Einzelheiten. Gehen Kunden ohne Ware weg (**verlorene Nachfrage**) und dauert die Lieferung länger als eine Periode, hing die beste Bestellmenge in den gerechneten Fällen auch daran, wie sich die Zahl auf Regal und Unterwegs verteilt. Der Verlust durch die eine Zahl blieb in den gerechneten Fällen klein. Mehr kostete die einfache Regel, auf eine feste Zahl aufzufüllen. Alles gilt für ein Rechenmodell mit erfundenen Kosten.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/reicht-die-bestandszahl-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert die Bestandsposition", expanded=True):
    st.markdown(T.HOW_MARKDOWN)

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Modell und Zelle**")
    mode = st.radio("Fehlmenge", C.MODES, format_func=lambda m: C.MODE_LABELS[m], key="mode_radio",
                    help="Verlorene Nachfrage: nicht gelieferte Stücke verfallen. Rückstand: sie werden nachgeliefert, der Nettobestand wird negativ. Wirkt auf die Tabs Zustand und Regeln und auf die Kernfrage.")
    L = st.slider("Lieferzeit L (Perioden)", *bounds("L_slider"), key="L_slider",
                  help="Eine Bestellung der Periode t kommt zu Beginn der Periode t + L an.")
    p = st.select_slider("Strafe p je fehlendem Stück (h = 1)", options=C.P_VALUES, key="p_select",
                         help="Kritisches Verhältnis p / (h + p): 0,80 bei p = 4, 0,90 bei p = 9, 0,95 bei p = 19, 0,975 bei p = 39. Das Mittel der Nachfrage ist fest 3.")
    st.markdown("**Zählweise und Simulation**")
    eps_exp = st.select_slider("Schwelle ε der erreichbaren Zustände", options=C.EPS_EXPONENTS, format_func=lambda e: f"1e-{e}", key="eps_select",
                               help="Ein Zustand zählt als erreichbar, wenn die optimale Politik ihn im Dauerbetrieb mit einem Anteil der Zeit über ε besucht. ε ändert die Zahl der Positionen und damit den Anteil einheitlicher Positionen.")
    seed = st.number_input("Zufalls-Seed des Simulationsvergleichs", *bounds("seed_input"), key="seed_input", step=1)
    st.button("🎲 Neuen Zufalls-Seed ziehen", width="stretch", on_click=randomize_seed)

sync_query_params({"mode_radio": mode, "L_slider": int(L), "p_select": int(p), "eps_select": int(eps_exp), "seed_input": int(seed)})

L, p, eps_exp, seed = int(L), int(p), int(eps_exp), int(seed)
cfg = ev.Settings(mode, L, p, eps_exp, seed)

# --- Ergebnis --------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
if mode == C.MODE_LOST:
    row = ev.lost_row(p, L, eps_exp)
    cell = S.lost_cell(p, L)
    st.caption(f"Verlorene Nachfrage, Mittel 3, h = 1, p = {p}, L = {L}, Bestellgrenze Q = {cell['Q']}, Bestandsgrenze {cell['XM']}: vorgerechnet (scripts/precompute.py), "
               f"{ev.fmt_int(row['states'])} Zustände, davon {ev.fmt_int(row['reachable'])} erreichbar.")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Exakte DP (Kosten je Periode)", ev.fmt(row["g_dp"], 3), delta="Referenz", delta_color="off")
    m2.metric(f"Auf S = {row['bs_S']} auffüllen", ev.fmt(cell["base_stock"]["g"], 3), delta=f"{ev.fmt_signed(row['bs_gap'])} % gegen DP", delta_color="inverse")
    m3.metric(f"Capped (S = {row['cap_S']}, Kappe {row['cap_cap']})", ev.fmt(cell["capped"]["g"], 3), delta=f"{ev.fmt_signed(row['cap_gap'])} % gegen DP", delta_color="inverse")
    m4.metric("Beste Funktion der Position", ev.fmt(cell["position_fn"]["g"], 3), delta=f"{ev.fmt_signed(row['fpos_gap'])} % gegen DP", delta_color="inverse")
    st.plotly_chart(build_position_curve(cell, cell["Q"]), width="stretch", key="main_curve")
    st.caption("Bestellmenge über der Bestandsposition. Punkte: was die exakte DP in den erreichbaren Zuständen bestellt; mehrere Punkte über einer Position heißen, dass die DP dort je nach "
               "Aufteilung auf Bestand und Pipeline verschieden bestellt. Linien: die drei Regeln, die nur die Position kennen. Die Regel „beste Funktion der Position“ ist eine "
               "lokale Suche und damit eine obere Schranke des Verlusts.")
    st.markdown("## ❓ Kernfrage: Reicht die Bestandsposition als Zustand?")
    kind, text = ev.verdict_core_lost(row, eps_exp)
else:
    brow = ev.backorder_row(p, L, eps_exp)
    pipe = brow["pipe"]
    st.caption(f"Rückstand, Mittel 3, h = 1, p = {p}, L = {L}, Bestellgrenze Q = {brow['Q']}: Ergebnis vorgerechnet (scripts/precompute.py); im Tab „Rückstand gegen verloren“ lässt sich die Zelle bis L = 3 live nachrechnen.")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Position-DP (Kosten je Periode)", ev.fmt(brow["g_pos"], 3), delta="Referenz", delta_color="off")
    m2.metric(f"Auf S = {brow['S_bs']} auffüllen", ev.fmt(brow["g_bs"], 3), delta=f"{ev.fmt_signed(brow['bs_gap'])} % gegen DP", delta_color="inverse")
    m3.metric("Zustände der Position-DP", ev.fmt_int(brow["pos_states"]), delta="Position als eine Zahl", delta_color="off")
    if pipe is not None:
        m4.metric("Zustände der Pipeline-DP", ev.fmt_int(pipe["states"]), delta=f"Kostendifferenz {ev.fmt_sci(pipe['diff'])}", delta_color="off")
    else:
        m4.metric("Zustände der Pipeline-DP", "nicht gerechnet", delta="zu viele Zustände", delta_color="off")
    rows_b = [ev.backorder_row(p, k, eps_exp) for k in range(0, C.L_MAX + 1)]
    st.plotly_chart(build_state_counts(rows_b), width="stretch", key="main_states")
    st.caption("Zahl der Zustände je Lieferzeit bei Rückstand (logarithmische Achse; Grenzen: Q = 13, Nettobestand −20 bis 34, Position −30 bis 45; bei L = 4 nur p = 9 mit Q = 9).")
    st.markdown("## ❓ Kernfrage: Reicht die Bestandsposition als Zustand?")
    kind, text = ev.verdict_core_backorder(brow, eps_exp)
getattr(st, kind)(text)

st.markdown("---")

# --- Experimente -----------------------------------------------------------------------------------------------------------------------------

tab_hand, tab_state, tab_rules, tab_cmp, tab_lit = st.tabs(
    ["📝 Handbeispiel", "🗺️ Zustand", "📏 Regeln", "⚖️ Rückstand gegen verloren", "📚 Literaturprobe"]
)

with tab_hand:
    st.subheader("🔬 Experiment: Zwei Zustände mit derselben Position, verschiedene beste Bestellung")
    st.markdown(T.HAND_MARKDOWN)
    hand = _hand()
    st.markdown("**Kosten einer Periode** $\\varphi(x)$ bei Nettobestand $x$ (Nachfrage 0, 1, 2 mit 1/4, 1/2, 1/4; $h = 1$, $p = 4$):")
    _table([{"Nettobestand x": x, "φ(x) als Bruch": str(v), "φ(x) dezimal": ev.fmt(float(v), 4)} for x, v in hand["phi"].items()])
    st.markdown("**Erwartete Kosten der dritten Periode** je Bestellung $a$ der ersten Periode:")
    rows = []
    for mode_key, label in ((C.MODE_LOST, "verloren"), (C.MODE_BACKORDER, "Rückstand")):
        for name in ("A", "B"):
            e = hand[(mode_key, name)]
            row_h = {"Zustand": f"{name} ({'Bestand 1, gestern 0' if name == 'A' else 'Bestand 0, gestern 1'}), {label}"}
            for a, v in e["values"].items():
                row_h[f"a = {a}"] = f"{v} = {ev.fmt(float(v), 4)}"
            row_h["beste Bestellung"] = e["best"]
            rows.append(row_h)
    _table(rows)
    st.plotly_chart(build_hand_chart(hand), width="stretch", key="hand_chart")
    kind, text = ev.verdict_hand(hand)
    getattr(st, kind)(text)
    st.markdown(
        f"**Probe mit dem Newsvendor-Quantil:** Die Summe dreier Nachfragen ist Binomial(6; 1/2); ihre Summenfunktion ist F(3) = {ev.fmt(hand['cdf3'][3], 4)} unter dem kritischen Verhältnis "
        f"0,8 und F(4) = {ev.fmt(hand['cdf3'][4], 4)} darüber, also S = {hand['newsvendor']}: Position 1 plus Bestellung 3, wie die Rechnung bei Rückstand sie findet."
    )

with tab_state:
    st.subheader("🔬 Experiment: Hängt die beste Bestellmenge nur an der Position?")
    st.markdown(T.STATE_MARKDOWN)
    with st.spinner("Rechne die Karte bei L = 2 (Bruchteile einer Sekunde bis wenige Sekunden) ..."):
        mp = _map(mode, p)
    st.markdown(f"**Karte bei L = 2, {C.MODE_LABELS[mode]}, p = {p}** ({ev.fmt_int(mp['states'])} Zustände, davon {mp['reachable']} erreichbar; live gerechnet, Kosten {ev.fmt(mp['g'], 3)} je Periode):")
    st.plotly_chart(build_action_map(mp), width="stretch", key="action_map")
    st.caption(f"Zahl in jedem Feld: optimale Bestellmenge. Positionen sind die Diagonalen Bestand + Bestelltes = const. Rot gestrichelt: Positionen, auf denen die optimale Aktion nicht einheitlich ist "
               f"({', '.join(str(v) for v in mp['mixed']) if mp['mixed'] else 'keine'}). Einheitlich sind {mp['strict']} von {mp['groups']} erreichbaren Positionen (ε = 1e-9).")
    rows_u = ev.uniform_rows(mode, p, eps_exp)
    st.plotly_chart(build_uniform_bars(rows_u), width="stretch", key="uniform_bars")
    kind, text = ev.verdict_uniform(rows_u, mode, eps_exp, p)
    getattr(st, kind)(text)
    if mode == C.MODE_LOST:
        r_sel = ev.lost_row(p, L, eps_exp)
        if L >= 2:
            st.caption(f"Zelle der Seitenleiste (p = {p}, L = {L}, ε = 1e-{eps_exp}): Auf den Positionen ohne gemeinsame optimale Aktion liegt {ev.fmt(100 * r_sel['mass_bad'], 0)} % der Zeit; "
                       f"zwingt man jede Position auf ihre beste gemeinsame Aktion, kostet das nach einer Schätzung mit der Verteilung der DP {ev.fmt(r_sel['forced_pct'], 2)} % der DP-Kosten "
                       f"(größter Verlust einer Position {ev.fmt(r_sel['worst_group_loss'], 2)} Kosteneinheiten je Periode).")

with tab_rules:
    st.subheader("🔬 Experiment: Was kostet es, nur die Position zu benutzen, und welche Regel zahlt wie viel?")
    st.markdown(T.RULES_MARKDOWN)
    if mode == C.MODE_LOST:
        rr = ev.rules_rows(p, eps_exp)
        st.plotly_chart(build_gap_bars(rr), width="stretch", key="gap_bars")
        st.caption(f"Abstand zur exakten DP in Prozent der DP-Kosten (verlorene Nachfrage, Mittel 3, h = 1, p = {p}, Q = 8; vorgerechnet).")
        st.plotly_chart(build_const_bars(rr), width="stretch", key="const_bars")
        st.caption(f"Beste **reelle** konstante Bestellmenge r = {ev.fmt(rr[0]['const_r'], 2)} je Periode (im ganzzahligen Modell nicht ausführbar, für die Konstante also günstig; unabhängig von L; Raster 1/20, exakt gelöst): eigene Achse, weil der Abstand um Größenordnungen höher liegt.")
        _table([
            {
                "L": r["L"], "Zustände": ev.fmt_int(r["states"]), "DP-Kosten": ev.fmt(r["g_dp"], 3),
                "Base-Stock (S)": f"{ev.fmt_signed(r['bs_gap'])} % ({r['bs_S']})", "Capped (S, Kappe)": f"{ev.fmt_signed(r['cap_gap'])} % ({r['cap_S']}, {r['cap_cap']})",
                "beste f(Position)": f"{ev.fmt_signed(r['fpos_gap'])} %", "konstant": f"{ev.fmt_signed(r['const_gap'], 1)} %",
                "einheitliche Positionen": f"{r['strict']} von {r['groups']}",
            }
            for r in rr
        ])
        kind, text = ev.verdict_rules(rr, p)
        getattr(st, kind)(text)
        st.markdown("**Live nachrechnen und simulieren** (nur L ≤ 3; die Zellen mit L = 4 und L = 5 brauchen Minuten und liegen vorgerechnet vor):")
        run_live = st.button("▶ Zelle live nachrechnen und simulieren", key="live_lost_button", disabled=L > C.LIVE_LOST_L_MAX,
                             help="Rechnet DP, besten Base-Stock und besten Capped Base-Stock der gewählten Zelle neu (wenige Sekunden) und prüft jede Regel gegen eine Simulation mit dem Zufalls-Seed der Seitenleiste.")
        if L > C.LIVE_LOST_L_MAX:
            st.caption("Bei L ≥ 4 ist die Suche zu teuer für die Live-Rechnung: die Werte oben stammen aus scripts/precompute.py.")
        if run_live:
            with st.spinner("Rechne DP, Suche nach S und Kappe und Simulation (wenige Sekunden) ..."):
                st.session_state["live_lost_result"] = _live_lost(p, L, seed)
        res = st.session_state.get("live_lost_result")
        if res and res["p"] == p and res["L"] == L and res["seed"] == seed and L <= C.LIVE_LOST_L_MAX:
            st.markdown(f"Live: DP {ev.fmt(res['g_dp'], 3)}, Base-Stock S = {res['base_stock']['S']} ({ev.fmt(res['base_stock']['g'], 3)}), Capped S = {res['capped']['S']}, Kappe {res['capped']['cap']} "
                        f"({ev.fmt(res['capped']['g'], 3)}); vorgerechnet: DP {ev.fmt(S.lost_cell(p, L)['g_dp'], 3)}, Base-Stock {ev.fmt(S.lost_cell(p, L)['base_stock']['g'], 3)}, Capped {ev.fmt(S.lost_cell(p, L)['capped']['g'], 3)}.")
            _table([{"Regel": s["name"], "exakt": ev.fmt(s["exact"], 4), "Simulation": ev.fmt(s["sim"], 4), "Standardfehler": ev.fmt(s["se"], 4), "Abweichung (Standardfehler)": ev.fmt(s["z"], 1)} for s in res["sims"]])
            st.caption(f"Simulation: {C.SIM_PATHS} Pfade mit je {C.SIM_T} Perioden nach {C.SIM_BURN} Perioden Einschwingzeit, eigener ganzzahliger Zufallsgenerator (SplitMix64), Zufalls-Seed {seed}.")
            kind, text = ev.verdict_sim(res["sims"])
            getattr(st, kind)(text)
    else:
        rows_b = [ev.backorder_row(p, k, eps_exp) for k in range(0, C.L_MAX + 1)]
        _table([
            {
                "L": r["L"], "Zustände Position": ev.fmt_int(r["pos_states"]), "Kosten Position-DP": ev.fmt(r["g_pos"], 3),
                "Base-Stock gegen DP": f"{ev.fmt_signed(r['bs_gap'], 4)} %", "S der DP": r["S_dp"], "S Base-Stock": r["S_bs"], "S Newsvendor (L + 1 Perioden)": r["S_news"],
                "DP = Base-Stock": "ja" if r["bs_is_dp"] else "nein",
            }
            for r in rows_b
        ])
        st.info(f"Rückstand, p = {p}, Mittel 3, Q = 13: In {sum(r['bs_is_dp'] for r in rows_b)} von {len(rows_b)} Lieferzeiten (L = 0 bis 5) ist die DP-Politik auf allen erreichbaren Positionen die Regel "
                "„auf S auffüllen“, und S ist das Newsvendor-Quantil über L + 1 Perioden. Die Regel verliert hier im Rahmen der Rechengenauigkeit nichts gegen die DP (Grenzen der Rechnung siehe Annahmen); die Frage der Form stellt sich nur bei verlorener Nachfrage.")

with tab_cmp:
    st.subheader("🔬 Experiment: Zustand schrumpft bei Rückstand, Kosten bleiben gleich")
    st.markdown(T.COMPARE_MARKDOWN)
    rows_c = [ev.backorder_row(p, k, eps_exp) for k in range(0, C.L_MAX + 1)]
    st.plotly_chart(build_state_counts(rows_c), width="stretch", key="cmp_states")
    table_c = []
    for r in rows_c:
        lost_c = S.lost_cell(p, r["L"]) if r["L"] >= 1 else None
        table_c.append({
            "L": r["L"],
            "Rückstand: Zustände Pipeline": ev.fmt_int(r["pipe"]["states"]) if r["pipe"] else "nicht gerechnet",
            "Rückstand: Zustände Position": ev.fmt_int(r["pos_states"]),
            "Kosten Position-DP": ev.fmt(r["g_pos"], 4),
            "Kosten Pipeline-DP": ev.fmt(r["pipe"]["g"], 4) if r["pipe"] else "–",
            "Differenz": ev.fmt_sci(r["pipe"]["diff"]) if r["pipe"] else "–",
            "einheitliche Positionen": f"{r['pipe']['strict']} von {r['pipe']['groups']}" if r["pipe"] else "–",
            "verloren: Zustände": ev.fmt_int(lost_c["states"]) if lost_c else "–",
            "verloren: Kosten DP": ev.fmt(lost_c["g_dp"], 4) if lost_c else "–",
        })
    _table(table_c)
    kind, text = ev.verdict_states(rows_c)
    getattr(st, kind)(text)
    st.markdown("**Live nachrechnen** (Pipeline-DP des Rückstands, nur L ≤ 3; L = 3 hat 10.780 Zustände und braucht wenige Sekunden):")
    run_pipe = st.button("▶ Pipeline-DP live nachrechnen", key="live_pipe_button", disabled=L > C.LIVE_PIPE_L_MAX,
                         help="Rechnet für die gewählte Lieferzeit die Position-DP und die volle Pipeline-DP des Rückstands neu und zeigt die Kostendifferenz.")
    if L > C.LIVE_PIPE_L_MAX:
        st.caption("Für L ≥ 4 liegt die Pipeline-DP nicht live vor (bei L = 4 nur p = 9, vorgerechnet mit Q = 9).")
    if run_pipe:
        with st.spinner("Rechne Position-DP und Pipeline-DP (wenige Sekunden) ..."):
            st.session_state["live_pipe_result"] = _live_pipe(p, L)
    res = st.session_state.get("live_pipe_result")
    if res and res["p"] == p and res["L"] == L and L <= C.LIVE_PIPE_L_MAX:
        st.success(f"Live: Position-DP ({ev.fmt_int(res['pos_states'])} Zustände) {ev.fmt(res['g_pos'], 6)}, Pipeline-DP ({ev.fmt_int(res['pipe_states'])} Zustände) {ev.fmt(res['g_pipe'], 6)}; "
                   f"Differenz {ev.fmt_sci(res['diff'])}.")

with tab_lit:
    st.subheader("🔬 Experiment: Stimmt die Rechnung mit Zahlen aus der Literatur überein?")
    st.markdown(T.LIT_MARKDOWN)
    lit_rows = ev.literature_rows()
    _table([
        {
            "p": r["p"], "L": r["L"], "Zustände": ev.fmt_int(r["states"]),
            "Optimum eigen": ev.fmt(r["opt"], 2), "Optimum Literatur": ev.fmt(r["lit_opt"], 2),
            "Base-Stock eigen": ev.fmt(r["bs"], 2), "Base-Stock Literatur": ev.fmt(r["lit_bs"], 2),
            "Capped eigen": ev.fmt(r["cap"], 2), "Capped Literatur": ev.fmt(r["lit_cap"], 2),
            "ausgewählt": "◀" if (r["p"], r["L"]) == (p, L) else "",
        }
        for r in lit_rows
    ])
    kind, text = ev.verdict_literature(lit_rows)
    getattr(st, kind)(text)
    st.caption("Vorgerechnet (scripts/precompute.py, Mittel 5, Bestellgrenze 12, Bestandsgrenze 40). Die Pfeilmarke zeigt die Zelle der Seitenleiste, falls sie im Testbett liegt (L ≤ 4).")

st.markdown("---")

# --- Grenzen ---------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(T.LIMITS_TABLE_MARKDOWN)

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(T.ASSUMPTIONS_MARKDOWN)

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/reicht-die-bestandszahl-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind die Nachfrage $D$ je Periode (Poisson), die Kosten $h$ und $p$, die Lieferzeit $L$ und die Bestellgrenze $Q$. Gesucht ist die Bestellmenge $a$ je Periode, die die mittleren Kosten je Periode am kleinsten macht.

| Symbol | Bedeutung |
|---|---|
| $x$ | Bestand zu Periodenbeginn (bei Rückstand: Nettobestand, kann negativ sein) |
| $q^{(1)}, \dots, q^{(L-1)}$ | Bestellungen unterwegs; $q^{(1)}$ kommt als nächste an |
| $I$ | Bestandsposition: Bestand plus alles Bestellte |
| $a$, $Q$ | Bestellmenge der Periode und ihre Obergrenze |
| $h$, $p$ | Kosten je Rest-Stück bzw. je fehlendem Stück |
| $S$ | Zielzahl der Regel „auf S auffüllen“ |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/reicht-die-bestandszahl-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(T.MATH_MARKDOWN)

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zur Reihe: [Bestandspolitiken: von Base-Stock bis Regelwahl](https://sebastianhanisch.net/konzepte-bestandspolitiken.html)."
)
