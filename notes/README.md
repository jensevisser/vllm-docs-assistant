# Lessen

**Leesvolgorde:** de lessen op nummer, met de rondleidingen ertussen. Na [les 02c](02c-wat-er-mis-kan-gaan.md) komt de rondleiding door [`src/llm_client.py`](../src/llm_client.py) ([deel A](code/rondleiding__llm_client-a.md)–D). Na [les 02f](02f-httpx-van-dichtbij.md) komt de uitleg van bouwstap 2a. [Les 02h](02h-testen-dat-er-een-fout-komt.md) en [02i](02i-de-gevangen-fout-en-zijn-oorzaak.md) komen vóór bouwstap 2b, en daarna de bouwuitleg van 2b, deel voor deel. Een zijpad is niet nodig voor de volgende stap; lees het wanneer je wilt. In `code/` begint elke bestandsnaam met de soort: `rondleiding__`, `bouwstap__` of `zijpad__`.

- [00 — Het grote plaatje](00-het-grote-plaatje.md): wat we in Project 1 bouwen, wat RAG is, waarom we meten, en waar Sprint 0 past. Zonder code.
- [01a — Van vraag naar antwoord: tokens en token voor token](01a-tokens-en-genereren.md): wat een token is, de kansverdeling over het volgende token, waarom uitvoer trager is dan invoer.
- [01b — Wat het model ziet en wat het weet](01b-wat-het-model-ziet.md): chat template, geen geheugen tussen aanroepen, context window, knowledge cutoff.
- [02a — Je vraag naar Ollama en het antwoord terug](02a-vraag-en-antwoord-over-http.md): server en client, HTTP-verzoek en -antwoord met statuscode, JSON.
- [02b — Streaming, wachten en de koude start](02b-streaming-en-timeouts.md): waarom `stream: false`, wat een timeout is, en waarom de eerste vraag na een pauze traag is.
- [02c — Wat er mis kan gaan, en hoe `chat()` het meldt](02c-wat-er-mis-kan-gaan.md): de foutketen van vijf schakels, het eigen fouttype `LLMError`, de oorzaak bewaren en een foutmelding van onderen lezen.
- [02d — Tests: vastleggen dat het werkt](02d-tests-en-pytest.md): wat een test is, `assert` en wat het precies vergelijkt (`pytest.approx`), hoe pytest tests vindt, de uitslag `.` `F` `E` lezen, en waarom je een test eerst rood wilt zien.
- [02e — Testen zonder dat Ollama draait](02e-de-nep-server.md): de nep-server, de koppelplaats waar je hem aansluit, stub tegenover spion, en wat zo'n test níet bewijst.
- [02f — httpx van dichtbij: één verzoek, heen en terug](02f-httpx-van-dichtbij.md): overzichtsles; de vijf stations van één verzoek, `httpx.Request` en `httpx.Response`, de Client en het transport, wat er in een verzoek zit, en bij welk station elke fout ontstaat.
- [02g — Zijpad: `httpx.post` of een eigen Client](02g-httpx-post-of-eigen-client.md): bij 02f; wat er vóór de punt staat, de verbinding hergebruiken, waarom een nep-server alleen aan een eigen Client past, en hoeveel tijd het scheelt.
- [02h — Testen dát er een fout komt](02h-testen-dat-er-een-fout-komt.md): een verwachte fout met `pytest.raises`, de melding controleren met `match` (een zoekpatroon, met de val van `( )` en `?`), en twee manieren om groen te zijn om de verkeerde reden.
- [02i — De gevangen fout en zijn oorzaak](02i-de-gevangen-fout-en-zijn-oorzaak.md): de gevangen fout bekijken met `excinfo`, de oorzaak van `from e` controleren, de `where`-regels van pytest lezen, en een nep-server die het transport laat falen.

# Code-rondleidingen en bouwuitleg

- [`src/llm_client.py` — deel A](code/rondleiding__llm_client-a.md): het bestand in vogelvlucht, logging, de ingang van `chat()` (standaardwaarden en `*`), het verzoek opbouwen (`x or y`) en versturen.
- [`src/llm_client.py` — deel B](code/rondleiding__llm_client-b.md): fouten opvangen (`try / except / finally`), en waar een fout naartoe gaat als niemand hem opvangt.
- [`src/llm_client.py` — deel C](code/rondleiding__llm_client-c.md): fouten gooien en vertalen (`raise`, het eigen fouttype `LLMError`, `raise ... from e`), en één gat in de foutafhandeling.
- [`src/llm_client.py` — deel D](code/rondleiding__llm_client-d.md): de stopwatch, de inhoud controleren, `ChatResult` met `@dataclass`, en `chat()` zelf draaien.
- [Bouwstap 2a — onze eerste test, regel voor regel](code/bouwstap__2a-eerste-test.md): een functie als argument, de nep-server vóór httpx met `httpx.MockTransport`, de zeven `assert`-regels, en `pythonpath`. Lees eerst [les 02d](02d-tests-en-pytest.md), [02e](02e-de-nep-server.md) en [02f](02f-httpx-van-dichtbij.md). Sectie 6: zelf een spion schrijven.
- [Bouwstap 2b, deel 1 — schakel 1 in een test](code/bouwstap__2b-1-geen-verbinding.md): de eerste fouttest, hem één keer rood zien, en wat `with` doet in een paar zinnen. Lees eerst [les 02h](02h-testen-dat-er-een-fout-komt.md) en [02i](02i-de-gevangen-fout-en-zijn-oorzaak.md). Sectie 6: zelf schakel 2–5 schrijven.
- [Bouwstap 2b, deel 3 — schakel 5 strenger](code/bouwstap__2b-3-antwoord-keuren.md): waarom Python een verkeerd type niet tegenhoudt (de type hint als etiket), een test die rood is omdat de fout er nog in zit, en de controle op de grens. Sectie 9: zelf `content: null` repareren.
- [Bouwstap 2b, deel 4 — elke `except` op zijn eigen schakel](code/bouwstap__2b-4-vangnet.md): het vangnet `httpx.RequestError` voor een verbinding die wegvalt, waarom het onderaan hoort, en een smal `try`-blok. Sectie 9: zelf de te ruime `except ValueError` repareren.
- [Bouwstap 2b, deel 5 — de melding noemt de echte Client](code/bouwstap__2b-5-echte-client.md): waarom een melding een verkeerd adres of een verkeerde wachttijd kan noemen, en een testwaarde kiezen die niet per ongeluk klopt. Sectie 7: zelf de timeout repareren.

- [Zijpad: `with` van binnen](code/zijpad__with-van-binnen.md): bij bouwstap 2b, deel 1; `__enter__` en `__exit__`, een eigen mini-`pytest.raises`, en waarom `excinfo` pas na het blok gevuld is.
- [Zijpad: `socat`, meten aan een verbinding](code/zijpad__socat.md): bij bouwstap 2b, deel 4; met de hand een HTTP-verzoek sturen, zelf de server spelen en elke faalschakel oproepen, meeluisteren tussen `chat()` en Ollama, en wie er bij een server kan (`127.0.0.1` of `0.0.0.0`).
- [Zijpad: `sys.argv`](code/zijpad__sys-argv.md): woorden meegeven op de opdrachtregel, waarom `[0]` het bestand zelf is, en wanneer je `argparse` wilt. Geen projectcode; komt uit de voorbeeldbestanden.

De voorbeelden uit de rondleidingen staan als losse bestanden in [`code/voorbeelden/`](code/voorbeelden/).

# Naslag

Spiekbriefjes om snel iets op te zoeken, één onderwerp per bestand.

- [Markdown](naslag/markdown-spiekbriefje.md): opmaak, code, lijsten, links, tabellen, en waarom iets er niet uitziet zoals bedoeld.
- [Werkplek: lettertypen](naslag/werkplek-lettertypen.md): Inter en JetBrains Mono, installeren, de VSCodium-instellingen, en de controle op het studieboek.
- [README](naslag/readme-checklist.md): wat een sterke README bevat.
- [Python](naslag/python-spiekbriefje.md): de Python-constructies uit dit project, met waar je ze tegenkomt. Groeit mee.
- [Python fouten](naslag/python-fouten-spiekbriefje.md): fouten opvangen, gooien en vertalen; de stamboom van fouten.
- [httpx](naslag/httpx-spiekbriefje.md): de vijf stations, Client, `httpx.post` of een eigen Client, `Request` en `Response`, fouten per station, valkuilen.
- [pytest](naslag/pytest-spiekbriefje.md): namen, draaien, `assert`, een nep-server voor httpx, en `pythonpath`.
