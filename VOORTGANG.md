# VOORTGANG
Datum:          2026-11-27
Waar ben ik:    Project 1 · Sprint 0 (Een LLM aanroepen en meten) · lessen 00–02f gelezen, zijpad 02g gelezen · rondleiding `src/llm_client.py` deel A–D gelezen · bouwstap 2a af, inclusief mijn eigen spion-test · **bouwstap 2b: voorbereiding af** (`ruff format` en regelverwijzingen) · **les 02h geschreven, nog te lezen**
Wat werkt:      repo op GitHub (`vllm-docs-assistant`, branch `sprint-0-ollama-api`, SSH) ·
                `chat()` praat met Ollama via `/api/chat`, geeft een `ChatResult` terug en vertaalt fouten naar `LLMError` ·
                `tests/test_llm_client.py`: twee tests met `httpx.MockTransport`, groen in 0,03 s, zonder dat Ollama draait. Een stub (het antwoord komt goed in `ChatResult`) en een spion die ik zelf schreef (`chat()` stuurt één POST naar `/api/chat` met `stream` en `think` uit). De spion wordt rood (`KeyError: 'stream'`) als `"stream": False` verdwijnt; de stub blijft dan groen ·
                `pyproject.toml`: `pythonpath = ["."]`, `testpaths = ["tests"]`, en ruff met `extend-exclude = ["notes"]` + `force-exclude = true` ·
                `src/`, `tests/` en `scripts/` zijn eenmalig geformatteerd met `ruff format` (eigen commit, alleen lange regels opgesplitst) ·
                studiestof als PDF om elders te lezen: `scripts/studieboek.py` bouwt `pdf/studieboek.pdf`, en de hook bouwt hem bij elke Write/Edit op een `.md` of op de code uit Deel 5. Mislukt dat, dan staat er `pdf/VEROUDERD.txt`. Losse PDF's alleen met de hand ·
                lessen in `notes/` (leesvolgorde bovenaan `notes/README.md`), rondleidingen en bouwuitleg in `notes/code/`, spiekbriefjes in `notes/naslag/` ·
                alle lessen en rondleidingen doorgelicht op volgorde en ontbrekende kennis (27 november): volgorde klopt; verouderde uitvoer en verwijzingen hersteld ·
                werkplek: Inter voor leestekst en JetBrains Mono voor code, in VSCodium en in het studieboek (`notes/naslag/werkplek-lettertypen.md`) ·
                FM-001 (Ollama kort stil in) en FM-002 (Chrome verkleint de hele PDF) vastgelegd
Open / wankel:  vier bevindingen van 1 november zitten nog **niet** in de code; ze zijn voor bouwstap 2b: `AttributeError` als het antwoord een lijst is (op 27 november nagemeten) · `except ValueError` staat te ruim om `http.post` · `httpx.RequestError` is beter dan `TransportError` als vangnet (vangt ook `DecodingError`); `ReadError` komt nu nog als kale httpx-fout naar boven (nagemeten) · de waarschuwing bij `done_reason=length` noemt altijd `num_predict`, maar een vol venster geeft hetzelfde ·
                nieuw (27 november): de melding bij geen verbinding noemt de parameter `base_url` (standaard `localhost:11434`), ook als er een eigen client met een ander adres is meegegeven; meenemen in 2b ·
                rondleiding deel C, sectie 6 noemt nog `TransportError` als vangnet; bijwerken samen met de uitleg van 2b ·
                `"truncate": false` is besloten (FM-001) maar staat nog niet in de payload van `chat()`; in 2b krijgt de spion er een `assert` bij ·
                de reparaties in 2b laten de regelnummers van `src/llm_client.py` opnieuw verschuiven; de verwijzingen in rondleiding A–D en op de spiekbriefjes in dezelfde stap bijwerken ·
                "denken" (`think`) wordt in geen enkele les uitgelegd; komt in les 03 ·
                of format-on-save in VSCodium de uitsluiting van `notes/` volgt, is nog niet gecontroleerd: `formatteren.py` openen, Ctrl+S, `git status` ·
                `/v1` negeert bij Ollama `truncate`, `num_ctx` en `think: false`; dat raakt het besluit "één aanroep-interface" (§6). Besluit bij les 05, vóór bouwstap 6 ·
                zijpad, mag blijven liggen: FM-002, het aangrijpingspunt van de eerdere meting (86%) is niet teruggevonden · de inhoudsopgave van het studieboek toont backticks letterlijk (`kop_uit()`)
Besluiten:      domein = officiële vLLM-documentatie, vastgezet op één release-tag ·
                model `qwen3.5:9b` (`4b` voor snel testen); `think: false` meesturen, want thinking staat bij dit model standaard aan ·
                `httpx` raw-first; in Sprint 0 Ollama's eigen API, aan het eind ook `/v1/chat/completions`, beide via `ChatResult` ·
                `"truncate": false` meesturen naar `/api/chat`, zodat stil inkorten een luide 400 wordt (FM-001) ·
                tests tegen een nep-server (`httpx.MockTransport`), niet tegen de echte Ollama: schakel 4 en 5 zijn anders niet te maken, en het antwoord moet vastliggen ·
                lessen: begrip in de les, opzoekdetails op het spiekbriefje, kernregel in één zin bovenaan; vervolgvragen eerst labelen als "nu nodig" of "zijpad"; een les die door vragen groeit, splitst Claude zelf (CLAUDE.md §3) ·
                leesvolgorde 02d → 02e → 02f → uitleg bouwstap 2a → 02h → bouwstap 2b; 02g is een zijpad ·
                Ruff format-on-save blijft aan; `notes/` staat buiten ruff, want ruff 0.17 formatteert ook Python-blokken in `.md` en haalt in de voorbeelden bewust uitgelijnd commentaar weg ·
                in tests op een fout: `pytest.raises(LLMError, match=<stuk zonder ( ) of ?>)`, en de oorzaak ná het blok controleren (les 02h) ·
                `pdf/studieboek.pdf` is het enige doelbestand om mee te nemen; in losse PDF's zijn de verwijzingen tussen lessen dood ·
                `scripts/` staat in CLAUDE.md §6: gereedschap om de repo heen, afhankelijkheden buiten de projectomgeving ·
                Claude meldt wijzigingen in al gelezen lessen in de chat, niet alleen in de commitmelding ·
                vLLM vanaf Sprint 2, na de dunne RAG ·
                bij elke bouwstap biedt Claude een stuk aan dat ik zelf kan schrijven, nadat hij het mechanisme één keer heeft voorgedaan; ik beslis per keer (CLAUDE.md §4) ·
                Azure (Project 3) en LangGraph (Project 2) blijven open; besluit na de vacaturecheck eind Project 2 ·
                geen `Co-Authored-By` in commits
Volgende stap:  les 02h lezen (`notes/02h-testen-dat-er-een-fout-komt.md`) en het voorbeeld draaien. 02h is de eerste les in de nieuwe toon (CLAUDE.md §2, "collega aan de werkbank"); zeggen of die beter werkt. Bij "door": een bouwplan voor 2b in deelstappen, met elk één nieuw idee. Claude doet schakel 1 voor en legt daarbij `with` uit; schakel 2–5 kan ik zelf schrijven.
                Bouwplan Sprint 0:
                1. ~~`ChatResult` in `chat()`~~ — af (6 november 2026)
                2a. ~~Eerste test met `httpx.MockTransport`~~ — af (8 november 2026); eigen spion-test erbij (24 november 2026)
                2b. ~~voorbereiding: `ruff format` en regelverwijzingen~~ — af (27 november 2026). Daarna: tests voor de vijf faalschakels met `pytest.raises` · de reparaties, elk met een test die eerst rood is (lijst-antwoord, `ReadError` via vangnet `httpx.RequestError`, `except ValueError` smaller, adres in de melding) · `"truncate": false` in de payload met een `assert` in de spion · de waarschuwing bij `done_reason=length` (een logregel, ander gereedschap: eigen deelstap)
                3. `eval/baseline.jsonl`: 5 vragen over de vLLM-docs (vaste release-tag), met referentieantwoord en bron
                4. `src/run_baseline.py`: de meetlat; alle knoppen expliciet; resultaten naar `data/runs/` (keuze `.json` of `.jsonl` in les 04). Ollama-versie, model-ID en git-commit per run vastleggen, want dezelfde seed gaf op 25 oktober 53 en op 1 november 43 tokens. Eén Client meegeven via `client=` (zijpad 02g). Draaien met `python -m src.run_baseline`
                5. baseline draaien en beoordelen in `eval/results.md`, plus één sampling-experiment; controlepunt: kent het model vLLM al te goed?
                6. tweede route via `/v1/chat/completions` die hetzelfde `ChatResult` vult; backend via config
                7. afronden: VOORTGANG, README (titel klopt nog niet op `main`), pull request naar `main`
                Lessen die nog komen: 03 samplingknoppen, en wat "denken" (`think`) bij een model is (vóór stap 3–5) · 04 meten met een vaste promptset, inclusief meetonzekerheid bij scores (±12 punten bij 40 vragen en 80%) · 05 de OpenAI-compatibele API (vóór stap 6)
