"""Wat `with` van binnen doet: een eigen vangnet, zoals pytest.raises (zijpad with-van-binnen).

Draaien:  uv run python notes/code/voorbeelden/with_van_binnen.py
"""


class MeetFout(Exception):
    """Fout van onze multimeter."""


def lees(antwoord):
    """De multimeter uit les 02h: tekst naar volt, of een MeetFout."""
    try:
        return float(antwoord)
    except ValueError as e:
        raise MeetFout(f"Geen getal: '{antwoord}'") from e


class Vangnet:
    """Een mini-pytest.raises: in het blok moet een fout van `soort` vallen."""

    def __init__(self, soort):
        self.soort = soort
        self.gevangen = None

    def __enter__(self):
        print("  [enter] net opgehangen")
        return self  # dit krijgt de naam achter `as`

    def __exit__(self, soort_fout, fout, traceback):
        print(f"  [exit]  blok klaar, fout: {fout!r}")
        if soort_fout is None:
            raise AssertionError(f"DID NOT RAISE {self.soort.__name__}")
        if issubclass(soort_fout, self.soort):
            self.gevangen = fout
            return True  # True: fout afgehandeld, niet doorgeven
        return False  # False: fout gaat gewoon naar boven


print("1. De verwachte fout")
with Vangnet(MeetFout) as net:
    print("  [blok]  lees('OVLD')")
    lees("OVLD")
    print("  [blok]  deze regel draait niet")
print("  na het blok:", repr(net.gevangen))
print("  oorzaak    :", repr(net.gevangen.__cause__))

print()
print("2. Geen fout in het blok")
try:
    with Vangnet(MeetFout):
        print("  [blok]  lees('10.0003')")
        lees("10.0003")
except AssertionError as e:
    print("  daarna:", repr(e))

print()
print("3. Een andere soort fout")
try:
    with Vangnet(MeetFout):
        print("  [blok]  lees(None)")
        lees(None)
except TypeError as e:
    print("  daarna:", repr(e))
