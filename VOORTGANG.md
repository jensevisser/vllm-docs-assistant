# VOORTGANG
Datum:          2026-11-08
Waar ben ik:    Project 1 · Sprint 0 (Een LLM aanroepen en meten) · lessen 00–02c gelezen · rondleiding `src/llm_client.py` deel A–D gelezen · **bouwstap 2a van 7 af**: eerste test met een nep-server, door mij gedraaid en groen
Wat werkt:      repo op GitHub (`vllm-docs-assistant`, branch `sprint-0-ollama-api`, SSH; nog niet gepusht sinds 7 november) ·
                `chat()` praat met Ollama via `/api/chat`, geeft een `ChatResult` terug en vertaalt fouten naar `LLMError` ·
                `tests/test_llm_client.py`: één test met `httpx.MockTransport`, groen in 0,03 s, zonder dat Ollama draait; `pythonpath = ["."]` in `pyproject.toml` ·
                studiestof als PDF om elders te lezen: `scripts/studieboek.py` bouwt `pdf/studieboek.pdf` (35 hoofdstukken in 7 delen, 135 pagina's), en de hook bouwt hem bij elke wijziging in een `.md` of in de code uit Deel 5. Mislukt dat, dan staat er `pdf/VEROUDERD.txt`. Losse PDF's alleen met de hand ·
                lessen in `notes/`, rondleidingen en bouwuitleg in `notes/code/`, spiekbriefjes in `notes/naslag/` ·
                FM-001 (Ollama kort stil in) en FM-002 (Chrome verkleint de hele PDF) vastgelegd
Open / wankel:  vier bevindingen van 1 november zitten nog **niet** in de code; ze zijn voor bouwstap 2b: `AttributeError` als het antwoord een lijst is · `except ValueError` staat te ruim om `http.post` · `httpx.RequestError` is beter dan `TransportError` als vangnet (vangt ook `DecodingError`) · de waarschuwing bij `done_reason=length` noemt altijd `num_predict`, maar een vol venster geeft hetzelfde ·
                `"truncate": false` is besloten (FM-001) maar staat nog niet in de payload van `chat()` ·
                `/v1` negeert bij Ollama `truncate`, `num_ctx` en `think: false`; dat raakt het besluit "één aanroep-interface" (§6). Besluit bij les 05, vóór bouwstap 6 ·
                FM-002: het aangrijpingspunt van de eerdere meting (86%) is niet teruggevonden; de twee die ik wél reproduceerde staan in het item ·
                de inhoudsopgave van het studieboek toont backticks letterlijk (één regel in `kop_uit()`, nog niet gedaan)
Besluiten:      domein = officiële vLLM-documentatie, vastgezet op één release-tag ·
                model `qwen3.5:9b` (`4b` voor snel testen); `think: false` meesturen, want thinking staat bij dit model standaard aan ·
                `httpx` raw-first; in Sprint 0 Ollama's eigen API, aan het eind ook `/v1/chat/completions`, beide via `ChatResult` ·
                `"truncate": false` meesturen naar `/api/chat`, zodat stil inkorten een luide 400 wordt (FM-001) ·
                tests tegen een nep-server (`httpx.MockTransport`), niet tegen de echte Ollama: schakel 4 en 5 zijn anders niet te maken, en het antwoord moet vastliggen ·
                `pdf/studieboek.pdf` is het enige doelbestand om mee te nemen; in losse PDF's zijn de verwijzingen tussen lessen dood ·
                `scripts/` staat in CLAUDE.md §6: gereedschap om de repo heen, afhankelijkheden buiten de projectomgeving ·
                Claude meldt wijzigingen in al gelezen lessen in de chat, niet alleen in de commitmelding ·
                vLLM vanaf Sprint 2, na de dunne RAG ·
                bij elke bouwstap biedt Claude een stuk aan dat ik zelf kan schrijven, nadat hij het mechanisme één keer heeft voorgedaan; ik beslis per keer (CLAUDE.md §4) ·
                Azure (Project 3) en LangGraph (Project 2) blijven open; besluit na de vacaturecheck eind Project 2 ·
                geen `Co-Authored-By` in commits
Volgende stap:  bouwstap 2b: de andere kant van de foutketen. Tests voor de vier faalschakels uit les 02c (nieuw gereedschap: testen dát er een fout komt), dan `chat()` repareren: vangnet `httpx.RequestError`, `except ValueError` smaller om `response.json()`, de melding bij `done_reason=length`, de controle op een lijst-antwoord, en `"truncate": false` in de payload.
                Bouwplan Sprint 0:
                1. ~~`ChatResult` in `chat()`~~ — af (6 november 2026)
                2a. ~~Eerste test met `httpx.MockTransport`~~ — af (8 november 2026)
                2b. tests voor de vier faalschakels + de reparaties en `"truncate": false`
                3. `eval/baseline.jsonl`: 5 vragen over de vLLM-docs (vaste release-tag), met referentieantwoord en bron
                4. `src/run_baseline.py`: de meetlat; alle knoppen expliciet; resultaten naar `data/runs/` (keuze `.json` of `.jsonl` in les 04). Ollama-versie, model-ID en git-commit per run vastleggen, want dezelfde seed gaf op 25 oktober 53 en op 1 november 43 tokens. Draaien met `python -m src.run_baseline`
                5. baseline draaien en beoordelen in `eval/results.md`, plus één sampling-experiment; controlepunt: kent het model vLLM al te goed?
                6. tweede route via `/v1/chat/completions` die hetzelfde `ChatResult` vult; backend via config
                7. afronden: VOORTGANG, README (titel klopt nog niet op `main`), pull request naar `main`
                Lessen die nog komen: 03 samplingknoppen (vóór stap 3–5) · 04 meten met een vaste promptset, inclusief meetonzekerheid bij scores (±12 punten bij 40 vragen en 80%) · 05 de OpenAI-compatibele API (vóór stap 6)
