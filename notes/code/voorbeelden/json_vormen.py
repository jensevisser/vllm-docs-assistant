"""JSON is de taal; een JSON-object is één van de zes vormen in die taal.

Draaien: uv run python notes/code/voorbeelden/json_vormen.py
"""

import json

teksten = [
    '{"message": {"content": "hallo"}}',  # object  → dict
    "[1, 2, 3]",  # array   → list
    '"hallo"',  # tekst   → str
    "42",  # getal   → int
    "true",  # waar    → bool
    "null",  # niets   → None
    "dit is geen json",  # geen geldige JSON
]

for tekst in teksten:
    try:
        data = json.loads(tekst)
    except json.JSONDecodeError:
        print(f"{tekst:36} geen geldige JSON")
        continue
    print(f"{tekst:36} geldige JSON → {type(data).__name__:8} object? {isinstance(data, dict)}")
