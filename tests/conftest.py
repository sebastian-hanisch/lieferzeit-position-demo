"""Gemeinsame Fixtures: das Handbeispiel (Nachfrage 0 / 1 / 2 mit 1/4, 1/2, 1/4, h = 1, p = 4), an dem jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import lzp_algorithm as A  # noqa: E402


@pytest.fixture(scope="session")
def hand_model():
    """Handinstanz der stationären Rechnung: Lieferzeit 2, Bestand 0..3, Bestellmenge 0..2, 12 Zustände (Bestand, Bestellung von gestern)."""
    m = A.LostModel(A.LostSettings(mean=1.0, h=1.0, p=4.0, L=2, Q=2, XM=3, demand="hand"))
    m.build()
    return m


@pytest.fixture(scope="session")
def lost_p9_l2():
    """Verlorene Nachfrage, Mittel 3, p = 9, L = 2 (243 Zustände) mit gelöster DP."""
    m = A.LostModel(A.LostSettings(p=9.0, L=2))
    mdp = m.build()
    g, pol, h, it = mdp.rvi(tol=1e-10)
    return m, mdp, g, pol, h
