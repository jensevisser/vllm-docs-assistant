# httpx — spiekbriefje

**httpx maakt van jouw dict een verzoek, laat het onderste laagje (het transport) dat wegbrengen, en geeft het antwoord terug als object. In een test vervang je alleen dat onderste laagje.**
De uitleg staat in les [02f](../02f-httpx-van-dichtbij.md); het voorbeeld in [`../code/voorbeelden/httpx_van_dichtbij.py`](../code/voorbeelden/httpx_van_dichtbij.py).

**Inhoud**
- [De vijf stations](#de-vijf-stations)
- [De Client](#de-client)
- [Heen: `httpx.Request`](#heen-httpxrequest)
- [Terug: `httpx.Response`](#terug-httpxresponse)
- [Fouten per station](#fouten-per-station)
- [De stamboom van httpx-fouten](#de-stamboom-van-httpx-fouten)
- [`httpx.post` of een eigen Client](#httpxpost-of-een-eigen-client)
- [Valkuilen](#valkuilen)

## De vijf stations

```
① jouw code   dict                    payload = {...}
② Client      httpx.Request           http.post("/api/chat", json=payload)
③ transport   echt: HTTPTransport  ·  test: MockTransport(nep_ollama)
④ Client      httpx.Response
⑤ jouw code   raise_for_status(), .json()  →  dict (als er een object komt)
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

**Minimaal:** de methode en de url. **Optioneel:** de rest, zoals `json=` en `headers=`. Wij maken hem niet zelf: dat doet `http.post(...)`, en die vult de standaardheaders en de timeout in.

| Onderdeel | Voorbeeld | Mee naar de server? |
|---|---|---|
| `request.method`: de opdracht aan de server | `GET` (geef me wat op dit adres staat) · `POST` (verwerk wat ik meestuur); op allebei komt een Response terug | ja |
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

Meeluisteren met de echte Ollama: `socat -v TCP-LISTEN:18080,bind=127.0.0.1,reuseaddr,fork TCP:localhost:11434`, en geef `chat()` dan `base_url='http://localhost:18080'`. Je ziet verzoek (`>`) en antwoord (`<`) langskomen. Stoppen met Ctrl+C. Uitleg: [zijpad `socat`, stap 4](../code/zijpad__socat.md#stap-4--ertussen-zitten).

## Terug: `httpx.Response`

**Alles wat de server terugstuurt (statuscode, headers, body), plus het verzoek waar het een antwoord op is. De body lees je op drie manieren: als bytes, als tekst of als Python-waarde.**

**Minimaal:** de statuscode. **Optioneel:** de rest, zoals `json=`, `text=`, `content=` en `headers=`. Zonder body is `.content` leeg (`b''`) en geeft `.json()` een `JSONDecodeError`.
`chat()` vraagt meer dan httpx: een JSON-object met daarin `message.content`. Het kleinste antwoord dat hij goedkeurt: `httpx.Response(200, json={"message": {"content": "hallo"}})`.

| Onderdeel | Voorbeeld (nep-server) |
|---|---|
| `response.status_code` | `200`, `404` |
| `response.headers` | `{'content-length': '43', 'content-type': 'application/json'}` |
| `response.content` | `b'{"message":{"content":"hallo"},"done":true}'` (bytes, zoals ze binnenkwamen) |
| `response.text` | dezelfde body als tekst (`str`) |
| `response.json()` | dezelfde body als Python-waarde: een dict bij een object, een list bij een array, enzovoort; geen geldige JSON → `ValueError` (van Python, niet van httpx) |
| `response.request` | `<Request('POST', 'http://nep-ollama/api/chat')>`: het verzoek waar dit het antwoord op is |
| `response.raise_for_status()` | niets bij 2xx, anders `httpx.HTTPStatusError`. **httpx doet dit niet uit zichzelf** |

**Bij een statusfout** zit het antwoord in de fout: `e.response.status_code` en `e.response.text`. Zo maakt `chat()` de melding van schakel 3.

**Zelf maken**, zoals in een nep-server:

| Je schrijft | `content-type` | body |
|---|---|---|
| `httpx.Response(200)` | geen | `b''` |
| `httpx.Response(200, json={"a": 1})` | `application/json` | `b'{"a":1}'` |
| `httpx.Response(200, text="hallo")` | `text/plain; charset=utf-8` | `b'hallo'` |
| `httpx.Response(200, content=b"null")` | geen | `b'null'` |
| `httpx.Response(200, json=None)` | geen | `b''`: géén JSON `null`, maar een lege body |

`.request` en `raise_for_status()` werken pas als de Response door een Client is gegaan. Op een met de hand gemaakte Response geven ze een `RuntimeError`.
Alles op een rij: [`../code/voorbeelden/antwoord_van_binnen.py`](../code/voorbeelden/antwoord_van_binnen.py).

**JSON of JSON-object:** JSON is de taal, een object `{ }` is één van de zes vormen. Geldige JSON kan dus ook een array, tekst, getal, `true`/`false` of `null` zijn; controleer met `isinstance(data, dict)` als je een object nodig hebt. *Zie: [`../code/voorbeelden/json_vormen.py`](../code/voorbeelden/json_vormen.py) · bouwstap [2b, deel 3, sectie 2](../code/bouwstap__2b-3-antwoord-keuren.md#2-het-probleem-twee-gaten-in-schakel-5).*

## Fouten per station

| Station | Fout | Familie |
|---|---|---|
| ③ geen verbinding | `ConnectError` | `TransportError` |
| ③ te lang wachten | `ConnectTimeout`, `ReadTimeout` (ook `WriteTimeout`, `PoolTimeout`) | `TimeoutException` → `TransportError` |
| ③ verbinding valt weg | `ReadError`, `RemoteProtocolError` | `TransportError` |
| ⑤ statuscode | `HTTPStatusError` | alleen via `raise_for_status()` |
| ⑤ geen JSON | `JSONDecodeError` | `ValueError` |

Alles van station ③ valt onder `httpx.RequestError` (dat is ook `DecodingError`).

Station ③ in een traceback: de regel met `_transports/` en `handle_request`. Echt: `httpx/_transports/default.py`; in een test: `httpx/_transports/mock.py`, met daaronder je eigen nep-server. Zo zag de rode test in [bouwstap 2b, deel 1](../code/bouwstap__2b-1-geen-verbinding.md#3-kan-hij-rood-worden) eruit.

## De stamboom van httpx-fouten

**Een `except` vangt de soort die erachter staat, plus alles wat er in de boom onder hangt. Hoe hoger je gaat zitten, hoe meer je vangt.** "Eigen except" betekent: in `chat()`.

```
HTTPError
 ├─ RequestError                 ← het vangnet in chat(): deze, en alles eronder
 │   ├─ TransportError
 │   │   ├─ TimeoutException     ← eigen except
 │   │   │   ├─ ConnectTimeout       verbinden duurt te lang
 │   │   │   ├─ ReadTimeout          het antwoord blijft uit
 │   │   │   ├─ WriteTimeout         versturen duurt te lang
 │   │   │   └─ PoolTimeout          geen vrije verbinding in de Client
 │   │   ├─ NetworkError
 │   │   │   ├─ ConnectError     ← eigen except: niemand luistert, of naam onbekend
 │   │   │   ├─ ReadError            lijn hard verbroken tijdens het lezen
 │   │   │   ├─ WriteError           idem, tijdens het versturen
 │   │   │   └─ CloseError           idem, tijdens het sluiten
 │   │   ├─ ProtocolError
 │   │   │   ├─ RemoteProtocolError  de server hing te vroeg op, of sprak geen goede HTTP
 │   │   │   └─ LocalProtocolError   wijzelf spraken geen goede HTTP
 │   │   ├─ ProxyError               een proxy ertussen weigert
 │   │   └─ UnsupportedProtocol      http:// vergeten
 │   ├─ DecodingError                de body is niet uit te pakken (kapotte gzip)
 │   └─ TooManyRedirects             steeds doorverwezen
 └─ HTTPStatusError              ← eigen except: statuscode 4xx of 5xx
```

**Valt hierbuiten:** `InvalidURL` (bijv. poort `abc`) hangt direct onder `Exception`, dus het vangnet mist hem. Geen geldige JSON is ook geen httpx-fout, maar een `ValueError` van Python.

De boom komt uit httpx 0.28.1 zelf. De weg omhoog van één soort: `httpx.ReadError.__mro__`. Officieel: [httpx, *Exceptions*](https://www.python-httpx.org/exceptions/).
*Zie: bouwstap [2b, deel 4, sectie 4](../code/bouwstap__2b-4-vangnet.md#4-de-reparatie-een-vangnet) · de stamboom van Python: [Python fouten](python-fouten-spiekbriefje.md#de-soorten-die-je-tegenkomt).*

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
