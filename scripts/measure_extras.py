"""Zusatzmessungen der README (nicht im Test, weil zu langsam): Aufzählung aller Positionsfunktionen und großer Simulationsvergleich.

Aufruf (aus dem Repo-Ordner): python scripts/measure_extras.py enum    # alle 3^10 = 59.049 Funktionen der Position, Poisson-Mittel 1,5, L = 2, p = 9, Q = 2 (Minuten)
                               python scripts/measure_extras.py sim     # Simulation gegen exakte Auswertung, 9 Fälle (p = 9, L = 1 bis 3; DP, Base-Stock, Capped)

Die Ausgabe wird in der README als „Messung dieser README, nicht im Test“ zitiert."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import lzp_algorithm as A  # noqa: E402


def run_enum() -> None:
    m = A.LostModel(A.LostSettings(mean=1.5, p=9.0, L=2, Q=2, XM=7))
    mdp = m.build()
    g, _, _, _ = mdp.rvi(tol=1e-12)
    ips = list(range(int(m.IP.max()) + 1))
    best_g, best_f = A.all_position_functions(m, ips, (0, 1, 2))
    print(f"Poisson 1,5, p = 9, L = 2, Q = 2, XM = 7: {m.S} Zustände, {len(ips)} Positionen, {3 ** len(ips)} Funktionen der Position")
    print(f"  Minimum der Aufzählung {best_g:.10f}, DP {g:.10f}, Abstand {100 * (best_g / g - 1):+.4f} %")
    for name, f0 in (("alles 0", np.zeros(len(ips), dtype=int)), ("alles 2", np.full(len(ips), 2))):
        gd, _, nev = A.best_position_function(m, f0, ips)
        print(f"  Koordinatenabstieg ab {name}: {gd:.10f} (Differenz zum Minimum {gd - best_g:+.2e}, {nev} Auswertungen)")


def run_sim() -> None:
    print("Simulation gegen exakte Auswertung: Poisson-Mittel 3, h = 1, p = 9, Q = 8, XM = 26; 4 Zufalls-Seeds x 4000 Pfade x 3000 Perioden nach 200 Perioden Einschwingzeit")
    worst = 0.0
    for L in (1, 2, 3):
        st = A.LostSettings(p=9.0, L=L)
        m = A.LostModel(st)
        mdp = m.build()
        g, pol, _, _ = mdp.rvi(tol=1e-10)
        gb, sb = A.best_base_stock(m, range(0, 30))
        gc, sc, cap = A.best_capped(m, range(0, 30), range(1, 9))
        for name, policy in (("DP", pol), (f"Base-Stock S={sb}", m.pol_base_stock(sb)), (f"Capped S={sc} Kappe {cap}", m.pol_capped(sc, cap))):
            exact, _ = A.evaluate(mdp, policy)
            means, ses = [], []
            for seed in range(4):
                mean, se = A.simulate_lost(st, policy, 3000, 4000, 200, seed)
                means.append(mean)
                ses.append(se)
            se_all = float(np.sqrt(np.sum(np.square(ses))) / 4)
            z = (np.mean(means) - exact) / se_all
            worst = max(worst, abs(z))
            print(f"L={L} {name:24s} exakt {exact:.5f} | Simulation {np.mean(means):.5f} (Standardfehler {se_all:.5f}) | Abweichung {z:+.2f} Standardfehler", flush=True)
    print(f"größte Abweichung: {worst:.2f} Standardfehler")


if __name__ == "__main__":
    {"enum": run_enum, "sim": run_sim}[sys.argv[1]]()
