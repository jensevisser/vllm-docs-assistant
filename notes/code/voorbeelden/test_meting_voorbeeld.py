"""Voorbeeld bij les 02d: een testbestand van een paar regels, los van het project.

Draaien:
    uv run pytest notes/code/voorbeelden/test_meting_voorbeeld.py -v
"""


def naar_volt(aflezing: str) -> float:
    """Zet een aflezing als "10.0003 V" om naar een getal in volt."""
    getal, eenheid = aflezing.split()
    if eenheid == "mV":
        return float(getal) / 1000
    return float(getal)


def test_volt_blijft_volt() -> None:
    assert naar_volt("10.0003 V") == 10.0003


def test_millivolt_wordt_volt() -> None:
    assert naar_volt("250 mV") == 0.25


def test_zonder_tolerantiel() -> None:
    """Deze controle is fout, maar pytest draait hem niet: de naam begint niet met test_."""
    assert naar_volt("0 V") == 1.0
