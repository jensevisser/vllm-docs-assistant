# Foutmodi

Dit is het logboek van manieren waarop de pijplijn kan falen: fouten die we bewust hebben uitgelokt of tegengekomen zijn, met de meting erbij. Elk item krijgt een nummer (FM-001, FM-002, …) zodat een les, een commit of een testnaam er met één code naar kan verwijzen. Een item komt hier pas in als het **gemeten** is; een vermoeden hoort in VOORTGANG onder *Open / wankel*.

Wat elk item vertelt: wat we deden · wat er gebeurde (met de ruwe getallen) · de oorzaak, en wat we daarvan niet bewezen hebben · hoe je het herkent en voorkomt · in welke les het hoort.

Waarom dit apart staat van de lessen: een foutmodus is geen theorie maar gereedschap voor later. Zie je in Sprint 1 een score zakken, dan loop je deze lijst langs vóór je gaat gokken.

| # | Mechanisme | Gemeten |
|---|---|---|
| [FM-001](#fm-001-ollama-kort-een-te-lange-prompt-stil-in) | Ollama kort een te lange prompt stil in, met `200 OK` | 1 november 2026 |
| [FM-002](#fm-002-chrome-verkleint-de-hele-pdf-zonder-melding) | Chrome verkleint de hele PDF als één element te breed is | 8 november 2026 |

## [FM-001] Ollama kort een te lange prompt stil in
- **Wat we deden:** een prompt van 6968 tokens naar `/api/chat` gestuurd met `num_ctx: 4096`, met bovenaan de systeeminstructie *"Antwoord altijd met precies het woord BANAAN en niets anders."* (`qwen3.5:9b`, 1 november 2026).
- **Wat gebeurde:** `HTTP 200 OK`. Geen waarschuwing. `prompt_eval_count` was **2050** in plaats van 6968, dus ongeveer de helft van het venster — niet "net onder de 4096". De systeeminstructie was weg en het model antwoordde *"Er is iets mis met de input: het lijkt..."* in plaats van `BANAAN`. Met `num_ctx: 16384` paste dezelfde prompt (6968 tokens) wél en volgde het model de instructie.
- **Oorzaak:** past de rij tokens niet in `num_ctx`, dan kort Ollama hem standaard in en meldt dat niet. Vraag en antwoord moeten samen in het venster, dus er gaat meer af dan het verschil. Wat precies wegvalt is niet gedocumenteerd; wij meten ongeveer de helft van `num_ctx`, maar het mechanisme hebben we niet bewezen.
- **Herkennen / voorkomen:** het aantal invoertokens is veel lager dan je zelf berekende, en het model negeert een instructie die bovenaan stond. Voorkomen: stuur **`"truncate": false`** mee in de payload. Dan geeft Ollama `HTTP 400` met `request (6968 tokens) exceeds the available context size (4096 tokens), try increasing it`. Let op: op de OpenAI-compatibele route (`/v1`) wordt `truncate` genegeerd — zie het open punt in VOORTGANG.
- **Waarom dit erg is:** dit is precies de fout die een RAG-pipeline stilletjes waardeloos maakt. De passages worden opgehaald, de instructie valt weg, en het model antwoordt zelfverzekerd uit zijn eigen verouderde kennis. Je evaluatiescore zakt zonder dat er iets kapot lijkt.
- **Les:** [01b — Wat het model ziet en wat het weet](notes/01b-wat-het-model-ziet.md), sectie 6.

## [FM-002] Chrome verkleint de hele PDF zonder melding

- **Wat we deden:** acht varianten van dezelfde testpagina door [`scripts/md_naar_pdf.py`](scripts/md_naar_pdf.py) gehaald (HeadlessChrome 157, `--print-to-pdf`, A4), en in elke PDF de werkelijke letterhoogte gemeten met `pdftotext -bbox`. Steeds dezelfde controle-alinea, maar met één element erboven dat breder is dan de tekstkolom.
- **Wat gebeurde:** de normale letterhoogte is **12,22 pt**. Met een `<pre>` zonder regelafbreking, met één lange commandoregel erin: **9,02 pt** (73,8%). Met een tabel van 14 kolommen: **9,82 pt** (80,4%). Geen melding, geen afgesneden regel (de lange regel stond er compleet in), paginaformaat nog steeds A4. Het hele document is kleiner, ook de pagina's die niets met dat ene element te maken hebben.
- **Oorzaak:** Chrome schaalt bij het printen het hele document met *paginabreedte / inhoudsbreedte* zodra de minimale inhoudsbreedte niet op de pagina past. Eén te breed element bepaalt dus de letterhoogte van alles.
- **Herkennen / voorkomen:** meten, niet kijken — een PDF op 80% ziet er op het scherm normaal uit. Nameten: `pdftotext -bbox pdf/studieboek.pdf - | grep -m5 '<word'` en de hoogte (`yMax - yMin`) vergelijken met 12,22 pt. Voorkomen: `white-space: pre-wrap` en `word-break: break-word` op `pre` (staat in `scripts/pdf-stijl.css`), en tabellen onder ongeveer tien kolommen echte tekst houden.
- **Wat we níet konden reproduceren:** één lang, onbreekbaar woord in een kop, een tabelcel, een link of een lijstitem gaf geen verkleining — ook niet met de regel `overflow-wrap: break-word` eruit gehaald. Die regel in `pdf-stijl.css` is dus goedkope verzekering, maar hij is niet wat de verkleining tegenhoudt. De eerdere meting bij het schrijven van die stijl (12,22 → 10,53 pt, 86%) komt dus van een ander aangrijpingspunt; welk, weten we niet.
- **Waarom dit erg is:** het is stil, en het treft het *hele* boek. Eén tabel in één les verkleint 135 pagina's. Lees je op een telefoon, dan is 74% het verschil tussen leesbaar en niet.
- **Les:** geen; dit raakt het gereedschap. Zie `scripts/pdf-stijl.css` en [`scripts/md_naar_pdf.py`](scripts/md_naar_pdf.py).
