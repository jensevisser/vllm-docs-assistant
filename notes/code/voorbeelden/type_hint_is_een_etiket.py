"""Python controleert type hints niet: een hint is een etiket, geen keuring.

Draaien: uv run python notes/code/voorbeelden/type_hint_is_een_etiket.py
"""

import json
from dataclasses import dataclass


@dataclass(frozen=True)
class Meting:
    waarde: float
    eenheid: str


def dubbel(x: float) -> float:
    return x * 2


print("1. Het etiket zegt float, maar er gaat tekst in")
print("   dubbel(5.0) =", dubbel(5.0))
print("   dubbel('5') =", repr(dubbel("5")))  # tekst * 2 = de tekst twee keer

print("2. Een dataclass keurt ook niets")
m = Meting(waarde=None, eenheid=["V"])
print("  ", m)

print("3. De fout komt pas waar je de waarde gebruikt")
try:
    dubbel(m.waarde)
except TypeError as e:
    print("   TypeError:", e)

print("4. JSON van buiten: de vorm bepaalt de afzender, niet jouw code")
data = json.loads('[{"message": {"content": "hallo"}}]')
print("   type:", type(data))
try:
    data.get("message")
except AttributeError as e:
    print("   AttributeError:", e)
