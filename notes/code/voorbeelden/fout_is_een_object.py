"""Een fout is een gewoon object (vraag bij les 02i).

Draaien:  uv run python notes/code/voorbeelden/fout_is_een_object.py
"""

import pytest


class MeetFout(Exception):
    """Fout bij het uitlezen van een instrument."""


def lees(antwoord: str) -> float:
    try:
        return float(antwoord)
    except ValueError as e:
        raise MeetFout(f"Geen getal: '{antwoord}'") from e


# 1. Elke keer dat de regel met raise draait, ontstaat een nieuw object.
gevangen = []
for antwoord in ["OVLD", "OVLD", "ERR"]:
    try:
        lees(antwoord)
    except MeetFout as fout:
        gevangen.append(fout)              # zelf een verwijzing bewaren

a, b, c = gevangen
print("1. a:", repr(a))
print("   b:", repr(b))
print("   c:", repr(c))
print("   a is b:", a is b)                # zelfde tekst, toch twee dingen

# 2. De naam uit 'except ... as' bestaat alleen in dat blok.
try:
    lees("OVLD")
except MeetFout as fout:
    print("2. in het blok:", repr(fout))
try:
    print(fout)
except NameError as e:
    print("   na het blok:", e)

# 3. pytest.raises houdt de fout vast, ook na het blok.
with pytest.raises(MeetFout) as excinfo:
    lees("OVLD")
print("3. excinfo.value:          ", repr(excinfo.value))

# 4. Via 'from e' houdt de nieuwe fout de oude vast.
print("4. excinfo.value.__cause__:", repr(excinfo.value.__cause__))
