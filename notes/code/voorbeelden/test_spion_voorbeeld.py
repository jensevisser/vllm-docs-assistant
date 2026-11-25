"""Voorbeeld bij les 02e, stap 4: een stub antwoordt, een spion kijkt ook mee.

Draaien:
    uv run pytest notes/code/voorbeelden/test_spion_voorbeeld.py -v

Proef: verander in meet_spanning "DC" in "AC" en draai opnieuw.
De stub-test blijft groen; alleen de spion-test ziet dat er iets mis is.
Zet het daarna terug.
"""

import pytest


def meet_spanning(bereik: int, multimeter) -> float:
    """Stuur één meetopdracht naar de multimeter en maak van het antwoord een getal."""
    opdracht = f"MEAS:VOLT:DC? {bereik}"     # heenweg: wat we versturen
    antwoord = multimeter(opdracht)          # terugweg: wat er terugkomt
    return float(antwoord)


def test_stub_antwoord_wordt_getal() -> None:
    """Stub: de nep-multimeter geeft altijd hetzelfde antwoord, wat je ook vraagt."""

    def nep_multimeter(opdracht: str) -> str:
        return "+1.00003E+01"

    assert meet_spanning(10, nep_multimeter) == pytest.approx(10.0003)


def test_spion_juiste_opdracht() -> None:
    """Spion: dezelfde nep-multimeter, maar hij schrijft ook op wat hij krijgt."""
    ontvangen: list[str] = []

    def nep_multimeter(opdracht: str) -> str:
        ontvangen.append(opdracht)       # meekijken: bewaar wat er binnenkomt
        return "+1.00003E+01"

    meet_spanning(10, nep_multimeter)
    assert ontvangen == ["MEAS:VOLT:DC? 10"]
