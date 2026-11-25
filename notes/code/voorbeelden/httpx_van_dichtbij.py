"""Eén verzoek door httpx, station voor station. Ollama hoeft niet te draaien.

Hoort bij les notes/02f-httpx-van-dichtbij.md.
Draaien: uv run python notes/code/voorbeelden/httpx_van_dichtbij.py
"""

import httpx

ANTWOORD_OK = {"message": {"role": "assistant", "content": "hallo"}, "done": True}
ANTWOORD_404 = {"error": "model 'qwen3.5:8b' not found"}   # echte tekst, les 02c


def nep_ollama(request: httpx.Request) -> httpx.Response:
    """De onderste laag in een test: krijgt het verzoek, geeft een antwoord."""
    print("   [transport] kreeg:", request.method, request.url)
    if b"qwen3.5:8b" in request.content:
        return httpx.Response(404, json=ANTWOORD_404)
    return httpx.Response(200, json=ANTWOORD_OK)


client = httpx.Client(
    transport=httpx.MockTransport(nep_ollama),
    base_url="http://nep-ollama",
)
payload = {"model": "qwen3.5:9b", "stream": False}

print("== Station 1-2: van dict naar verzoek (nog niets verstuurd)")
verzoek = client.build_request("POST", "/api/chat", json=payload)
print("type    :", type(verzoek))
print("methode :", verzoek.method)
print("url     :", verzoek.url)
print("header  :", verzoek.headers["content-type"])
print("body    :", verzoek.content)

print()
print("== Station 3: het transport brengt het weg")
antwoord = client.send(verzoek)

print()
print("== Station 4-5: het antwoord terug")
print("type        :", type(antwoord))
print("status_code :", antwoord.status_code)
print("text        :", antwoord.text)
print("json()      :", antwoord.json())

print()
print("== Hetzelfde in één regel: post = verzoek maken + versturen")
antwoord = client.post("/api/chat", json=payload)
print("status_code :", antwoord.status_code)

print()
print("== Een 404 is voor httpx géén fout ...")
fout = client.post("/api/chat", json={"model": "qwen3.5:8b"})
print("status_code :", fout.status_code)
print("json()      :", fout.json())
print("... totdat je erom vraagt:")
try:
    fout.raise_for_status()
except httpx.HTTPStatusError as e:
    print("HTTPStatusError:", str(e).splitlines()[0])

client.close()
