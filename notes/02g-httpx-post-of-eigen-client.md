# Les 02g — Zijpad: `httpx.post` of een eigen Client

**Kernregel: `httpx.post()` is een Client voor één verzoek; wil je adres, wachttijd of transport instellen, of de verbinding hergebruiken, dan maak je de Client zelf.**

## 1. Inleiding

**Waar we zijn:** een zijpad bij les [02f](02f-httpx-van-dichtbij.md). Je hebt het niet nodig voor de volgende bouwstap. Lees het wanneer je wilt. In 02f zag je de twee lagen van httpx: de Client boven, het transport onder. Deze les gaat over één keuze in de bovenste laag: maak je de Client zelf, of laat je httpx dat doen?

```
  ① jouw code
  ② Client        ← deze les: wie maakt hem, en hoe lang blijft hij bestaan?
  ③ transport
  ④ Client
  ⑤ jouw code
```

**Wat je al weet:**
- les [02a](02a-vraag-en-antwoord-over-http.md), stap 4: je eerste verzoek, met `httpx.post(...)` en de volledige URL;
- rondleiding [deel A](code/rondleiding__llm_client-a.md): `chat()` maakt een Client (`http = client or httpx.Client(...)`) en verstuurt met `http.post("/api/chat", ...)`;
- [les 02f, stap 3](02f-httpx-van-dichtbij.md#stap-3--het-transport-de-laag-die-echt-verstuurt-station-③): de Client geeft het verzoek door aan zijn transport, en in een test is dat `MockTransport`;
- [les 02f, stap 2](02f-httpx-van-dichtbij.md#stap-2--heen-van-dict-naar-verzoek-station-①-en-②) (*Wat er allemaal in zit*): de header `connection: keep-alive` en de timeout in `extensions`.

**Waarom dit zijpad:** `httpx.post` en `http.post` lijken bijna hetzelfde. Toch bepaalt het verschil of je een nep-server kunt aansluiten. De kern daarvan staat al in [les 02f, sectie 5](02f-httpx-van-dichtbij.md#5-knoppen-en-keuzes): alleen een Client neemt een transport aan. Hier staat het waarom, met metingen, en wat het hergebruiken van de verbinding betekent voor bouwstap 4.

**Na deze les kun je:**
- lezen wat er vóór de punt staat in `httpx.post` en in `http.post`;
- kiezen tussen `httpx.post` en een eigen Client, en je keuze uitleggen;
- uitleggen waarom `chat()` een Client gebruikt, en waarom dat niet om snelheid gaat.

**Nieuwe begrippen (2):** een gebonden methode (*bound method*) · de verbinding hergebruiken (*keep-alive*).

## 2. Het probleem

In [les 02a](02a-vraag-en-antwoord-over-http.md) stuurde je je eerste verzoek zo:

```python
response = httpx.post("http://localhost:11434/api/chat", json=payload)
```

In `chat()` staat het zo:

```python
response = http.post("/api/chat", json=payload)
```

Twee regels die bijna hetzelfde lijken. Allebei `post`, allebei `json=payload`, en vooraan `httpx` tegenover `http`: één letter verschil. Toch kun je bij de eerste geen nep-server aansluiten, en bij de tweede wel.

Een gedachte die makkelijk opkomt: het verschil zit in *POST*, en `httpx.post` is een snelle manier om iets naar een LLM te sturen. Dat klopt niet. POST is de methode van het verzoek ([les 02a, stap 2](02a-vraag-en-antwoord-over-http.md#stap-2--het-verzoek)), en beide regels sturen precies hetzelfde POST-verzoek. Het verschil zit in de Client.

## 3. Het idee in het kort

**`httpx.post()` is een Client voor één verzoek: maken, posten, weggooien. Wil je iets instellen (adres, wachttijd, transport) of de verbinding hergebruiken, dan maak je de Client zelf.** `http.post` zit vast aan zo'n zelfgemaakte Client en gebruikt diens instellingen. `httpx.post` zit nergens aan vast, en maakt daarom bij elke aanroep een nieuwe Client.

## 4. Hoe het werkt, stap voor stap

Alle uitvoer in deze les komt uit één voorbeeldbestand: [`code/voorbeelden/post_of_client.py`](code/voorbeelden/post_of_client.py) (sectie 7). Ollama moet draaien, maar er wordt geen model in het videogeheugen geladen: het bestand vraagt alleen `/api/show`, en dat leest de gegevens van het model.

### Stap 1 — Lees wat er vóór de punt staat

`httpx` en `http` schelen één letter, maar het zijn twee heel verschillende dingen:
- **`httpx`** is de module: de library zelf, die je met `import httpx` binnenhaalt ([Python-spiekbriefje, "Modules en packages"](naslag/python-spiekbriefje.md#modules-en-packages-code-uit-een-ander-bestand-gebruiken)). `httpx.post` is een gewone functie uit die module.
- **`http`** is een naam die wíj hebben gekozen, voor een Client die we zelf hebben gemaakt (in `chat()` op regel 50). `http.post` is een methode van dat Client-object. Hadden we de variabele `client` of `verbinding` genoemd, dan stond er `client.post(...)` of `verbinding.post(...)`, en dat werkt precies hetzelfde.

Python laat het verschil zien (echt gedraaid; de getallen na `0x` zijn geheugenadressen en bij elke run anders):

```
== 0. httpx en http ==
   httpx      : <class 'module'>
   http       : <class 'httpx.Client'>
   httpx.post : <function post at 0x7fb71e139260>
   http.post  : <bound method Client.post of <httpx.Client object at 0x7fb71e107ce0>>
```

Lees de onderste regel. Een **gebonden methode** (*bound method*), het eerste nieuwe begrip, is een methode die vastzit aan één bepaald object. `http.post` weet dus bij welke Client hij hoort, en daarmee welk adres, welke wachttijd en welk transport hij gebruikt. `httpx.post` zit nergens aan vast. Hij heeft geen Client, en moet er dus zelf een maken.

### Stap 2 — Wat `httpx.post` binnenin doet

Naast elkaar:

```python
# A — httpx.post: een functie van de module httpx
response = httpx.post("http://localhost:11434/api/chat", json=payload)

# B — een eigen Client: één keer maken, zo vaak posten als je wilt, dan sluiten
http = httpx.Client(base_url="http://localhost:11434", timeout=120.0)
response = http.post("/api/chat", json=payload)
http.close()
```

A is korter, maar doet binnenin hetzelfde als B. In de broncode van httpx (versie 0.28.1) roept `httpx.post` de functie `httpx.request` aan, en die komt hierop neer:

```python
client = Client(timeout=timeout, ...)     # een nieuwe Client: zonder base_url, zonder transport
response = client.request("POST", url, json=json, ...)
client.close()                            # en meteen weer weg
return response
```

In de echte broncode staat het met het woordje `with`. Dat zorgt dat het sluiten vanzelf gebeurt. Dat komt later.

Bij A zit er dus óók een Client tussen. Je ziet hem alleen niet, je kunt hem niet instellen, en na één verzoek is hij weg.

### Stap 3 — De verbinding hergebruiken

Voordat er een verzoek over de lijn kan, maken jouw programma en Ollama eerst een verbinding. Vergelijk het met bellen: eerst het nummer kiezen en wachten tot er wordt opgenomen, dan pas je vraag stellen. `httpx.post` belt voor elke vraag opnieuw en hangt na het antwoord op. Een eigen Client blijft aan de lijn, zodat de volgende vraag meteen kan.

Dat is het tweede nieuwe begrip: **de verbinding hergebruiken** (in HTTP: *keep-alive*). De header `connection: keep-alive` uit [les 02f](02f-httpx-van-dichtbij.md) vraagt de server daarom.

Je kunt het zien gebeuren. Het echte transport (`HTTPTransport`, station ③) laat het werk over aan een pakket dat met httpx mee wordt geïnstalleerd: **httpcore**. Dat hoort dus bij station ③, en is geen extra laag op de kaart.

httpcore meldt elke verbinding die opengaat (`connect_tcp.started`) en dichtgaat (`close.complete`). Het voorbeeldbestand zet die meldingen aan en stuurt drie keer een verzoek naar Ollama (echt gedraaid):

```
== 1. httpx.post, drie keer ==
      httpcore: connect_tcp.started host='localhost' port=11434 local_address=None timeout=5.0 socket_options=None
      httpcore: close.complete
   verzoek 1: 200
      httpcore: connect_tcp.started host='localhost' port=11434 local_address=None timeout=5.0 socket_options=None
      httpcore: close.complete
   verzoek 2: 200
      httpcore: connect_tcp.started host='localhost' port=11434 local_address=None timeout=5.0 socket_options=None
      httpcore: close.complete
   verzoek 3: 200

== 2. eigen Client, drie keer ==
      httpcore: connect_tcp.started host='localhost' port=11434 local_address=None timeout=120.0 socket_options=None
   verzoek 1: 200
   verzoek 2: 200
   verzoek 3: 200
   http.close():
      httpcore: close.complete
```

Met `httpx.post` gaat de verbinding drie keer open en drie keer dicht. Met de eigen Client gaat hij één keer open, en pas bij `close()` dicht.

Kijk ook naar `timeout=`. Bij `httpx.post` staat er 5.0, de standaard van httpx. Bij de eigen Client staat er 120.0, de waarde die wij zelf instellen. Wie `httpx.post` gebruikt en geen `timeout=` meegeeft, wacht dus maar 5 seconden.

### Stap 4 — Een transport kan alleen aan een eigen Client

```
== 3. transport meegeven ==
   httpx.post  : TypeError: post() got an unexpected keyword argument 'transport'
   httpx.Client: 200 (van de nep-server)
```

`httpx.post` heeft geen ingang voor een transport, en zijn Client is na één verzoek alweer weg. Een test met een nep-server kan daarom alleen met een eigen Client. Dit is de regel uit les [02e](02e-de-nep-server.md), stap 2, nu in httpx: **je kunt alleen vervangen wat je erin laat.**

### Stap 5 — Hoeveel tijd het scheelt

Elk verzoek is 50 keer gedaan. Hieronder staat de **mediaan**, de middelste van de 50 tijden. Eén uitschieter telt dan niet mee.

```
== 4. tijd per verzoek, mediaan van 50 ==
   httpx.post            :  4.73 ms
   eigen Client          :  0.92 ms
   alleen Client maken   :  3.38 ms
   daarvan certificaten  :  3.32 ms
```

Over zeven runs kwam `httpx.post` uit op 4,3 tot 5,6 ms en de eigen Client op 0,9 tot 1,1 ms. Twee dingen vallen op:
- **Het verschil zit vooral in het maken van de Client, niet in de verbinding.** Bijna al die tijd gaat naar het inlezen van de lijst met vertrouwde certificaten voor https, ook al praten wij gewoon http. Dat zie je in de onderste twee regels: van de 3,38 ms voor een nieuwe Client gaat 3,32 ms naar de certificaten. Een verbinding openen naar je eigen computer kost bijna niets. Naar een server op een andere computer, zeker met https, kost een nieuwe verbinding meer. Dat heb ik niet gemeten.
- **Tegenover een LLM is het weinig.** Het warme "hallo" uit les [02b](02b-streaming-en-timeouts.md), stap 5 duurde 0,04 s. Daar is 4 ms een tiende van. Duurt een antwoord een seconde of langer, dan is 4 ms minder dan een half procent.

## 5. Knoppen en keuzes

**Alles naast elkaar:**

| | `httpx.post(...)` | eigen `httpx.Client` |
|---|---|---|
| wie maakt de Client | httpx, bij elke aanroep een nieuwe | jij, één keer |
| hoe lang bestaat hij | één verzoek | tot jij `close()` aanroept |
| adres | elke keer de volledige URL | `base_url` één keer, daarna alleen het pad |
| wachttijd | elke keer meegeven, anders 5 s | één keer instellen |
| transport (nep-server) | kan niet: `TypeError` | `transport=...` |
| verbinding | elke keer opnieuw open en dicht | blijft open voor het volgende verzoek |
| tijd per verzoek (gemeten) | 4,3–5,6 ms | 0,9–1,1 ms |

**Wanneer welke?** `httpx.post` voor één losse aanroep of een snelle proef in de terminal, zoals in [les 02a](02a-vraag-en-antwoord-over-http.md). Een eigen Client voor alles in `src/`: code die je wilt testen, en code die vaker met dezelfde server praat.

**Wat dit betekent voor `chat()`.** `chat()` gebruikt een Client, maar maakt bij elke aanroep een nieuwe (regel 50). Aan het eind sluit hij hem (het `finally`-blok, [deel B](code/rondleiding__llm_client-b.md)). Tussen twee aanroepen van `chat()` wordt dus niets hergebruikt. Op dat punt doet `chat()` hetzelfde als `httpx.post`.

Dat we toch een Client gebruiken, komt door twee andere rijen uit de tabel:
1. **het transport:** zonder Client geen nep-server, en dus geen test zoals in bouwstap 2a;
2. **adres en wachttijd op één plek:** `base_url` en `timeout` staan in de Client, niet in elke aanroep.

Hergebruik wordt pas interessant als één programma veel verzoeken achter elkaar stuurt. De meetlat van bouwstap 4 doet dat, en kan dan één Client meegeven via `client=`.

Voor de tijdmeting van `chat()` maakt het weinig uit. De stopwatch start pas ná het maken van de Client (regel 51), dus de dure stap telt niet mee. In Project 3, met veel verzoeken tegelijk, kijken we er opnieuw naar.

## 6. Waar het misgaat

| Symptoom | Oorzaak |
|---|---|
| `TypeError: post() got an unexpected keyword argument 'transport'` | een transport meegegeven aan `httpx.post`; dat kan alleen aan een eigen Client |
| `httpx.UnsupportedProtocol: Request URL is missing an 'http://' or 'https://' protocol.` | `httpx.post("/api/chat", ...)` met alleen het pad, zoals je bij een Client met `base_url` gewend bent. `httpx.post` kent geen `base_url` en heeft de volledige URL nodig (gecontroleerd) |
| `ReadTimeout` na 5 seconden, terwijl je dacht dat er 120 stond | `httpx.post` zonder `timeout=`: elke aanroep krijgt de standaard van 5 s (stap 3) |
| Een verbinding blijft open, zonder melding | een Client gemaakt en nooit gesloten. Python ruimt hem pas op als de laatste verwijzing weg is, en zegt daar standaard niets over. Met `python -W default` zie je `ResourceWarning: unclosed <socket.socket ...>` |

**Uitgewerkt voorbeeld: stel dat `chat()` `httpx.post` had gebruikt.** Dan stond er:

```python
response = httpx.post(base_url + "/api/chat", json=payload, timeout=timeout)
```

Dat werkt, tegen de echte Ollama. Maar hoe test je het zonder Ollama? Een transport meegeven gaat niet: dat is de `TypeError` uit stap 4. En `chat()` heeft dan geen parameter `client`, dus er is geen koppelplaats ([les 02e, stap 2](02e-de-nep-server.md#stap-2--de-koppelplaats-waar-je-de-nep-ertussen-zet)). De Client wordt binnenin gemaakt, onzichtbaar, en na één verzoek weggegooid.

Om te testen moet je de code eerst ombouwen tot wat er nu staat: een Client die je van buiten kunt meegeven. Er bestaan trucs om `httpx.post` toch van buitenaf te vervangen (pytest heeft daar `monkeypatch` voor). Maar dan verander je stilletjes een functie in een andere module. Een koppelplaats is eenvoudiger, en je ziet hem staan.

## 7. Zelf proberen

```bash
uv run python notes/code/voorbeelden/post_of_client.py
```

Verwacht: de vijf delen uit stap 1 tot en met 5, met dezelfde regels. De geheugenadressen in deel 0 en de tijden in deel 4 zijn bij elke run net anders.

**Speelopdrachten** (optioneel):
1. Haal in deel 2 `timeout=120.0` weg, zodat er `httpx.Client(base_url=OLLAMA_URL)` staat, en draai opnieuw. Let op de regel met `connect_tcp.started` onder deel 2.
2. Verplaats in deel 2 de regel `http = httpx.Client(base_url=OLLAMA_URL, timeout=120.0)` naar binnen de `for`-lus, als eerste regel van de lus (met vier spaties ervoor). Draai opnieuw. Let op hoe vaak `connect_tcp.started` verschijnt en hoe vaak `close.complete`. Draai het daarna nog een keer met `uv run python -W default notes/code/voorbeelden/post_of_client.py`, en kijk wat er onder deel 2 bijkomt.

## 8. Analogie

In [les 02f, sectie 8](02f-httpx-van-dichtbij.md#8-analogie) was de Client de VISA-sessie met het adres van het instrument. Die vergelijking werkt hier verder.

In een meetprogramma open je een instrument één keer. Je opent de VISA-sessie, en daarna stuur je zoveel `MEAS:VOLT:DC?` als je wilt over die ene sessie. Aan het eind sluit je hem. Je kunt ook voor elke meting een sessie openen en weer sluiten. Dat werkt, maar het kost elke keer tijd, en je moet elke keer het adres opnieuw opgeven.

| Instrument via VISA | httpx |
|---|---|
| sessie openen, één meting, sessie sluiten | `httpx.post(...)` |
| sessie één keer openen, veel metingen, aan het eind sluiten | eigen Client, veel keer `http.post(...)`, dan `close()` |
| een sessie die je vergeet te sluiten | een Client zonder `close()` |

**Waar de vergelijking ophoudt:** een VISA-sessie kan toestand vasthouden. Het instrument blijft bijvoorbeeld in het bereik dat je instelde, of de sessie houdt een vergrendeling vast. Een HTTP-verbinding houdt geen toestand vast. Elk verzoek staat op zichzelf. Ollama onthoudt niets tussen twee verzoeken (les [01b](01b-wat-het-model-ziet.md): geen geheugen tussen aanroepen), ook niet als de verbinding openblijft.

## 9. Samenvatting

**Kern:** **`httpx.post()` is een Client voor één verzoek: maken, posten, weggooien. Wil je iets instellen (adres, wachttijd, transport) of de verbinding hergebruiken, dan maak je de Client zelf.** Beide sturen hetzelfde POST-verzoek. Vóór de punt staat bij `httpx.post` de module, en bij `http.post` onze eigen Client. `chat()` gebruikt een Client vanwege het transport en de instellingen op één plek. Hergebruik doet hij nog niet, want hij maakt bij elke aanroep een nieuwe.

**Begrippen:**
- **Gebonden methode** (*bound method*): een methode die vastzit aan één object, zoals `http.post` aan onze Client. Hij gebruikt de instellingen van dat object.
- **De verbinding hergebruiken** (*keep-alive*): een Client die blijft bestaan, houdt de verbinding met de server open voor het volgende verzoek. `httpx.post` opent en sluit hem elke keer. Gemeten scheelt dat ongeveer 4 ms per verzoek, vooral door het maken van een nieuwe Client.

**Knoppen:** `httpx.post` of een eigen Client · `timeout=` (standaard 5 s) · één Client meegeven via `client=` als je veel verzoeken achter elkaar doet.

**Foutmodi:** een transport meegeven aan `httpx.post` (`TypeError`) · alleen een pad aan `httpx.post` (`UnsupportedProtocol`) · de standaard timeout van 5 s vergeten · een Client niet sluiten (`ResourceWarning`, alleen zichtbaar met `-W default`).

## 10. Wat we hiermee gaan bouwen

Nu weet je waarom elke test in [bouwstap 2a](code/bouwstap__2a-eerste-test.md) een eigen Client maakt: alleen een Client neemt een `MockTransport` aan. In bouwstap 2b krijgt elke test zo'n eigen Client met zijn eigen nep-server. In bouwstap 4 stuurt de meetlat vijf vragen achter elkaar. Daar kun je één Client meegeven via `client=`, zodat de verbinding openblijft.
