"""Wat zit er in een httpx.Request? Alles, onderdeel voor onderdeel.

Hoort bij les 02f, stap 2 ("Wat er allemaal in zit").
Er wordt niets verstuurd; Ollama hoeft niet te draaien.

Draaien:  uv run python notes/code/voorbeelden/verzoek_van_binnen.py
"""

import json

import httpx

# Dezelfde payload als chat() maakt (src/llm_client.py), met het kleine model.
payload = {
    "model": "qwen3.5:4b",
    "messages": [{"role": "user", "content": "hallo"}],
    "stream": False,
    "think": False,
    "options": {},
}
http = httpx.Client(base_url="http://localhost:11434", timeout=120.0)
verzoek = http.build_request("POST", "/api/chat", json=payload)

print("method     :", verzoek.method)
print("url        :", verzoek.url)
print("  .scheme  :", verzoek.url.scheme)
print("  .host    :", verzoek.url.host)
print("  .port    :", verzoek.url.port)
print("  .path    :", verzoek.url.path)
print("headers    :")
for naam, waarde in verzoek.headers.items():
    print(f"  {naam:16}: {waarde}")  # :16 = aanvullen tot 16 tekens breed
print("content    :", verzoek.content)
print("  len()    :", len(verzoek.content), "bytes")
print("  als dict :", json.loads(verzoek.content))
print("extensions :", verzoek.extensions)

http.close()
