"""Voorbeeld bij les 02d: wat een assert precies vergelijkt, en tolerantie.

Draaien:
    uv run pytest notes/code/voorbeelden/test_tolerantie_voorbeeld.py -v

De twee functies onderaan draaien niet mee: hun naam begint niet met test_.
Hernoem er één naar test_... en draai opnieuw om de foutmelding van pytest te zien.
"""

import pytest


def som(a: float, b: float) -> float:
    return a + b


def test_som_met_tolerantie() -> None:
    """0,1 + 0,2 is binair niet precies 0,3; approx laat een tolerantie toe."""
    assert som(0.1, 0.2) == pytest.approx(0.3)


def controleer_zonder_tolerantie() -> None:
    """Faalt: == eist exact gelijk, en dat zijn deze floats niet."""
    assert som(0.1, 0.2) == 0.3


def controleer_met_een_fout_erin() -> None:
    """Faalt vóór de assert: je kunt geen float en tekst bij elkaar optellen."""
    assert som(0.1, "0.2") == pytest.approx(0.3)
