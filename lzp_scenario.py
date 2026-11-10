"""Szenario: die vorgerechnete Messreihe (`lzp_data.json`, erzeugt von scripts/precompute.py) und ihre Zellen.

Was live zu teuer ist (verlorene Nachfrage ab L = 4, die Suchen nach Capped Base-Stock und der besten Funktion der Position, die Pipeline-DP
des Rückstands bei L = 4, das Zipkin-Testbett), liegt als kleine Datei im Repo; die App sagt, was vorgerechnet ist."""

import json
from functools import lru_cache
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent / "lzp_data.json"


@lru_cache(maxsize=1)
def load_data() -> dict:
    return json.loads(DATA_PATH.read_text(encoding="utf-8"))


def lost_cell(p: int, L: int) -> dict:
    return load_data()["lost"][str(int(p))][str(int(L))]


def backorder_cell(p: int, L: int) -> dict:
    return load_data()["backorder"][str(int(p))][str(int(L))]


def zipkin_cell(p: int, L: int) -> dict:
    return load_data()["zipkin"][str(int(p))][str(int(L))]


def const_cell(p: int) -> dict:
    return load_data()["const"][str(int(p))]


def has_backorder_pipe(p: int, L: int) -> bool:
    return backorder_cell(p, L)["pipe"] is not None


# Literaturwerte: Zipkins Testbett (Poisson-Nachfrage, Mittel 5, h = 1, verlorene Nachfrage), Zeilen „Optimal“, „Base-Stock“ und „Capped Base-Stock“
# für L = 1..4 aus van Jaarsveld und Arts, Tabelle 1 (arXiv 2101.07519, Seite 28), am 2026-11-10 mit pdftotext (-layout) aus dem arXiv-PDF gelesen.
# Die Zeilen „Optimal“ sind in allen vier Blöcken eindeutig; der Block p = 39 ist auch für Base-Stock und Capped base-stock eindeutig. Bei p = 4, 9, 19 stehen
# die L = 4-Werte von Myopic, Base-stock und Capped base-stock im Textlayout verschoben und sind aus der Reihenfolge erschlossen (Myopic < Base-stock < ...
# wie bei L <= 3); sie stimmen mit der eigenen Rechnung überein, sind also dort nicht unabhängig bestätigt.
LITERATURE = {
    4: {"opt": [4.04, 4.40, 4.60, 4.73], "bs": [4.16, 4.64, 4.98, 5.20], "cap": [4.06, 4.41, 4.63, 4.80]},
    9: {"opt": [5.44, 6.09, 6.53, 6.84], "bs": [5.55, 6.32, 6.86, 7.27], "cap": [5.48, 6.12, 6.62, 6.91]},
    19: {"opt": [6.68, 7.66, 8.36, 8.89], "bs": [6.73, 7.84, 8.60, 9.23], "cap": [6.69, 7.72, 8.40, 8.95]},
    39: {"opt": [7.84, 9.11, 10.04, 10.79], "bs": [7.86, 9.19, 10.22, 11.06], "cap": [7.84, 9.14, 10.08, 10.88]},
}
