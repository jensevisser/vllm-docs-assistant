"""Een functie in een functie: wanneer het object ontstaat, en wie erbij kan.

Hoort bij notes/naslag/python-spiekbriefje.md, sectie "Hoe lang een object leeft, en wie erbij kan".
Draaien: uv run python notes/code/voorbeelden/functie_in_functie.py
"""


def maak_spion():
    """Maakt bij elke aanroep een nieuwe lijst én een nieuwe spion-functie."""
    ontvangen = []

    def spion(opdracht: str) -> str:
        ontvangen.append(opdracht)
        print("   spion heeft nu:", ontvangen)
        return "+1.00003E+01"

    print("1. binnen maak_spion, de def is net uitgevoerd:", spion)
    return spion


def meet(multimeter) -> str:
    """Krijgt de spion als argument: een tweede naam voor hetzelfde object."""
    print("3. binnen meet heet hij multimeter:", multimeter)
    return multimeter("READ?")


# De naam 'spion' bestaat alleen binnen maak_spion.
try:
    print(spion)
except NameError as fout:
    print("0. buiten maak_spion:", fout)

mijn_spion = maak_spion()           # maak_spion is hierna klaar
print("2. buiten, via return:", mijn_spion)
meet(mijn_spion)
meet(mijn_spion)                    # dezelfde lijst groeit door

print()
tweede = maak_spion()               # de def draait opnieuw: nieuw object, nieuwe lijst
tweede("CONF:VOLT:DC 10")
print("hetzelfde object?", tweede is mijn_spion)
