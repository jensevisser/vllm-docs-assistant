# VOORTGANG
Datum:          2026-12-29
Waar ben ik:    Project 1 · Sprint 0 (Een LLM aanroepen en meten) · lessen 00–02i gelezen · rondleiding `src/llm_client.py` A–D gelezen · bouwstap 2a af · bouwstap 2b: deelstap 1–4 van 7 af (schakel 2–5, de controle op `content: null` en de smalle `try` om `response.json()` zelf geschreven) · zijpad "`with` van binnen" ligt klaar
Wat werkt:      `chat()` praat met Ollama via `/api/chat`, geeft een `ChatResult` terug en vertaalt fouten naar `LLMError` ·
                `tests/test_llm_client.py`: elf tests tegen een nep-server (`httpx.MockTransport`), groen in 0,04 s zonder Ollama. Een stub, een spion (zelf geschreven), per faalschakel een test met `pytest.raises` (soort, melding, oorzaak), een voor het vangnet `httpx.RequestError` (de verbinding valt weg), en een die bewaakt dat een fout in ons eigen verzoek (`nan`) een kale `ValueError` blijft; elke fouttest één keer rood gezien ·
                schakel 5 keurt op de grens in drie stappen, elk met een eigen melding: een JSON-object, met `message.content`, en die is tekst ·
                gereedschap: ruff format-on-save · de hook houdt `pdf/studieboek.pdf` bij (mislukt het, dan staat er `pdf/VEROUDERD.txt`) · `scripts/controleer_links.py` moet 0 en 0 geven · repo op GitHub, branch `sprint-0-ollama-api`
Open / wankel:  voor 2b, nog niet in de code: de melding bij geen verbinding noemt de parameter `base_url`, niet het adres van de echte client · `"truncate": false` staat nog niet in de payload · de waarschuwing bij `done_reason=length` noemt alleen `num_predict`, maar een vol venster geeft hetzelfde ·
                na 2b: de stof bijwerken; de lijst staat bij *rustpunt* in het bouwplan hieronder ·
                "denken" (`think`) komt in les 03 · `/v1` negeert bij Ollama `truncate`, `num_ctx` en `think: false`; dat raakt "één aanroep-interface" (CLAUDE.md §6): besluit bij les 05, vóór bouwstap 6 ·
                zijpaden staan in `notes/zijpaden.md`
Besluiten:      alleen projectbesluiten; werkafspraken staan in CLAUDE.md, de leesvolgorde in `notes/README.md` ·
                model `qwen3.5:9b` (`4b` voor snel testen); `think: false` meesturen, want thinking staat bij dit model standaard aan ·
                beide routes naar Ollama (`/api/chat` nu, `/v1/chat/completions` in bouwstap 6) vullen hetzelfde `ChatResult` ·
                `"truncate": false` meesturen naar `/api/chat`, zodat stil inkorten een luide 400 wordt (FM-001) ·
                tests tegen een nep-server (`httpx.MockTransport`), niet tegen de echte Ollama: schakel 4 en 5 zijn anders niet te maken, en het antwoord moet vastliggen ·
                Ruff format-on-save blijft aan; `notes/` staat buiten ruff, want ruff 0.17 formatteert ook Python-blokken in `.md` en haalt in de voorbeelden bewust uitgelijnd commentaar weg ·
                `pdf/studieboek.pdf` is het enige doelbestand om mee te nemen; in losse PDF's zijn de verwijzingen tussen lessen dood. Bij de afronding van Sprint 0 (stap 7) komt er een korte herhaal-PDF naast ·
                uitgesteld: Azure (Project 3) en LangGraph (Project 2); besluit na de vacaturecheck eind Project 2
Volgende stap:  de bestanden in `notes/code/` hernoemen (eigen commit, zie onder 4 hieronder), daarna deelstap 5 van 2b: de melding noemt de echte client.
                Bouwplan Sprint 0:
                1. ~~`ChatResult` in `chat()`~~ — af (6 november 2026)
                2a. ~~Eerste test met `httpx.MockTransport`~~ — af (8 november 2026); eigen spion-test erbij (24 november 2026)
                2b. ~~voorbereiding: `ruff format` en regelverwijzingen~~ — af (27 november 2026). Deelstappen (bouwuitleg in `notes/code/tests-llm_client-b*.md`):
                    1–2. ~~tests voor de vijf faalschakels met `pytest.raises`~~ — af (13 december 2026)
                    3. ~~schakel 5 strenger: lijst-antwoord en `content: null`, eerst rood~~ — af (26 december 2026)
                    4. ~~elke `except` op zijn eigen schakel~~: vangnet `httpx.RequestError` (vangt ook `ReadError`) na de specifieke `except`s, `except ValueError` alleen om `response.json()`; rondleiding deel C, sectie 6 bijwerken. Af (29 december 2026). In dezelfde commit één regel "dicht sinds" in les 02f, sectie 6 en les 02i, sectie 10
                       na de commit van deelstap 4, als aparte commit (akkoord 26 december 2026): bestanden in `notes/code/` hernoemen, zodat de naam begint met de soort en dan `__`: `bouwstap__2a-eerste-test`, `bouwstap__2b-1-geen-verbinding`, `bouwstap__2b-3-antwoord-keuren`, `bouwstap__2b-4-vangnet`, `rondleiding__llm_client-a` t/m `-d`. De zijpaden (`zijpad__...`) zijn al hernoemd op 27 december 2026. Alle verwijzingen mee (ook `scripts/controleer_links.py`), bouwstappen een eigen deel in het studieboek ná de rondleidingen, naamregel in CLAUDE.md §4
                    5. de melding noemt de echte client (`http.base_url`, `http.timeout`); de `match` van schakel 1 en 2 strenger
                    6. `"truncate": false` in de payload, met een `assert` in de spion (kan ik zelf)
                    7. de waarschuwing bij `done_reason=length` noemt `num_predict` én een vol contextvenster; test met `caplog` (fixture is nieuw: eerst een kort lesje 02j?)
                    daarna rustpunt: de stof bijwerken (akkoord 27 december 2026), in deze volgorde:
                       a. rondleiding A–D en de spiekbriefjes: stukken code bij naam noemen in plaats van met een regelnummer; de getoonde code bijwerken (deel B, sectie 4: het vangnet erbij; deel D, sectie 3: schakel 5 heeft drie controles)
                       b. één regel "dicht sinds bouwstap 2b" waar een les een gerepareerd gat beschrijft: 02h sectie 6 · 02i sectie 2 en 6, en stap 3 (melding met `base_url`). 02f sectie 6 en 02i sectie 10 gaan mee met de commit van deelstap 4
                       c. klein: 02d en 02e, sectie 7 beloven `2 passed` · 01b, stap 3 zegt dat we het inkorten later meten, maar sectie 6 heeft de meting al; in sectie 6 is de prompt 4200 tokens, want 4700 is met 500 voor het antwoord erbij
                       klaar als `controleer_links.py` 0 en 0 geeft
                3. `eval/baseline.jsonl`: 5 vragen over de vLLM-docs (vaste release-tag), met referentieantwoord en bron
                4. `src/run_baseline.py`: de meetlat; alle knoppen expliciet; resultaten naar `data/runs/` (keuze `.json` of `.jsonl` in les 04). Ollama-versie, model-ID en git-commit per run vastleggen, want dezelfde seed gaf op 25 oktober 53 en op 1 november 43 tokens. Eén Client meegeven via `client=` (zijpad 02g). Draaien met `python -m src.run_baseline`
                5. baseline draaien en beoordelen in `eval/results.md`, plus één sampling-experiment; controlepunt: kent het model vLLM al te goed?
                6. tweede route via `/v1/chat/completions` die hetzelfde `ChatResult` vult; backend via config
                7. afronden: VOORTGANG, README (titel klopt nog niet op `main`), pull request naar `main`. Vóór de pull request (hierheen verplaatst op 27 december 2026):
                    - Python-spiekbriefje in groepen ordenen; begripsblokken (ook op het fouten- en pytest-spiekbriefje) beginnen met hun kernregel
                    - korte herhaal-PDF naast het studieboek: per les de titel, de kernregel en de samenvatting, in leesvolgorde, door een script uit de lessen gehaald (nu ongeveer 3500 woorden). Les 03–05 zitten er dan ook in
                Lessen die nog komen: 03 samplingknoppen, en wat "denken" (`think`) bij een model is (vóór stap 3–5) · 04 meten met een vaste promptset, inclusief meetonzekerheid bij scores (±12 punten bij 40 vragen en 80%) · 05 de OpenAI-compatibele API (vóór stap 6)
