"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets."""

# --- Vehikel: ein Artikel, Poisson-Nachfrage mit Mittel 3, Lagerkosten h = 1 je Stück und Periode, Bestellkosten 0 ---------------------------
MEAN = 3.0
H = 1.0
P_VALUES = (4, 9, 19, 39)                  # Strafe p je fehlendem Stück; kritisches Verhältnis p / (h + p) = 0,80 / 0,90 / 0,95 / 0,975
DEFAULT_P = 9
L_MIN, L_MAX, DEFAULT_L = 1, 5, 2          # Lieferzeit in Perioden (Rückstand zusätzlich L = 0 in der Tabelle)
MODE_LOST, MODE_BACKORDER = "lost", "backorder"
MODES = (MODE_LOST, MODE_BACKORDER)
MODE_LABELS = {MODE_LOST: "Verlorene Nachfrage", MODE_BACKORDER: "Rückstand (Nachlieferung)"}
DEFAULT_MODE = MODE_LOST
EPS_EXPONENTS = (6, 9, 12)                 # Schwelle ε = 1e-6, 1e-9, 1e-12 der Aufenthaltsmasse für „erreichbar“
DEFAULT_EPS_EXP = 9
SEED_MAX, DEFAULT_SEED = 999999, 35        # Zufalls-Seed des Simulationsvergleichs

# --- Grenzen der Rechnung (werden in README und App genannt; Randmasse unter 1e-4) -----------------------------------------------------------
Q_LOST, XM_LOST, XM_LOST_L5 = 8, 26, 28    # verlorene Nachfrage: Bestellmenge höchstens 8, Bestand höchstens 26 (L = 5: 28)
Q_BACKORDER = 13                           # Rückstand: Bestellmenge höchstens 13
Q_BACKORDER_L4 = 9                         # Pipeline-DP bei L = 4 (nur p = 9): Q = 9, weil Q = 13 den Speicher sprengt
BACKORDER_X = (-20, 34)                    # Nettobestand der Pipeline-DP
BACKORDER_IP = (-30, 45)                   # Bestandsposition der Position-DP (76 Werte)
BACKORDER_DMAX = 16                        # Nachfrage der Rückstandsmodelle auf 0..16 begrenzt, Rest der Wahrscheinlichkeit auf 16
ZIPKIN_MEAN, ZIPKIN_Q, ZIPKIN_XM = 5.0, 12, 40
ZIPKIN_L = (1, 2, 3, 4)
LIVE_LOST_L_MAX = 3                        # verlorene Nachfrage: die Live-Nachrechnung der Zelle (DP, Base-Stock, Capped) bis L = 3
LIVE_PIPE_L_MAX = 3                        # Rückstand: Pipeline-DP live bis L = 3 (10.780 Zustände)

# --- Simulationsvergleich ------------------------------------------------------------------------------------------------------------------
SIM_PATHS, SIM_T, SIM_BURN = 2000, 600, 100
SIM_Z_LIMIT = 4.0                          # Abweichung in Standardfehlern, bis zu der „stimmt überein“ gesagt wird

# --- Farben ----------------------------------------------------------------------------------------------------------------------------------
COLOR_DP = "#2F6B65"
COLOR_BS = "#c0504d"
COLOR_CAP = "#e0a030"
COLOR_FPOS = "#4c78a8"
COLOR_CONST = "#8c8c8c"
COLOR_POS = "#4c78a8"
COLOR_PIPE = "#c0504d"

_BASE = {"eps": DEFAULT_EPS_EXP, "seed": DEFAULT_SEED}   # ein Preset setzt auch die Schwelle ε und den Zufalls-Seed zurück
PRESETS = {
    "Verloren, L = 2, p = 9": {"mode": MODE_LOST, "L": 2, "p": 9, **_BASE},
    "Handbeispiel (drei Perioden)": {"mode": MODE_LOST, "L": 2, "p": 4, **_BASE},
    "Rückstand, L = 3, p = 9": {"mode": MODE_BACKORDER, "L": 3, "p": 9, **_BASE},
    "Verloren, L = 4, p = 4": {"mode": MODE_LOST, "L": 4, "p": 4, **_BASE},
    "Zipkin-Testbett p = 9, L = 4 (Mittel 5)": {"mode": MODE_LOST, "L": 4, "p": 9, **_BASE},
}
PRESET_HELP = {
    "Verloren, L = 2, p = 9": "Kleinster Fall, in dem die Pipeline etwas ändert: Lieferzeit 2, verlorene Nachfrage, p = 9 je fehlendem Stück (Mittel 3, h = 1). Der Zustand sind 243 Paare (Bestand, Bestelltes); Tab „Zustand“ zeigt die Karte der optimalen Bestellmenge.",
    "Handbeispiel (drei Perioden)": "Lieferzeit 2 und p = 4 wie im Tab „Handbeispiel“ (dort mit Nachfrage 0 / 1 / 2 und drei Perioden von Hand gerechnet). Die Regler wirken auf die übrigen Tabs.",
    "Rückstand, L = 3, p = 9": "Nachlieferung statt verlorener Nachfrage, Lieferzeit 3, p = 9: hier genügt die Bestandsposition exakt (Tab „Rückstand gegen verloren“).",
    "Verloren, L = 4, p = 4": "Verlorene Nachfrage, Lieferzeit 4, p = 4: die größte Base-Stock-Lücke unter den Zellen mit L <= 4 (Tab „Regeln“). Das Ergebnis liegt vorgerechnet vor, weil die Suche Minuten braucht.",
    "Zipkin-Testbett p = 9, L = 4 (Mittel 5)": "Verlorene Nachfrage, L = 4, p = 9. Der Tab „Literaturprobe“ hebt die Zelle des Testbetts (Poisson mit Mittel 5) hervor und stellt sie den Werten aus der Literatur gegenüber.",
}
