"""Wat `with` doet: werk achteraf dat altijd gebeurt (bouwstap 2b, deel 1).

Draaien:  uv run python notes/code/voorbeelden/with_opruimen.py
"""

import httpx

print("1. Gewoon einde")
with httpx.Client() as client:
    print("  in het blok, gesloten?", client.is_closed)
print("  na het blok, gesloten?", client.is_closed)

print()
print("2. Een fout in het blok")
try:
    with httpx.Client() as client:
        print("  in het blok, gesloten?", client.is_closed)
        raise RuntimeError("er gaat iets mis in het blok")
        print("  deze regel draait niet")
except RuntimeError as e:
    print("  fout opgevangen:", e)
print("  na de fout, gesloten?", client.is_closed)
