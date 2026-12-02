"""Voorbeeld bij les 02h: testen dát er een fout komt.

Het vervolg, de gevangen fout en zijn oorzaak, staat in test_oorzaak_voorbeeld.py (les 02i).

Draaien:  uv run pytest notes/code/voorbeelden/test_fout_verwacht_voorbeeld.py -v

De functies die met controleer_ beginnen, draait pytest niet (les 02d, stap 4).
Hernoem ze naar test_... om te zien wat ze doen.
"""

import re

import pytest


class MeetFout(Exception):
    """Fout bij het uitlezen van een instrument."""


def lees(antwoord: str) -> float:
    """Zet het antwoord van een multimeter om naar een getal in volt."""
    try:
        return float(antwoord)
    except ValueError as e:
        raise MeetFout(f"Geen getal: '{antwoord}' (bereik overschreden?)") from e


# --- Het probleem (sectie 2): zonder pytest.raises ----------------------------


def controleer_naief() -> None:
    """Rood, terwijl lees() precies doet wat we willen: de fout stopt de test."""
    waarde = lees("OVLD")
    assert waarde is None


def test_met_try() -> None:
    """Groen. Maar ook groen als lees() géén fout geeft: zie de volgende."""
    try:
        lees("OVLD")
    except MeetFout:
        pass


def test_met_try_zonder_fout() -> None:
    """Groen, terwijl er geen fout kwam. Deze test kan nooit rood worden."""
    try:
        lees("+1.00003E+01")
    except MeetFout:
        pass


# --- Stap 1: een verwachte fout ------------------------------------------------


def test_ovld_geeft_meetfout() -> None:
    with pytest.raises(MeetFout):
        lees("OVLD")


def controleer_geen_fout() -> None:
    """Rood: er komt geen fout, want dit is een gewoon getal."""
    with pytest.raises(MeetFout):
        lees("+1.00003E+01")


def controleer_andere_fout() -> None:
    """Rood: er komt wel een fout, maar een andere soort dan verwacht."""
    with pytest.raises(ZeroDivisionError):
        lees("OVLD")


# --- Stap 2: welke melding -----------------------------------------------------


def test_melding_met_stukje() -> None:
    with pytest.raises(MeetFout, match="Geen getal"):
        lees("OVLD")


def controleer_melding_letterlijk() -> None:
    """Rood: ( ) en ? hebben in een zoekpatroon een eigen betekenis."""
    with pytest.raises(MeetFout, match="Geen getal: 'OVLD' (bereik overschreden?)"):
        lees("OVLD")


def test_melding_letterlijk_met_escape() -> None:
    melding = "Geen getal: 'OVLD' (bereik overschreden?)"
    with pytest.raises(MeetFout, match=re.escape(melding)):
        lees("OVLD")


# --- Sectie 6: groen om de verkeerde reden -------------------------------------


def test_te_breed() -> None:
    """Groen, maar lees(None) geeft een TypeError, geen MeetFout."""
    with pytest.raises(Exception):
        lees(None)


def test_assert_na_de_fout() -> None:
    """Groen, maar de assert draait nooit: na de fout stopt het blok."""
    with pytest.raises(MeetFout):
        lees("OVLD")
        assert False, "deze regel wordt nooit bereikt"
