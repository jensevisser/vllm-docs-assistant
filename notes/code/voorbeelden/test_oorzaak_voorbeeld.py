"""Voorbeeld bij les 02i: de gevangen fout bekijken, en controleren waar hij vandaan kwam.

Draaien:  uv run pytest notes/code/voorbeelden/test_oorzaak_voorbeeld.py -v

De functies die met controleer_ beginnen, draait pytest niet (les 02d, stap 4).
Hernoem ze naar test_... om te zien wat ze doen.
"""

import pytest


class MeetFout(Exception):
    """Fout bij het uitlezen van een instrument."""


def lees(antwoord: str) -> float:
    """Zet het antwoord van een multimeter om naar een getal in volt."""
    try:
        return float(antwoord)
    except ValueError as e:
        raise MeetFout(f"Geen getal: '{antwoord}' (bereik overschreden?)") from e


def lees_zonder_oorzaak(antwoord: str) -> float:
    """Zelfde als lees(), maar gooit de oorzaak weg (from None)."""
    try:
        return float(antwoord)
    except ValueError:
        raise MeetFout(f"Geen getal: '{antwoord}'") from None


def lees_te_breed(antwoord: str) -> float:
    """Zelfde als lees(), maar de except vangt álles en noemt het toch 'geen getal'."""
    try:
        return float(antwoord)
    except Exception as e:
        raise MeetFout(f"Geen getal: '{antwoord}'") from e


# --- Het probleem (sectie 2) en waar het misgaat (sectie 6) --------------------


def test_alleen_de_melding() -> None:
    """Groen. Maar lees_te_breed(None) gaat mis door een TypeError, niet door een getal."""
    with pytest.raises(MeetFout, match="Geen getal"):
        lees_te_breed(None)


def controleer_ook_de_oorzaak() -> None:
    """Rood: de oorzaak verraadt dat er iets anders misging dan de melding zegt."""
    with pytest.raises(MeetFout, match="Geen getal") as excinfo:
        lees_te_breed(None)
    assert isinstance(excinfo.value.__cause__, ValueError)


# --- Stap 1: de gevangen fout bekijken -----------------------------------------


def test_bekijk_de_fout() -> None:
    """Draai met -s om de print-regels te zien."""
    with pytest.raises(MeetFout) as excinfo:
        lees("OVLD")
    print()
    print("excinfo.type            :", excinfo.type)
    print("str(excinfo.value)      :", str(excinfo.value))
    print("excinfo.value.__cause__ :", repr(excinfo.value.__cause__))


# --- Stap 2: de oorzaak vastleggen ---------------------------------------------


def test_oorzaak_is_bewaard() -> None:
    with pytest.raises(MeetFout) as excinfo:
        lees("OVLD")
    assert isinstance(excinfo.value.__cause__, ValueError)


def controleer_oorzaak_kwijt() -> None:
    """Rood: lees_zonder_oorzaak() gooit de oorzaak weg."""
    with pytest.raises(MeetFout) as excinfo:
        lees_zonder_oorzaak("OVLD")
    assert isinstance(excinfo.value.__cause__, ValueError)
