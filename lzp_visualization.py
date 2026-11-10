"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import plotly.graph_objects as go

import lzp_constants as C


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360, legend=True):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="rgba(0,0,0,0)", showlegend=legend)
    if legend:
        fig.update_layout(legend=dict(orientation="h", y=-0.25))
    return lock_axes(fig)


def build_position_curve(cell: dict, Q: int):
    """Bestellmenge über der Bestandsposition: Base-Stock, Capped Base-Stock, beste gefundene Funktion der Position und die optimalen Aktionen
    der exakten DP (Punkte, Größe = Aufenthaltsmasse). Mehrere Punkte über einer Position heißen: die DP bestellt dort je nach Zustand verschieden."""
    f = cell["position_fn"]["f"]
    ips = list(range(len(f)))
    S_bs, S_cap, cap = cell["base_stock"]["S"], cell["capped"]["S"], cell["capped"]["cap"]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=ips, y=[min(max(S_bs - i, 0), Q) for i in ips], mode="lines", line=dict(color=C.COLOR_BS, width=2, shape="hv"),
                             name=f"Base-Stock (S = {S_bs})", hovertemplate="Position %{x}: bestelle %{y}<extra>Base-Stock</extra>"))
    fig.add_trace(go.Scatter(x=ips, y=[min(min(max(S_cap - i, 0), Q), cap) for i in ips], mode="lines", line=dict(color=C.COLOR_CAP, width=2, dash="dash", shape="hv"),
                             name=f"Capped (S = {S_cap}, Kappe {cap})", hovertemplate="Position %{x}: bestelle %{y}<extra>Capped</extra>"))
    fig.add_trace(go.Scatter(x=ips, y=f, mode="lines", line=dict(color=C.COLOR_FPOS, width=2, dash="dot", shape="hv"),
                             name="beste gefundene Funktion der Position", hovertemplate="Position %{x}: bestelle %{y}<extra>f(Position)</extra>"))
    px, py, ps = [], [], []
    for ip, acts in cell["dp_actions"].items():
        for a, mass in acts.items():
            px.append(int(ip))
            py.append(int(a))
            ps.append(mass)
    top = max(ps) if ps else 1.0
    fig.add_trace(go.Scatter(x=px, y=py, mode="markers", name="exakte DP (Größe: Aufenthaltsmasse)",
                             marker=dict(color=C.COLOR_DP, opacity=0.75, size=[6 + 22 * (m / top) ** 0.5 for m in ps], line=dict(width=0)),
                             selected=dict(marker=dict(opacity=0.75)), unselected=dict(marker=dict(opacity=0.75)),
                             hovertemplate="Position %{x}: DP bestellt %{y}<extra>Anteil der Zeit %{customdata:.3f}</extra>", customdata=ps))
    fig.update_xaxes(title_text="Bestandsposition (Bestand plus Bestelltes)")
    fig.update_yaxes(title_text="Bestellmenge", dtick=1, range=[-0.5, Q + 0.5])
    return _base(fig, height=380)


def build_action_map(m: dict):
    """Karte der optimalen Bestellmenge über (Bestand, Bestelltes) bei L = 2. Graue Felder sind unerreichbar. Die Diagonalen x + q = const sind
    die Positionen; Positionen mit mehr als einer optimalen Aktion sind rot gestrichelt."""
    xs, qs = m["x_values"], m["q_values"]
    z = [[(v if v is not None else None) for v in row] for row in m["action"]]
    text = [[("" if v is None else str(v)) for v in row] for row in m["action"]]
    hover = [[("unerreichbar" if m["action"][j][i] is None else f"Bestand {xs[i]}, Bestelltes {qs[j]}, Position {xs[i] + qs[j]}: bestelle {m['action'][j][i]}")
              for i in range(len(xs))] for j in range(len(qs))]
    fig = go.Figure(go.Heatmap(x=xs, y=qs, z=z, text=text, texttemplate="%{text}", colorscale="Viridis", showscale=True, hoverinfo="text",
                               hovertext=hover, xgap=1, ygap=1, colorbar=dict(title="Bestellmenge", thickness=12)))
    mixed = set(m["mixed"])
    for pos in sorted(mixed):
        x0, x1 = max(xs[0], pos - qs[-1]), min(xs[-1], pos - qs[0])
        if x0 > x1:
            continue
        fig.add_trace(go.Scatter(x=[x0 - 0.5, x1 + 0.5], y=[pos - x0 + 0.5, pos - x1 - 0.5], mode="lines", line=dict(color="#d62728", width=1.5, dash="dash"),
                                 hoverinfo="skip", showlegend=False))
    fig.update_xaxes(title_text="Bestand", dtick=1)
    fig.update_yaxes(title_text="Bestellt gestern (kommt morgen an)", dtick=1)
    return _base(fig, height=420, legend=False)


def build_uniform_bars(rows: list[dict]):
    """Anteil der erreichbaren Positionen mit einheitlicher Aktion je Lieferzeit; Beschriftung „k von m“."""
    xs = [f"L = {r['L']}" for r in rows]
    shares = [100.0 * r["strict"] / r["groups"] if r["groups"] else 0.0 for r in rows]
    fig = go.Figure(go.Bar(x=xs, y=shares, marker_color=C.COLOR_FPOS, text=[f"{r['strict']} von {r['groups']}" for r in rows], textposition="outside",
                           hovertemplate="%{x}: %{y:.0f} %<extra></extra>"))
    fig.update_yaxes(title_text="Positionen mit einheitlicher Aktion (%)", range=[0, 118])
    return _base(fig, height=320, legend=False)


def build_gap_bars(rows: list[dict]):
    """Lücke der Regeln gegen die exakte DP (in % der DP-Kosten) über L: Base-Stock, Capped, beste Funktion der Position."""
    xs = [f"L = {r['L']}" for r in rows]
    fig = go.Figure()
    for key, name, color in (("bs_gap", "auf S auffüllen (Base-Stock)", C.COLOR_BS), ("cap_gap", "Capped Base-Stock", C.COLOR_CAP),
                             ("fpos_gap", "beste Funktion der Position", C.COLOR_FPOS)):
        fig.add_trace(go.Bar(x=xs, y=[r[key] for r in rows], name=name, marker_color=color, hovertemplate="%{x}: %{y:+.2f} %<extra>" + name + "</extra>"))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title_text="Abstand zur exakten DP (%)")
    return _base(fig, height=340)


def build_const_bars(rows: list[dict]):
    """Lücke der besten reellen konstanten Bestellmenge (eigene Achse, weil die Werte um Größenordnungen höher liegen)."""
    xs = [f"L = {r['L']}" for r in rows]
    fig = go.Figure(go.Bar(x=xs, y=[r["const_gap"] for r in rows], marker_color=C.COLOR_CONST, text=[f"{r['const_gap']:+.1f}".replace(".", ",") for r in rows],
                           textposition="outside", hovertemplate="%{x}: %{y:+.1f} %<extra></extra>"))
    fig.update_yaxes(title_text="Abstand zur exakten DP (%)", rangemode="tozero")
    return _base(fig, height=280, legend=False)


def build_state_counts(rows: list[dict]):
    """Zahl der Zustände je Lieferzeit: volle Pipeline gegen Position (logarithmische Achse)."""
    pipe_rows = [r for r in rows if r["pipe"] is not None]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=[f"L = {r['L']}" for r in pipe_rows], y=[r["pipe"]["states"] for r in pipe_rows], name="Nettobestand und Pipeline", marker_color=C.COLOR_PIPE,
                         hovertemplate="%{x}: %{y:,} Zustände<extra></extra>"))
    fig.add_trace(go.Bar(x=[f"L = {r['L']}" for r in pipe_rows], y=[r["pos_states"] for r in pipe_rows], name="Bestandsposition", marker_color=C.COLOR_POS,
                         hovertemplate="%{x}: %{y:,} Zustände<extra></extra>"))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title_text="Zahl der Zustände", type="log")
    return _base(fig, height=320)


def build_hand_chart(hand: dict):
    """Erwartete Kosten der dritten Periode über der Bestellung a für die Zustände A und B (verlorene Nachfrage)."""
    fig = go.Figure()
    for name, color in (("A", C.COLOR_BS), ("B", C.COLOR_FPOS)):
        vals = hand[(C.MODE_LOST, name)]["values"]
        label = "A (Bestand 1, gestern 0)" if name == "A" else "B (Bestand 0, gestern 1)"
        fig.add_trace(go.Scatter(x=list(vals), y=[float(v) for v in vals.values()], mode="lines+markers", name=label, line=dict(color=color, width=3),
                                 hovertemplate="Bestellung %{x}: %{y:.4f}<extra>" + label + "</extra>"))
    fig.update_xaxes(title_text="Bestellung a der ersten Periode", dtick=1)
    fig.update_yaxes(title_text="erwartete Kosten (Periode 3)")
    return _base(fig, height=300)
