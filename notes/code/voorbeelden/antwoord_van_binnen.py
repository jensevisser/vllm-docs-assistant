"""Wat zit er in een httpx.Response? Alles, onderdeel voor onderdeel.

Tegenhanger van verzoek_van_binnen.py. Een nep-server geeft het antwoord,
dus Ollama hoeft niet te draaien.

Draaien:  uv run python notes/code/voorbeelden/antwoord_van_binnen.py
"""

import httpx


def nep_ollama(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json={"message": {"content": "hallo"}, "done": True})


with httpx.Client(
    transport=httpx.MockTransport(nep_ollama), base_url="http://nep-ollama"
) as http:
    response = http.post("/api/chat", json={"model": "qwen3.5:4b"})

print("== 1. Wat er terugkomt ==")
print("status_code  :", response.status_code)
print("headers      :", dict(response.headers))
print("content      :", response.content)  # bytes, zoals ze binnenkwamen
print("text         :", response.text)  # dezelfde body als str
print("json()       :", response.json())  # dezelfde body als Python-waarde
print("request      :", response.request)  # het verzoek waar dit het antwoord op is

print("\n== 2. Zelf maken, zoals in een nep-server ==")
for naam, r in [
    ("json={...}   ", httpx.Response(200, json={"a": 1})),
    ("text='hallo' ", httpx.Response(200, text="hallo")),
    ("content=null ", httpx.Response(200, content=b"null")),
    ("json=None    ", httpx.Response(200, json=None)),
]:
    print(naam, "content-type:", r.headers.get("content-type"), "| body:", r.content)

print("\n== 3. Bij een statusfout zit het antwoord in de fout ==")
with httpx.Client(
    transport=httpx.MockTransport(
        lambda request: httpx.Response(404, json={"error": "model 'x' not found"})
    ),
    base_url="http://nep-ollama",
) as http:
    try:
        http.post("/api/chat", json={}).raise_for_status()
    except httpx.HTTPStatusError as e:
        print("e.response.status_code:", e.response.status_code)
        print("e.response.text       :", e.response.text)
