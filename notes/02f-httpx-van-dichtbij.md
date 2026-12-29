# Les 02f — httpx van dichtbij: één verzoek, heen en terug

**Kernregel: httpx maakt van je dict een verzoek, laat het transport dat wegbrengen en geeft het antwoord terug als object; in een test vervang je alleen dat transport.**

## 1. Inleiding

**Waar we zijn:** dit is een overzichtsles. Er komt weinig nieuws in. Hij legt de stukjes httpx die je al kent op één kaart.

```
  chat()  ══▶  httpx  ══▶  Ollama
          ◀══        ◀══
              ▲
              └── deze les: wat er ín dat blok gebeurt
```

**Wat je al weet**, verspreid over zeven bestanden:

| Waar | Wat je daar over httpx leerde |
|---|---|
| les [02a](02a-vraag-en-antwoord-over-http.md), stap 4 | `httpx.post(...)`, `json=`, het `response`-object, `response.json()` |
| les [02b](02b-streaming-en-timeouts.md), stap 4 | de timeout, standaard 5 seconden |
| les [02c](02c-wat-er-mis-kan-gaan.md), stap 2 | de vijf schakels en welke httpx-fout bij welke hoort |
| rondleiding [deel A](code/rondleiding__llm_client-a.md) | `httpx.Client` met `base_url` en `timeout` |
| rondleiding [deel B](code/rondleiding__llm_client-b.md) en [deel C](code/rondleiding__llm_client-c.md) | de fouten opvangen, en de familie `TransportError` |
| les [02e](02e-de-nep-server.md), stap 4 | de spion: meekijken met wat er binnenkomt |

Elk stukje klopte op zijn eigen plek, maar je hebt nooit gezien hoe ze aan elkaar vastzitten. Dat is wat deze les doet.

**Waarom deze les nu:** [les 02e](02e-de-nep-server.md) liet zien dát je een nep-server op de koppelplaats zet. Deze les laat zien waar die plek in httpx precies zit, en wat er langskomt. Daarna lees je bouwstap 2a, waar onze eerste test precies dat doet. Daar schrijf je ook zelf een spion.

In bouwstap 2b gebruiken we de kaart opnieuw, om voor elke fout te weten waar hij ontstaat.

**Na deze les kun je:**
- de weg van één verzoek door httpx tekenen, en bij elk station zeggen welk Python-object er op dat moment bestaat;
- aanwijzen waar de nep-server inhaakt, en uitleggen waarom `chat()` het verschil niet merkt;
- bij elke fout zeggen in welk station hij ontstaat;
- een verzoek bekijken voordat het verstuurd wordt, en zeggen wat erin zit.

**Nieuwe begrippen (2):** het verzoek als object (`httpx.Request`) · de twee lagen van httpx (de Client boven, het transport onder). Al het andere ken je. Het krijgt hier alleen een vaste plek.

Een zijpad, les [02g](02g-httpx-post-of-eigen-client.md), gaat over één keuze in de bovenste laag: `httpx.post` of een eigen Client. Dat is niet nodig voor de volgende stap. Lees het wanneer je wilt.

## 2. Het probleem

Tel de namen die je tot nu toe bent tegengekomen: `httpx.post`, `httpx.Client`, `base_url`, `timeout`, `json=`, `response`, `status_code`, `.text`, `.json()`, `raise_for_status()`, `httpx.Request`, `httpx.Response`, `ConnectError`, `TimeoutException`, `HTTPStatusError`, `TransportError`. Zestien namen, in zeven bestanden.

Zonder kaart lijkt dat een losse woordenlijst. Je hebt de kaart nodig zodra je een spion wilt schrijven ([les 02e, stap 4](02e-de-nep-server.md#stap-4--stub-of-spion-antwoorden-of-ook-meekijken)). Die moet het verzoek opvangen, maar *waar* bestaat dat verzoek op een gegeven moment als ding? En waar zet je de nep-server precies neer?

## 3. Het idee in het kort

httpx doet twee dingen: **vertalen** en **bezorgen**. Het maakt van jouw Python-dict een HTTP-verzoek, laat dat wegbrengen, en geeft het antwoord terug als een Python-object.

Daarbinnen zitten twee lagen. De bovenste laag, de **Client**, maakt het verzoek, onthoudt het adres en de wachttijd, en geeft je het antwoord. De onderste laag, het **transport**, brengt het verzoek echt weg en haalt het antwoord op.

Onderweg bestaan er twee objecten: een `httpx.Request` op de heenweg en een `httpx.Response` op de terugweg. In een test vervang je alleen het transport. Alles erboven blijft precies hetzelfde.

## 4. Hoe het werkt, stap voor stap

### Stap 1 — De kaart

Dit is de hele reis van één aanroep `http.post("/api/chat", json=payload)` in `chat()`. Rechts staat welk Python-object er op dat station bestaat.

```
                                                      wat er bestaat
  ① jouw code     payload = {"model": ..., ...}       een dict
        │  http.post("/api/chat", json=payload)
        ▼
  ② Client        maakt het verzoek                   een httpx.Request
        │
        ▼
  ③ transport     echt:  stuurt het naar Ollama       (bytes op het netwerk)
                  test:  roept nep_ollama aan
        │
        ▼
  ④ Client        geeft het antwoord terug            een httpx.Response
        │
        ▼
  ⑤ jouw code     raise_for_status(), .json()         weer een dict (bij een object)
```

Drie dingen om vast te houden:
- **① en ⑤ zijn jouw code**, ② en ④ zijn de Client, ③ is het transport.
- **Op de heenweg is er een `httpx.Request`, op de terugweg een `httpx.Response`.** Dat zijn gewone Python-objecten, net als een `ChatResult`: met onderdelen die je kunt bekijken.
- **Alleen station ③ verschilt tussen echt en test.** Daarover gaat stap 3.

De komende stappen lopen de stations af. De uitvoer komt uit voorbeeldbestanden die je zelf kunt draaien (sectie 7).

### Stap 2 — Heen: van dict naar verzoek (station ① en ②)

Normaal zie je station ② niet, want `post` maakt het verzoek en verstuurt het in één keer. Maar de Client kan het ook alleen maken, zonder te versturen: `build_request`. Zo zie je het verzoek als ding (echt gedraaid):

```python
verzoek = client.build_request("POST", "/api/chat", json=payload)
```

```
type    : <class 'httpx.Request'>
methode : POST
url     : http://nep-ollama/api/chat
header  : application/json
body    : b'{"model":"qwen3.5:9b","stream":false}'
```

Dit is het **verzoek als object**, het eerste nieuwe begrip. Leg het naast [les 02a, stap 2](02a-vraag-en-antwoord-over-http.md#stap-2--het-verzoek): daar was een HTTP-verzoek "methode, adres, headers en body". Hier staan ze alle vier, als onderdelen van één Python-object.

Wat `json=payload` heeft gedaan, zie je nu ook:
- de dict is JSON-tekst geworden (`false` met een kleine letter, zoals JSON het wil);
- die tekst is omgezet naar **bytes**, het `b'...'` ervoor: de tekst zoals hij over de lijn gaat;
- de header `Content-Type` is op `application/json` gezet, zodat Ollama weet hoe de body gelezen moet worden.

Dit object is precies wat de spion in [les 02e](02e-de-nep-server.md) opvangt. `request` in `nep_ollama` is dit `httpx.Request`, met dezelfde `.method`, `.url` en `.content`.

#### Wat er allemaal in zit

**In één zin: een `httpx.Request` bevat alles wat naar de server gaat (methode, adres, headers en body als bytes), plus één briefje dat níet meegaat: `extensions`, met de timeout voor het transport.**

Hierboven zag je een paar onderdelen. Zo ziet het volledige verzoek eruit dat `chat()` maakt (echt gedraaid):

```
method     : POST
url        : http://localhost:11434/api/chat
  .scheme  : http
  .host    : localhost
  .port    : 11434
  .path    : /api/chat
headers    :
  host            : localhost:11434
  accept          : */*
  accept-encoding : gzip, deflate
  connection      : keep-alive
  user-agent      : python-httpx/0.28.1
  content-length  : 111
  content-type    : application/json
content    : b'{"model":"qwen3.5:4b","messages":[{"role":"user","content":"hallo"}],"stream":false,"think":false,"options":{}}'
  len()    : 111 bytes
  als dict : {'model': 'qwen3.5:4b', 'messages': [{'role': 'user', 'content': 'hallo'}], 'stream': False, 'think': False, 'options': {}}
extensions : {'timeout': {'connect': 120.0, 'read': 120.0, 'write': 120.0, 'pool': 120.0}}
```

Per onderdeel: wie het invult, en of het meegaat naar Ollama.

| Onderdeel | Wie vult het in | Gaat mee naar Ollama? |
|---|---|---|
| `.method` | jij: `post` of `build_request("POST", ...)` | ja |
| `.url` | de Client plakt `base_url` vóór jouw pad | het pad en `localhost:11434` wel. `http` niet: dat vertelt het transport alleen hoe het moet verbinden |
| `.headers` | httpx zet er altijd vijf; `json=` voegt `content-length` en `content-type` toe | ja |
| `.content` | jij: `json=payload`, omgezet naar bytes | ja |
| `.extensions` | de Client, uit jouw `timeout=` | **nee**: een briefje voor het transport |

Dat `http://` en de timeout echt niet meegaan, heb ik gecontroleerd door op te vangen wat er over de lijn gaat.

De details staan op het [httpx-spiekbriefje](naslag/httpx-spiekbriefje.md#heen-httpxrequest): wat elke header betekent, de vier delen van de timeout, en hoe een verzoek er op de lijn uitziet. Dat hoef je niet uit je hoofd te kennen. Je zoekt het op als je het nodig hebt.

**Voor je spion-test** tellen drie onderdelen: `.method`, `.url.path` en `json.loads(.content)`. De headers zet httpx zelf. Zou iemand per ongeluk `data=` gebruiken, dan faalt `json.loads` al.

**Zelf proberen:** het volledige verzoek bekijken met `uv run python notes/code/voorbeelden/verzoek_van_binnen.py`. Er wordt niets verstuurd.

### Stap 3 — Het transport: de laag die echt verstuurt (station ③)

Een Client gaat zelf het netwerk niet op. Hij geeft het verzoek door aan zijn **transport**, de onderste laag. Dat is het tweede nieuwe begrip. In bouwstap 2a gebruiken we het voor onze eerste test.

Elke Client heeft er één. Ik heb gekeken welke (echt gedraaid):

| Client gemaakt als | Transport |
|---|---|
| `httpx.Client()` | `HTTPTransport`: stuurt bytes over het netwerk |
| `httpx.Client(transport=httpx.MockTransport(nep_ollama))` | `MockTransport`: roept `nep_ollama(verzoek)` aan |

Het transport heeft één taak: een `httpx.Request` aannemen en een `httpx.Response` teruggeven. Hoe het dat doet, maakt voor de Client niet uit. `HTTPTransport` doet het via het netwerk en Ollama. `MockTransport` doet het door jouw functie aan te roepen.

Met `client.send(verzoek)` stuur je het verzoek uit stap 2 weg (echt gedraaid):

```
   [transport] kreeg: POST http://nep-ollama/api/chat
```

Die regel print `nep_ollama` zelf. Het verzoek komt dus precies op station ③ aan, als het object uit stap 2.

**Waarom `chat()` het verschil niet merkt.** Boven het transport is alles gelijk: dezelfde Client, hetzelfde verzoek, en terug altijd een `httpx.Response`. `chat()` praat alleen met de Client, nooit met het transport. Daarom werkt de koppelplaats uit [les 02e](02e-de-nep-server.md): je verwisselt de onderste laag, en de rest weet van niets.

### Stap 4 — Terug: van antwoord naar dict (station ④ en ⑤)

Wat het transport teruggeeft, krijg je van de Client als `httpx.Response` (echt gedraaid):

```
type        : <class 'httpx.Response'>
status_code : 200
text        : {"message":{"role":"assistant","content":"hallo"},"done":true}
json()      : {'message': {'role': 'assistant', 'content': 'hallo'}, 'done': True}
```

Dat is de tabel uit [les 02a, stap 4](02a-vraag-en-antwoord-over-http.md#stap-4--json-de-taal-van-de-inhoud). Op station ⑤ doet jouw code daar twee dingen mee, en die moet je allebei **zelf** vragen:

1. **`raise_for_status()`**: controleer de statuscode. httpx vindt een `404` uit zichzelf géén fout ([les 02c](02c-wat-er-mis-kan-gaan.md)). Er kwam immers netjes een antwoord. Pas als je dit aanroept, wordt een statuscode die geen 2xx is een `HTTPStatusError`.
2. **`.json()`**: maak van de body-tekst weer Python: bij een JSON-object een dict. Is de body geen geldige JSON, dan gaat het hier mis.

Het eerste zie je zo (echt gedraaid, met de echte 404-tekst van Ollama uit [les 02c](02c-wat-er-mis-kan-gaan.md)):

```
status_code : 404
json()      : {'error': "model 'qwen3.5:8b' not found"}
... totdat je erom vraagt:
HTTPStatusError: Client error '404 Not Found' for url 'http://nep-ollama/api/chat'
```

Let op de middelste regel: `.json()` werkt gewoon bij een 404. Je krijgt een dict, alleen zonder `message`.

**En `post`?** Dat is stap 2 en 3 in één: verzoek maken, versturen, antwoord teruggeven. In de broncode van httpx (versie 0.28.1) staat het letterlijk: `request = self.build_request(...)` en daarna `return self.send(request, ...)`.

### Stap 5 — Waar elke fout ontstaat

Nu de kaart er is, krijgt de tabel uit [les 02c](02c-wat-er-mis-kan-gaan.md) een derde kolom: het station.

| Schakel ([les 02c](02c-wat-er-mis-kan-gaan.md)) | Station | Waar precies | Fout |
|---|---|---|---|
| 1 verbinding | ③ transport | Ollama luistert niet | `httpx.ConnectError` |
| 2 wachten | ③ transport | er komt te lang niets terug | `httpx.ReadTimeout` (familie `TimeoutException`) |
| 3 statuscode | ⑤ jouw code | `raise_for_status()` | `httpx.HTTPStatusError` |
| 4 JSON | ⑤ jouw code | `response.json()` | `JSONDecodeError`, een `ValueError` van Python zelf, níet van httpx |
| 5 inhoud | ⑤ jouw code | onze eigen controle op `message.content` | `LLMError` (van ons) |

Zo verdelen de fouten zich in twee groepen:
- **Station ③: er komt geen antwoord.** De verbinding of het wachten faalt. Deze fouten maakt het transport, en ze horen allemaal bij één familie: `httpx.TransportError` ([deel C](code/rondleiding__llm_client-c.md)). Ook het gat uit deel C, `ReadError`, zit hier: de verbinding valt weg midden in een antwoord.
- **Station ⑤: er komt wel een antwoord, maar het deugt niet.** Deze fouten ontstaan pas in jouw code, op het moment dat je het antwoord controleert.

Dat verklaart ook waarom de nep-server in bouwstap 2b twee soorten gedrag nodig heeft. Voor schakel 3, 4 en 5 geeft hij een slecht antwoord terug. Voor schakel 1 en 2 geeft hij geen antwoord, maar gooit hij zelf de fout die het echte transport zou gooien.

## 5. Knoppen en keuzes

- **Een Client of `httpx.post`?** Wij gebruiken een Client: alleen daaraan kun je een transport meegeven, en adres en wachttijd staan op één plek. De hele afweging, met metingen, staat in het zijpad [02g](02g-httpx-post-of-eigen-client.md).
- **`base_url`**: het adres dat de Client vóór elk pad plakt. Echt: `http://localhost:11434`. In een test: een verzonnen naam zoals `http://nep-ollama`. Die wordt nooit opgezocht, maar moet er wel staan.
- **`timeout`**: standaard 5 seconden (gecontroleerd: `Timeout(timeout=5.0)`). Wij zetten 120 s, vanwege de koude start ([les 02b](02b-streaming-en-timeouts.md)).
- **`json=` of `data=`**: `json=` maakt JSON en zet de juiste header. `data=` doet iets anders, zie sectie 6.
- **De Client sluiten**: wie hem maakt, ruimt hem op. `chat()` sluit alleen een Client die hij zelf maakte ([deel B](code/rondleiding__llm_client-b.md), het `finally`-blok). In een test sluit de test hem zelf.

## 6. Waar het misgaat

| Symptoom | Oorzaak | Station |
|---|---|---|
| `ValueError: unknown url type: '/api/chat'` | nep-client zonder `base_url`: het verzoek heeft geen volledig adres. `MockTransport` antwoordt toch, en pas de Client struikelt erover als hij het antwoord verwerkt | ④ |
| `httpx.UnsupportedProtocol: Request URL is missing an 'http://' or 'https://' protocol.` | dezelfde fout met een echte Client: het echte transport weigert een verzoek zonder volledig adres | ③ |
| Ollama geeft `400` met `invalid character 'm' looking for beginning of value`, terwijl je dict er goed uitziet | `data=` in plaats van `json=`: de body wordt `model=qwen3.5%3A9b&stream=false` met header `application/x-www-form-urlencoded`, en dat is geen JSON. Ollama leest de `m` van `model=` en geeft op (beide gecontroleerd) | ② |
| `KeyError: 'message'` op een plek waar je het niet verwacht | `raise_for_status()` vergeten: een 404 kwam door tot `.json()`, en die dict heeft alleen `error` | ⑤ |
| ``RuntimeError: Cannot call `raise_for_status` as the request instance has not been set on this response.`` | in een test een `httpx.Response` met de hand gemaakt en `raise_for_status()` aangeroepen zonder Client ertussen; een Response weet dan niet bij welk verzoek hij hoort | ④ |

De eerste twee rijen zijn dezelfde vergissing, maar ze geven een andere fout op een ander station. Het echte transport controleert het adres. De nep-server doet dat niet, en antwoordt op alles. Ook dit is een grens van de nep-server ([les 02e, stap 6](02e-de-nep-server.md#stap-6--wat-een-nep-server-níet-bewijst)): hij gedraagt zich niet in alles als het echte werk.

**Uitgewerkt voorbeeld: de eerste rij, en waarom `chat()` hem verkeerd meldt.** Bij een nep-client zonder `base_url` gooit httpx een `ValueError` (echt gedraaid). Dat heeft niets met JSON te maken: de oorzaak is een Client zonder adres, en de fout ontstaat op station ④.

Maar in `chat()` staat `except ValueError` om het hele `try`-blok heen, dus ook om `http.post(...)`. Geef je `chat()` zo'n client mee, dan krijg je (echt gedraaid, alleen de regels met `File` en code weggelaten):

```
Traceback (most recent call last):
ValueError: unknown url type: '/api/chat'

The above exception was the direct cause of the following exception:

Traceback (most recent call last):
src.llm_client.LLMError: Antwoord is geen geldige JSON (stream per ongeluk aan?)
```

De onderste regel wijst naar station ⑤ en naar streaming, terwijl er een adres ontbreekt. Alleen omdat `chat()` de oorzaak bewaart (`raise ... from e`, [deel C](code/rondleiding__llm_client-c.md)), staat de echte fout erboven. Daarom lees je zo'n melding verder dan de onderste regel ([les 02c, stap 4](02c-wat-er-mis-kan-gaan.md#stap-4--de-oorzaak-bewaren-en-een-foutmelding-van-onderen-lezen)).

Dit is een van de vier bevindingen van 1 november ("`except ValueError` staat te ruim"). Met de kaart zie je waarom het ertoe doet: de melding stuurt je naar het verkeerde station. In bouwstap 2b zetten we die `except` alleen nog om `response.json()`.

> **Dit gat is dicht** sinds [bouwstap 2b, deel 4](code/bouwstap__2b-4-vangnet.md#9-zelf-schrijven-gat-2-de-te-ruime-except-valueerror). Geef je `chat()` nu een client zonder `base_url`, dan krijg je de `ValueError` zelf te zien.

## 7. Zelf proberen

```bash
uv run python notes/code/voorbeelden/httpx_van_dichtbij.py
```

Ollama hoeft niet te draaien. Je ziet de vijf stations uit stap 1 achter elkaar, met de eerste uitvoer van stap 2 en die van stap 3 en 4. Lees het bestand er ook bij: het is kort, en elk stuk heeft een kopje met het station.

**Speelopdrachten** (optioneel):
1. Verander in het bestand `json=payload` (bij `build_request`) in `data=payload` en draai opnieuw. Let op de regels `header` en `body`.
2. Haal bij `httpx.Client(...)` de regel met `base_url` weg. Let op bij welk station het misgaat, en of de regel `[transport] kreeg:` nog in beeld komt.

Bij stap 2 (*Wat er allemaal in zit*) staat nog een proef: het volledige verzoek bekijken met [`verzoek_van_binnen.py`](code/voorbeelden/verzoek_van_binnen.py).

## 8. Analogie

In les [02a](02a-vraag-en-antwoord-over-http.md), sectie 7, vergeleken we Ollama met een instrument dat je met SCPI aanstuurt. Die vergelijking gaat nu een laag dieper.

Als je instrumenten via **VISA** hebt aangestuurd, ken je het idee van het transport al. Je programma stuurt `MEAS:VOLT:DC?` en leest een waarde terug. Of dat via GPIB, USB of LAN gaat, regelt de VISA-laag. Je programma verandert niet als je een ander kabeltje gebruikt.

| Instrument via VISA | httpx |
|---|---|
| je programma: commando sturen, waarde lezen | `chat()`: `post`, `.json()` |
| de VISA-sessie met het adres van het instrument | de Client met `base_url` |
| de bus: GPIB, USB of LAN, verwisselbaar | het transport: `HTTPTransport` of `MockTransport` |
| een gesimuleerd instrument op de plek van het echte | `MockTransport` met `nep_ollama` |

**Waar de vergelijking ophoudt:** bij VISA kies je de bus via het adres (`GPIB0::22::INSTR` of `TCPIP0::...`). En een fout zit vaak in de foutwachtrij van het instrument (`SYST:ERR?`). Bij httpx kies je het transport los van het adres, en elk antwoord heeft zijn eigen statuscode.

## 9. Samenvatting

**Kern:** **httpx maakt van jouw dict een verzoek, laat het onderste laagje (het transport) dat wegbrengen, en geeft het antwoord terug als object. In een test vervang je alleen dat onderste laagje.** Op de heenweg bestaat er een `httpx.Request`, op de terugweg een `httpx.Response`. Fouten op station ③ betekenen "geen antwoord", fouten op station ⑤ betekenen "wel een antwoord, maar het deugt niet".

**Begrippen:**
- **Het verzoek als object** (`httpx.Request`): methode, URL, headers en body (als bytes) in één Python-object, plus `extensions` met de timeout, die níet naar de server gaat. Bestaat al voordat er iets verstuurd is; dit is wat de spion opvangt.
- **De twee lagen**: de **Client** maakt verzoeken, onthoudt adres en wachttijd, en geeft antwoorden terug. Het **transport** brengt het verzoek echt weg. Echt: `HTTPTransport`. In een test: `MockTransport`.

**De vijf stations:** ① dict → ② `httpx.Request` → ③ transport → ④ `httpx.Response` → ⑤ `raise_for_status()` en `.json()` → dict (bij een JSON-object).

**Knoppen:** Client of `httpx.post` (zijpad 02g) · `base_url` · `timeout` (standaard 5 s) · `json=` of `data=` · de Client sluiten.

**Foutmodi:** `base_url` vergeten (nep: `ValueError` op station ④; echt: `UnsupportedProtocol` op station ③) · `data=` in plaats van `json=` · `raise_for_status()` vergeten · `raise_for_status()` op een zelfgemaakte Response · een te ruime `except ValueError` die elke `ValueError` meldt als een JSON-fout.

## 10. Wat we hiermee gaan bouwen

Nu lees je de uitleg van bouwstap 2a ([`code/bouwstap__2a-eerste-test.md`](code/bouwstap__2a-eerste-test.md)). Daar zie je stap 3 van deze les terug in onze eerste test: een Client met `MockTransport` als transport. Aan het eind schrijf je zelf een spion ([sectie 6](code/bouwstap__2a-eerste-test.md#6-zelf-schrijven-optioneel)). Je weet dan wat `request` is: het `httpx.Request` van station ②, dat op station ③ bij `nep_ollama` aankomt.

Daarna doet bouwstap 2b de tabel uit stap 5, met de nep-server op station ③. Voor schakel 1 en 2 laat hij het transport falen. Voor schakel 3 tot en met 5 geeft hij een slecht antwoord terug.

En de reparaties krijgen een plek op de kaart. De `except ValueError` gaat terug naar station ⑤, en het vangnet `httpx.RequestError` vangt alles wat op station ③ misgaat.
