"""httpx.post of een eigen Client: verbindingen, transport en tijd.

Hoort bij les 02g ("httpx.post of een eigen Client").
Ollama moet draaien, maar er wordt geen model in het videogeheugen geladen:
/api/show leest alleen de gegevens van het model.

Draaien:  uv run python notes/code/voorbeelden/post_of_client.py
"""

import logging
import statistics
import sys
import time

import httpx

OLLAMA_URL = "http://localhost:11434"
PAYLOAD = {"model": "qwen3.5:4b"}


# --- Meekijken met de verbindingen ---
# httpcore is de laag onder het echte transport (HTTPTransport). Op DEBUG meldt
# hij elke stap van een verbinding; we laten alleen "open" en "dicht" door.
def alleen_open_en_dicht(record: logging.LogRecord) -> bool:
    return record.getMessage().startswith(("connect_tcp.started", "close.complete"))


logging.basicConfig(stream=sys.stdout, format="      httpcore: %(message)s")
verbindingen = logging.getLogger("httpcore.connection")
verbindingen.setLevel(logging.DEBUG)
verbindingen.addFilter(alleen_open_en_dicht)


# --- 0. Wat staat er vóór de punt? ---
# httpx is de module; http is onze eigen naam voor een Client die we zelf maken.
print("== 0. httpx en http ==")
http = httpx.Client(base_url=OLLAMA_URL)
print(f"   httpx      : {type(httpx)}")
print(f"   http       : {type(http)}")
print(f"   httpx.post : {httpx.post}")
print(f"   http.post  : {http.post}")
http.close()


# --- 1. httpx.post: elke aanroep een nieuwe Client ---
print("\n== 1. httpx.post, drie keer ==")
for i in range(1, 4):
    response = httpx.post(OLLAMA_URL + "/api/show", json=PAYLOAD)
    print(f"   verzoek {i}: {response.status_code}")


# --- 2. Eén eigen Client, drie keer gebruikt ---
print("\n== 2. eigen Client, drie keer ==")
http = httpx.Client(base_url=OLLAMA_URL, timeout=120.0)
for i in range(1, 4):
    response = http.post("/api/show", json=PAYLOAD)
    print(f"   verzoek {i}: {response.status_code}")
print("   http.close():")
http.close()


# --- 3. Een transport meegeven kan alleen aan een Client ---
print("\n== 3. transport meegeven ==")


def nep_ollama(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200)


nep = httpx.MockTransport(nep_ollama)
try:
    httpx.post(OLLAMA_URL + "/api/show", json=PAYLOAD, transport=nep)
except TypeError as e:
    print(f"   httpx.post  : TypeError: {e}")
http = httpx.Client(base_url=OLLAMA_URL, transport=nep)
response = http.post("/api/show", json=PAYLOAD)
print(f"   httpx.Client: {response.status_code} (van de nep-server)")
http.close()


# --- 4. Tijd per verzoek ---
verbindingen.setLevel(logging.WARNING)  # meekijken uit, anders 100 regels


def mediaan_ms(functie) -> float:
    """Draai functie 50 keer; geef de middelste tijd in ms (ongevoelig voor uitschieters)."""
    tijden = []
    for _ in range(50):
        start = time.perf_counter()
        functie()
        tijden.append((time.perf_counter() - start) * 1000)
    return statistics.median(tijden)


def met_httpx_post() -> None:
    httpx.post(OLLAMA_URL + "/api/show", json=PAYLOAD)


http = httpx.Client(base_url=OLLAMA_URL)


def met_eigen_client() -> None:
    http.post("/api/show", json=PAYLOAD)


def alleen_client_maken() -> None:
    httpx.Client().close()


def alleen_certificaten_lezen() -> None:
    # Dit doet een nieuwe Client ook, voor het geval je https gebruikt.
    httpx.create_ssl_context()


print("\n== 4. tijd per verzoek, mediaan van 50 ==")
print(f"   httpx.post            : {mediaan_ms(met_httpx_post):5.2f} ms")
print(f"   eigen Client          : {mediaan_ms(met_eigen_client):5.2f} ms")
print(f"   alleen Client maken   : {mediaan_ms(alleen_client_maken):5.2f} ms")
print(f"   daarvan certificaten  : {mediaan_ms(alleen_certificaten_lezen):5.2f} ms")
http.close()
