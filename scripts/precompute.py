"""Erzeugt die vorgerechnete Datei `lzp_data.json` (Messreihe der Demo), die die App für alles liest, was live zu teuer ist.

Aufruf (aus dem Repo-Ordner, mit dem Test-venv; jeder Teil lässt sich einzeln und parallel starten, höchstens zwei Prozesse):

    python scripts/precompute.py run --out DIR --parts lost --ps 4,9          # verlorene Nachfrage, 20 Zellen (p x L), Minuten
    python scripts/precompute.py run --out DIR --parts backorder --ps 4,9,19,39
    python scripts/precompute.py run --out DIR --parts zipkin --ps 4,9,19,39  # Literaturprobe, Mittel 5
    python scripts/precompute.py run --out DIR --parts const                  # beste reelle konstante Bestellmenge
    python scripts/precompute.py assemble --out DIR                           # schreibt lzp_data.json neben app.py

Jede Zelle wird als eigene JSON-Datei in DIR abgelegt (kleine Teile, wiederholbar); `assemble` führt sie zusammen. Die Rechenzeit hängt von
der Last ab (Größenordnung: Zellen mit L = 4 und L = 5 einige Minuten, alle anderen Sekunden); die App nennt keine feste Sekundenzahl.
Die Grenzen sind die der Demo: Bestellmenge je Periode höchstens Q, Bestand höchstens XM (verlorene Nachfrage: Q = 8, XM = 26, bei L = 5 XM = 28;
Rückstand: Q = 13, Nettobestand -20..34, Position -30..45; Zipkin-Testbett: Mittel 5, Q = 12, XM = 40)."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import lzp_algorithm as A  # noqa: E402

P_VALUES = (4, 9, 19, 39)
EPS_LIST = (1e-6, 1e-9, 1e-12)
MEAN = 3.0


def _eps_key(eps: float) -> str:
    return f"{eps:g}"


def lost_cell(p: int, L: int) -> dict:
    """Eine Zelle der Messreihe „verlorene Nachfrage“: exakte DP gegen Base-Stock, Capped Base-Stock und die beste Funktion der Position."""
    Q, XM = 8, (28 if L == 5 else 26)
    t0 = time.time()
    st = A.LostSettings(mean=MEAN, p=float(p), L=L, Q=Q, XM=XM)
    m = A.LostModel(st)
    mdp = m.build()
    g, pol, hrel, it = mdp.rvi(tol=1e-10)
    g_eval, pi = A.evaluate(mdp, pol)
    reach = pi > 1e-9
    Smax = int(m.IP[pi > 1e-12].max()) + 6
    gb, Sb = A.best_base_stock(m, range(0, Smax + 1))
    gc, Sc, capc = A.best_capped(m, range(0, Smax + 1), range(1, Q + 1))
    nip = int(m.IP.max()) + 1
    f_cap = np.minimum(np.clip(Sc - np.arange(nip), 0, Q), capc)
    ips = sorted(int(v) for v in np.unique(m.IP[pi > 1e-12]))
    gf1, f1, nev1 = A.best_position_function(m, f_cap, ips)
    f_dp = f_cap.copy()
    for v in ips:
        sel = (m.IP == v) & (pi > 1e-12)
        f_dp[v] = int(np.bincount(pol[sel], weights=pi[sel], minlength=Q + 1).argmax())
    g_proj, _ = A.evaluate(mdp, m.pol_position(f_dp))
    gf2, f2, nev2 = A.best_position_function(m, f_dp, ips)
    g_f, f_best = (gf1, f1) if gf1 <= gf2 else (gf2, f2)
    qm, v, near = A.near_optimal_sets(mdp, hrel, 1e-8)
    groups = {_eps_key(e): A.position_groups(m.IP, pi, pol, qm, v, near, e) for e in EPS_LIST}
    qm6, v6, near6 = A.near_optimal_sets(mdp, hrel, 1e-6)
    gt = A.position_groups(m.IP, pi, pol, qm6, v6, near6, 1e-9)
    inner = m.x < XM
    ga = A.position_groups(m.IP[inner], np.ones(int(inner.sum())), pol[inner], qm[inner], v[inner], near[inner], 0.5)
    last = max(ips)
    dp_actions: dict[str, dict[str, float]] = {}
    for ipv in ips:
        sel = reach & (m.IP == ipv)
        acts = np.unique(pol[sel])
        if acts.size:
            dp_actions[str(ipv)] = {str(int(a)): float(pi[sel & (pol == a)].sum()) for a in acts}
    return dict(
        p=p, L=L, Q=Q, XM=XM, mean=MEAN, states=int(m.S), reachable=int(reach.sum()), g_dp=g, g_eval=g_eval, rvi_steps=int(it),
        edge_stock=float(pi[m.x >= XM].sum()), edge_order=float(pi[pol == Q].sum()),
        base_stock=dict(g=gb, S=int(Sb)), capped=dict(g=gc, S=int(Sc), cap=int(capc)),
        position_fn=dict(g=g_f, f=[int(a) for a in f_best[:last + 1]], g_start_capped=gf1, g_start_projection=gf2),
        projection_g=g_proj, groups=groups, groups_tol1e6=dict(strict=gt["strict"], groups=gt["groups"]),
        groups_all=dict(groups=ga["groups"], naive=ga["naive"], strict=ga["strict"]),
        dp_actions=dp_actions, seconds=round(time.time() - t0, 1),
    )


def backorder_cell(p: int, L: int, Q: int = 13, pipe: bool = True) -> dict:
    """Eine Zelle „Rückstand“: Position-DP (76 Zustände) gegen Base-Stock und gegen die volle Pipeline-DP (nur wo der Speicher es erlaubt)."""
    t0 = time.time()
    ipmin, ipmax, dmax = -30, 45, 16
    mdp1, ipv = A.position_dp(MEAN, 1.0, float(p), L, Q, ipmin, ipmax, dmax)
    g1, pol1, _, it1 = mdp1.rvi(tol=1e-11)
    pi1 = _stationary_small(mdp1, pol1)
    best = (1e18, -1)
    for s in range(0, 45):
        gg, _ = A.evaluate(mdp1, np.clip(s - ipv, 0, Q).astype(int), s0=int(0 - ipmin))
        if gg < best[0]:
            best = (gg, s)
    gb, Sb = best
    reach1 = pi1 > 1e-9
    tgt = ipv + pol1
    order = pol1 > 0
    s_dp = int(np.bincount(tgt[reach1 & order] - ipmin).argmax() + ipmin) if (reach1 & order).any() else None
    crit = p / (1.0 + p)
    s_news = A.newsvendor_level(L, crit, A.poisson_pmf(MEAN, 120))
    out = dict(
        p=p, L=L, Q=Q, pos=dict(
            states=int(ipv.size), g=g1, rvi_steps=int(it1), g_base_stock=gb, S_base_stock=int(Sb), S_dp=s_dp, S_newsvendor=int(s_news),
            base_stock_is_dp=bool(np.all(pol1[reach1] == np.clip(Sb - ipv[reach1], 0, Q))), edge_position=float(pi1[(ipv <= ipmin + 1) | (ipv >= ipmax - 1)].sum()),
            edge_order=float(pi1[pol1 == Q].sum()), reachable_positions=int(reach1.sum()),
        ),
        pipe=None,
    )
    if pipe:
        st = A.BackorderSettings(mean=MEAN, p=float(p), L=L, Q=Q, dmax=dmax, xmin=-20, xmax=34)
        bm = A.BackorderModel(st)
        mdp = bm.build()
        g, pol, hh, it = mdp.rvi(tol=1e-10)
        s0 = bm.start_state()
        g_eval, pi = A.evaluate(mdp, pol, s0)
        g_bs, _ = A.evaluate(mdp, bm.pol_base_stock(Sb), s0)
        qm, v, near = A.near_optimal_sets(mdp, hh, 1e-8)
        groups = {_eps_key(e): A.position_groups(bm.IP, pi, pol, qm, v, near, e) for e in EPS_LIST}
        inner = (bm.x >= st.xmin + dmax) & (bm.x <= st.xmax - Q)
        ga = A.position_groups(bm.IP[inner], np.ones(int(inner.sum())), pol[inner], qm[inner], v[inner], near[inner], 0.5)
        out["pipe"] = dict(
            states=int(bm.S), g=g, g_eval=g_eval, rvi_steps=int(it), diff_to_position=abs(g - g1), g_base_stock=g_bs,
            edge_stock=float(pi[(bm.x <= st.xmin + 1) | (bm.x >= st.xmax - 1)].sum()), edge_order=float(pi[pol == Q].sum()),
            reachable=int((pi > 1e-9).sum()), groups=groups, groups_all=dict(states=int(inner.sum()), groups=ga["groups"], naive=ga["naive"], strict=ga["strict"]),
        )
    out["seconds"] = round(time.time() - t0, 1)
    return out


def _stationary_small(mdp, pol) -> np.ndarray:
    """Stationäre Verteilung der festen Politik auf der Kette der Position (alle Zustände, träge Kette)."""
    import scipy.sparse as sp
    Pp, _ = mdp.chain(pol)
    PT = ((Pp + sp.identity(mdp.S)) * 0.5).T.tocsr()
    pi = np.full(mdp.S, 1.0 / mdp.S)
    for _ in range(200000):
        pn = PT @ pi
        if np.abs(pn - pi).sum() < 1e-13:
            pi = pn
            break
        pi = pn
    return pi / pi.sum()


def zipkin_cell(p: int, L: int) -> dict:
    """Zipkins Testbett: Poisson-Nachfrage mit Mittel 5, h = 1, verlorene Nachfrage, Q = 12, XM = 40."""
    t0 = time.time()
    Q, XM, mean = 12, 40, 5.0
    m = A.LostModel(A.LostSettings(mean=mean, p=float(p), L=L, Q=Q, XM=XM))
    mdp = m.build()
    g, pol, _, _ = mdp.rvi(tol=1e-10)
    g_eval, pi = A.evaluate(mdp, pol)
    Smax = int(m.IP[pi > 1e-12].max()) + 4
    gb, Sb = A.best_base_stock(m, range(0, Smax + 1))
    gc, Sc, capc = A.best_capped(m, range(max(0, Sb - 1), Sb + 11), range(2, 9))
    gq, pq = A.evaluate(mdp, m.pol_const(4))
    return dict(p=p, L=L, mean=mean, Q=Q, XM=XM, states=int(m.S), reachable=int((pi > 1e-9).sum()), g_dp=g, g_eval=g_eval,
                edge_stock=float(pi[m.x >= XM].sum()), edge_order=float(pi[pol == Q].sum()),
                base_stock=dict(g=gb, S=int(Sb)), capped=dict(g=gc, S=int(Sc), cap=int(capc)),
                const_q4=dict(g=gq, edge_stock=float(pq[m.x >= XM].sum())), seconds=round(time.time() - t0, 1))


def const_part() -> dict:
    res = A.best_const_order(MEAN, [float(p) for p in P_VALUES])
    return {str(int(p)): v for p, v in res.items()}


def run(out: Path, parts: list[str], ps: list[int], ls: list[int] | None) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for part in parts:
        if part == "const":
            if (out / "const.json").exists():
                continue
            (out / "const.json").write_text(json.dumps(const_part()), encoding="utf-8")
            print("const fertig", flush=True)
            continue
        for p in ps:
            if part == "lost":
                for L in (ls or range(1, 6)):
                    if (out / f"lost_p{p}_L{L}.json").exists():
                        continue                      # schon gerechnet: Lauf nach einem Abbruch fortsetzen
                    cell = lost_cell(p, L)
                    (out / f"lost_p{p}_L{L}.json").write_text(json.dumps(cell), encoding="utf-8")
                    print(f"lost p={p} L={L}: g={cell['g_dp']:.5f} {cell['seconds']} s", flush=True)
            elif part == "backorder":
                for L in (ls or range(0, 6)):
                    if (out / f"backorder_p{p}_L{L}.json").exists():
                        continue
                    if L <= 3:
                        cell = backorder_cell(p, L, 13, pipe=True)
                    elif L == 4 and p == 9:
                        cell = backorder_cell(p, L, 9, pipe=True)       # Pipeline mit Q = 9 (55.000 Zustände); Q = 13 wäre zu groß
                        cell13 = backorder_cell(p, L, 13, pipe=False)
                        cell["pos13"] = cell13["pos"]
                    else:
                        cell = backorder_cell(p, L, 13, pipe=False)
                    (out / f"backorder_p{p}_L{L}.json").write_text(json.dumps(cell), encoding="utf-8")
                    print(f"backorder p={p} L={L}: g_pos={cell['pos']['g']:.6f} {cell['seconds']} s", flush=True)
            elif part == "zipkin":
                for L in (ls or range(1, 5)):
                    if (out / f"zipkin_p{p}_L{L}.json").exists():
                        continue
                    cell = zipkin_cell(p, L)
                    (out / f"zipkin_p{p}_L{L}.json").write_text(json.dumps(cell), encoding="utf-8")
                    print(f"zipkin p={p} L={L}: g={cell['g_dp']:.4f} {cell['seconds']} s", flush=True)


def assemble(out: Path) -> None:
    data: dict = dict(
        meta=dict(
            beschreibung="Vorgerechnete Messreihe der Demo lieferzeit-position-demo (scripts/precompute.py). Poisson-Nachfrage Mittel 3 (Zipkin: 5), h = 1, Bestellkosten 0.",
            lost_grenzen="Bestellgrenze Q = 8; Bestandsgrenze XM = 26 (L <= 4), 28 (L = 5)",
            backorder_grenzen="Q = 13, Nettobestand -20..34, Position -30..45, Nachfrage auf 0..16 begrenzt (Rest auf 16)",
            zipkin_grenzen="Mittel 5, Q = 12, XM = 40",
        ),
        lost={}, backorder={}, zipkin={}, const={},
    )
    for f in sorted(out.glob("*.json")):
        stem = f.stem
        cell = json.loads(f.read_text(encoding="utf-8"))
        if stem == "const":
            data["const"] = cell
            continue
        part, ptag, ltag = stem.split("_")
        cell.pop("seconds", None)
        data[part].setdefault(ptag[1:], {})[ltag[1:]] = cell
    target = ROOT / "lzp_data.json"
    target.write_text(json.dumps(data, separators=(",", ":"), sort_keys=True), encoding="utf-8")
    print(f"geschrieben: {target} ({target.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--out", required=True)
    r.add_argument("--parts", default="lost")
    r.add_argument("--ps", default=",".join(str(p) for p in P_VALUES))
    r.add_argument("--ls", default=None)
    a = sub.add_parser("assemble")
    a.add_argument("--out", required=True)
    args = ap.parse_args()
    if args.cmd == "run":
        run(Path(args.out), args.parts.split(","), [int(v) for v in args.ps.split(",")], [int(v) for v in args.ls.split(",")] if args.ls else None)
    else:
        assemble(Path(args.out))
