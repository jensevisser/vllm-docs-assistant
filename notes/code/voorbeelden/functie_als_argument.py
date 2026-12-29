"""Een functie als argument: je geeft geen waarde mee, maar een stukje gedrag.

Hoort bij notes/code/bouwstap__2a-eerste-test.md, sectie 2.
Draaien: uv run python notes/code/voorbeelden/functie_als_argument.py
"""


def meet_reeks(lees_af, aantal: int) -> list[float]:
    """Roep `lees_af` een paar keer aan en geef de metingen terug."""
    metingen = []
    for n in range(aantal):
        metingen.append(lees_af(n))
    return metingen


def nep_multimeter(n: int) -> float:
    """Doet zich voor als een multimeter: geeft altijd dezelfde waarde."""
    return 10.0003


def oplopend(n: int) -> float:
    """Doet zich voor als een driftend instrument: elke meting 0,1 V hoger."""
    return 10.0 + n * 0.1


# Dezelfde meet_reeks, twee verschillende instrumenten.
print(meet_reeks(nep_multimeter, 3))
print(meet_reeks(oplopend, 3))

# Zonder haakjes is het de functie zelf; met haakjes roep je hem aan.
print(nep_multimeter)
print(nep_multimeter(0))

# Een functie is een gewone waarde: je kunt hem in een variabele zetten.
instrument = oplopend
print(instrument(5))
