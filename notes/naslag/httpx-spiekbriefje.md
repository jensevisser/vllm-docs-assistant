# httpx — spiekbriefje

**httpx maakt van jouw dict een verzoek, laat het onderste laagje (het transport) dat wegbrengen, en geeft het antwoord terug als object. In een test vervang je alleen dat onderste laagje.**
De uitleg staat in les [02f](../02f-httpx-van-dichtbij.md); het voorbeeld in [`../code/voorbeelden/httpx_van_dichtbij.py`](../code/voorbeelden/httpx_van_dichtbij.py).

## De vijf stations

```
① jouw code   dict                    payload = {...}
② Client      httpx.Request           http.post("/api/chat", json=payload)
③ transport   echt: HTTPTransport  ·  test: MockTransport(nep_ollama)
④ Client      httpx.Response
⑤ jouw code   raise_for_status(), .json()  →  dict
```

`post` = `build_request` (②) + `send` (③ en ④).

## De Client

```python
http = httpx.Client(base_url="http://localhost:11434", timeout=120.0)
http.post("/api/chat", json=payload)    # base_url + pad
http.close()                            # wie hem maakt, sluit hem
```

| Instelling | Betekenis |
|---|---|
| `base_url` | wordt vóór elk pad geplakt; in een test een verzonnen naam, maar wel verplicht |
| `timeout` | standaard 5 s; wij 120 s (koude start) |
| `transport` | de onderste laag; alleen meegeven in een test |

## Heen: `httpx.Request`

**Alles wat naar de server gaat (methode, adres, headers, body als bytes), plus `extensions`: de timeout voor het transport, die níet meegaat.**
In een spion-test controleer je `.method`, `.url.path` en `json.loads(.content)`.

| Onderdeel | Voorbeeld | Mee naar de server? |
|---|---|---|
| `request.method` | `POST` | ja |
| `request.url` · `.url.path` · `.url.host` · `.url.port` | `http://localhost:11434/api/chat` · `/api/chat` · `localhost` · `11434` | pad en host:poort wel; `http://` niet |
| `request.headers` | zie hieronder | ja |
| `request.content` | `b'{"model":"qwen3.5:9b",...}'` (bytes; `json.loads` maakt er een dict van) | ja |
| `request.extensions` | `{'timeout': {'connect': 120.0, 'read': 120.0, 'write': 120.0, 'pool': 120.0}}` | nee |

Bekijken zonder versturen: `http.build_request("POST", "/api/chat", json=payload)`. Alles op een rij: [`../code/voorbeelden/verzoek_van_binnen.py`](../code/voorbeelden/verzoek_van_binnen.py).

**De headers** (vijf zet httpx altijd, de laatste twee komen van `json=`):

| Header | Betekent |
|---|---|
| `host` | voor welke server het verzoek bedoeld is |
| `accept: */*` | elk soort antwoord is goed |
| `accept-encoding: gzip, deflate` | het antwoord mag ingepakt terugkomen; httpx pakt het zelf uit |
| `connection: keep-alive` | laat de verbinding na het antwoord openstaan |
| `user-agent` | welk programma er belt (`python-httpx/0.28.1`) |
| `content-length` | hoeveel bytes de body telt |
| `content-type: application/json` | hoe de body gelezen moet worden |

**De timeout** heeft vier delen; één getal geldt voor alle vier.

| Deel | Wachten op | Fout als het te lang duurt |
|---|---|---|
| `connect` | de verbinding maken | `ConnectTimeout` |
| `read` | het antwoord | `ReadTimeout` |
| `write` | het versturen | `WriteTimeout` |
| `pool` | een vrije verbinding binnen de Client | `PoolTimeout` |

**Op de lijn** (echt opgevangen, kleine payload). Eerst een regel met methode, pad en HTTP-versie, dan de headers, een lege regel en de body. Geen `http://`, geen timeout.

```
POST /api/chat HTTP/1.1
Host: localhost:18080
Accept: */*
Accept-Encoding: gzip, deflate
Connection: keep-alive
User-Agent: python-httpx/0.28.1
Content-Length: 22
Content-Type: application/json

{"model":"qwen3.5:4b"}
```

Zelf opvangen, in twee terminals:
1. `socat -u TCP-LISTEN:18080,reuseaddr STDOUT` (luistert en toont wat er binnenkomt)
2. `uv run python -c "import httpx; httpx.post('http://localhost:18080/api/chat', json={'model': 'qwen3.5:4b'}, timeout=3)"`

Terminal 2 eindigt na 3 s met `httpx.ReadTimeout`, want niemand antwoordt.

## Terug: `httpx.Response`

| Onderdeel | Voorbeeld |
|---|---|
| `response.status_code` | `200`, `404` |
| `response.text` | de body als tekst |
| `response.json()` | de body als dict; geen geldige JSON → `ValueError` (van Python, niet van httpx) |
| `response.raise_for_status()` | niets bij 2xx, anders `httpx.HTTPStatusError`. **httpx doet dit niet uit zichzelf** |

## Fouten per station

| Station | Fout | Familie |
|---|---|---|
| ③ geen verbinding | `ConnectError` | `TransportError` |
| ③ te lang wachten | `ConnectTimeout`, `ReadTimeout` (ook `WriteTimeout`, `PoolTimeout`) | `TimeoutException` → `TransportError` |
| ③ verbinding valt weg | `ReadError`, `RemoteProtocolError` | `TransportError` |
| ⑤ statuscode | `HTTPStatusError` | alleen via `raise_for_status()` |
| ⑤ geen JSON | `JSONDecodeError` | `ValueError` |

Alles van station ③ valt onder `httpx.RequestError` (dat is ook `DecodingError`).

Station ③ in een traceback: de regel met `_transports/` en `handle_request`. Echt: `httpx/_transports/default.py`; in een test: `httpx/_transports/mock.py`, met daaronder je eigen nep-server. Zo zag de rode test in [bouwstap 2b, deel 1](../code/tests-llm_client-b1.md#3-kan-hij-rood-worden) eruit.

## `httpx.post` of een eigen Client

**`httpx.post()` is een Client voor één verzoek: maken, posten, weggooien. Wil je iets instellen (adres, wachttijd, transport) of de verbinding hergebruiken, dan maak je de Client zelf.**
Beide sturen hetzelfde POST-verzoek. Vóór de punt staat bij `httpx.post` de module `httpx`; bij `http.post` onze eigen Client, die we `http` noemden (`chat()`, regel 50). `http.post` zit vast aan die Client en gebruikt zijn instellingen.

| | `httpx.post("http://.../api/chat", ...)` | eigen Client: `http.post("/api/chat", ...)` |
|---|---|---|
| Client | elke aanroep een nieuwe | één, van jou |
| adres en wachttijd | elke keer meegeven (anders 5 s) | één keer instellen |
| transport (nep-server) | kan niet: `TypeError` | `transport=...` |
| verbinding | elke keer open en dicht | blijft open (*keep-alive*) |
| tijd per verzoek (gemeten, Ollama lokaal) | 4,3–5,6 ms | 0,9–1,1 ms |
| geschikt voor | één losse aanroep, een snelle proef | alles in `src/`: testen, en herhaald praten met dezelfde server |

`chat()` maakt bij elke aanroep een nieuwe Client; hergebruik krijg je pas als je zelf één Client meegeeft via `client=`. Uitleg en metingen: zijpad [02g](../02g-httpx-post-of-eigen-client.md); voorbeeld: [`../code/voorbeelden/post_of_client.py`](../code/voorbeelden/post_of_client.py).

## Valkuilen

- `data=` in plaats van `json=` → form-tekst in plaats van JSON → Ollama `400`.
- `base_url` vergeten → nep: `ValueError: unknown url type` · echt: `UnsupportedProtocol`.
- `raise_for_status()` vergeten → een 404 komt door tot `.json()` → later een `KeyError`.
- `raise_for_status()` op een met de hand gemaakte Response → `RuntimeError`; laat hem door een Client gaan.
- `httpx.post(..., transport=...)` → `TypeError: post() got an unexpected keyword argument 'transport'`; een transport kan alleen aan een eigen Client.
- `httpx.post("/api/chat", ...)` met alleen een pad → `UnsupportedProtocol`; `httpx.post` kent geen `base_url`.
- `httpx.post` zonder `timeout=` → na 5 s een `ReadTimeout`.
- Een Client nooit gesloten → de verbinding blijft open, zonder melding; zichtbaar met `python -W default` als `ResourceWarning`.
