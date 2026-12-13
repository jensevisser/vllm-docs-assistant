# VOORTGANG
Datum:          2026-12-13
Waar ben ik:    Project 1 · Sprint 0 (Een LLM aanroepen en meten) · lessen 00–02i gelezen (02g is een zijpad) · rondleiding `src/llm_client.py` deel A–D gelezen · bouwstap 2a af, inclusief mijn eigen spion-test · **bouwstap 2b: deelstap 1–2 van 7 af** (tests voor de vijf faalschakels; schakel 1 voorgedaan, schakel 2–5 zelf geschreven) · bouwuitleg 2b deel 1 gelezen; het zijpad "`with` van binnen" ligt klaar
Wat werkt:      repo op GitHub (`vllm-docs-assistant`, branch `sprint-0-ollama-api`, SSH) ·
                `chat()` praat met Ollama via `/api/chat`, geeft een `ChatResult` terug en vertaalt fouten naar `LLMError` ·
                `tests/test_llm_client.py`: zeven tests met `httpx.MockTransport`, groen in 0,03 s, zonder dat Ollama draait. Een stub (het antwoord komt goed in `ChatResult`) en een spion die ik zelf schreef (`chat()` stuurt één POST naar `/api/chat` met `stream` en `think` uit). De spion wordt rood (`KeyError: 'stream'`) als `"stream": False` verdwijnt; de stub blijft dan groen ·
                per faalschakel een test met `pytest.raises`: de soort (`LLMError`), een stuk van de melding (`match`) en de oorzaak. Elke fouttest één keer rood gezien door de bijbehorende `except` in `chat()` uit te zetten; telkens wordt precies die ene test rood (zelf gedaan, op 13 december nagemeten) ·
                `pyproject.toml`: `pythonpath = ["."]`, `testpaths = ["tests"]`, en ruff met `extend-exclude = ["notes"]` + `force-exclude = true` ·
                `src/`, `tests/` en `scripts/` zijn eenmalig geformatteerd met `ruff format` (eigen commit, alleen lange regels opgesplitst) ·
                studiestof als PDF om elders te lezen: `scripts/studieboek.py` bouwt `pdf/studieboek.pdf`, en de hook bouwt hem bij elke Write/Edit op een `.md` of op de code uit Deel 5. Mislukt dat, dan staat er `pdf/VEROUDERD.txt`. Losse PDF's alleen met de hand ·
                lessen in `notes/` (leesvolgorde bovenaan `notes/README.md`), rondleidingen en bouwuitleg in `notes/code/`, spiekbriefjes in `notes/naslag/` ·
                alle lessen en rondleidingen doorgelicht op volgorde en ontbrekende kennis (27 november): volgorde klopt; verouderde uitvoer en verwijzingen hersteld ·
                werkplek: Inter voor leestekst en JetBrains Mono voor code, in VSCodium en in het studieboek (`notes/naslag/werkplek-lettertypen.md`) ·
                elke verwijzing in de stof is een klikbare link: `scripts/controleer_links.py` zoekt kapotte links en kale verwijzingen (2 december: 0 en 0). In de PDF springen links naar code naar Deel 5 ·
                alle lessen en rondleidingen herschreven voor leesbaarheid (3 december): één gedachte per zin, hetzelfde woord voor hetzelfde ding (CLAUDE.md §2), zonder informatie te verliezen. `scripts/leesbaarheid.py` meet lange zinnen en vergelijkt een herschreven les met de vorige versie ·
                FM-001 (Ollama kort stil in) en FM-002 (Chrome verkleint de hele PDF) vastgelegd
Open / wankel:  vier bevindingen van 1 november zitten nog **niet** in de code; ze zijn voor bouwstap 2b: `AttributeError` als het antwoord een lijst is (op 27 november nagemeten) · `except ValueError` staat te ruim om `http.post` · `httpx.RequestError` is beter dan `TransportError` als vangnet (vangt ook `DecodingError`); `ReadError` komt nu nog als kale httpx-fout naar boven (nagemeten) · de waarschuwing bij `done_reason=length` noemt altijd `num_predict`, maar een vol venster geeft hetzelfde ·
                nieuw (27 november): de melding bij geen verbinding noemt de parameter `base_url` (standaard `localhost:11434`), ook als er een eigen client met een ander adres is meegegeven; meenemen in 2b ·
                rondleiding deel C, sectie 6 noemt nog `TransportError` als vangnet; bijwerken samen met de uitleg van 2b ·
                schakel 5 controleert nog niet dat er géén oorzaak is; meenemen in deelstap 3 ·
                `"truncate": false` is besloten (FM-001) maar staat nog niet in de payload van `chat()`; in 2b krijgt de spion er een `assert` bij ·
                de reparaties in 2b laten de regelnummers van `src/llm_client.py` opnieuw verschuiven; de verwijzingen in rondleiding A–D en op de spiekbriefjes in dezelfde stap bijwerken ·
                "denken" (`think`) wordt in geen enkele les uitgelegd; komt in les 03 ·
                of format-on-save in VSCodium de uitsluiting van `notes/` volgt, is nog niet gecontroleerd: `formatteren.py` openen, Ctrl+S, `git status` ·
                `/v1` negeert bij Ollama `truncate`, `num_ctx` en `think: false`; dat raakt het besluit "één aanroep-interface" (§6). Besluit bij les 05, vóór bouwstap 6 ·
                zijpad, mag blijven liggen: in de PDF springt een sectielink naar het begin van de les, niet naar de sectie · vijf links in de PDF wijzen naar iets buiten het boek (`scripts/`, de map `voorbeelden/`, het lege `src/__init__.py`) en zijn daar dood · FM-002, het aangrijpingspunt van de eerdere meting (86%) is niet teruggevonden · de inhoudsopgave van het studieboek toont backticks letterlijk (`kop_uit()`) · een eigen spiekbriefje voor regex pas als we regex zelf gebruiken (waarschijnlijk bij chunken of documentverwerking); wat de tests nodig hebben, staat op het pytest-spiekbriefje
Besluiten:      alleen projectbesluiten; werkafspraken staan in CLAUDE.md, de leesvolgorde in `notes/README.md` ·
                model `qwen3.5:9b` (`4b` voor snel testen); `think: false` meesturen, want thinking staat bij dit model standaard aan ·
                beide routes naar Ollama (`/api/chat` nu, `/v1/chat/completions` in bouwstap 6) vullen hetzelfde `ChatResult` ·
                `"truncate": false` meesturen naar `/api/chat`, zodat stil inkorten een luide 400 wordt (FM-001) ·
                tests tegen een nep-server (`httpx.MockTransport`), niet tegen de echte Ollama: schakel 4 en 5 zijn anders niet te maken, en het antwoord moet vastliggen ·
                Ruff format-on-save blijft aan; `notes/` staat buiten ruff, want ruff 0.17 formatteert ook Python-blokken in `.md` en haalt in de voorbeelden bewust uitgelijnd commentaar weg ·
                `pdf/studieboek.pdf` is het enige doelbestand om mee te nemen; in losse PDF's zijn de verwijzingen tussen lessen dood ·
                uitgesteld: Azure (Project 3) en LangGraph (Project 2); besluit na de vacaturecheck eind Project 2
Volgende stap:  deelstap 3 van 2b: schakel 5 strenger. Eerst twee tests die rood zijn: een lijst als antwoord (geeft nu een kale `AttributeError`) en `content: null` (komt er nu doorheen). Daarna de reparatie in `chat()`. Daarbij uitleggen dat Python type hints niet controleert (`data` heet een dict, maar kan een lijst zijn).
                Bouwplan Sprint 0:
                1. ~~`ChatResult` in `chat()`~~ — af (6 november 2026)
                2a. ~~Eerste test met `httpx.MockTransport`~~ — af (8 november 2026); eigen spion-test erbij (24 november 2026)
                2b. ~~voorbereiding: `ruff format` en regelverwijzingen~~ — af (27 november 2026). Deelstappen (bouwuitleg in `notes/code/tests-llm_client-b*.md`):
                    1–2. ~~tests voor de vijf faalschakels met `pytest.raises`~~ — af (13 december 2026)
                    3. schakel 5 strenger: lijst-antwoord en `content: null`, eerst rood
                    4. elke `except` op zijn eigen schakel: vangnet `httpx.RequestError` (vangt ook `ReadError`) na de specifieke `except`s, `except ValueError` alleen om `response.json()`; rondleiding deel C, sectie 6 bijwerken
                    5. de melding noemt de echte client (`http.base_url`, `http.timeout`); de `match` van schakel 1 en 2 strenger
                    6. `"truncate": false` in de payload, met een `assert` in de spion (kan ik zelf)
                    7. de waarschuwing bij `done_reason=length` noemt `num_predict` én een vol contextvenster; test met `caplog` (fixture is nieuw: eerst een kort lesje 02j?)
                    daarna rustpunt: regelverwijzingen in rondleiding A–D en op de spiekbriefjes, `controleer_links.py` 0 en 0
                3. `eval/baseline.jsonl`: 5 vragen over de vLLM-docs (vaste release-tag), met referentieantwoord en bron
                4. `src/run_baseline.py`: de meetlat; alle knoppen expliciet; resultaten naar `data/runs/` (keuze `.json` of `.jsonl` in les 04). Ollama-versie, model-ID en git-commit per run vastleggen, want dezelfde seed gaf op 25 oktober 53 en op 1 november 43 tokens. Eén Client meegeven via `client=` (zijpad 02g). Draaien met `python -m src.run_baseline`
                5. baseline draaien en beoordelen in `eval/results.md`, plus één sampling-experiment; controlepunt: kent het model vLLM al te goed?
                6. tweede route via `/v1/chat/completions` die hetzelfde `ChatResult` vult; backend via config
                7. afronden: VOORTGANG, README (titel klopt nog niet op `main`), pull request naar `main`
                Lessen die nog komen: 03 samplingknoppen, en wat "denken" (`think`) bij een model is (vóór stap 3–5) · 04 meten met een vaste promptset, inclusief meetonzekerheid bij scores (±12 punten bij 40 vragen en 80%) · 05 de OpenAI-compatibele API (vóór stap 6)
