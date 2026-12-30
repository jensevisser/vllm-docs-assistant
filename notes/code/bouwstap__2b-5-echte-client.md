# Bouwstap 2b, deel 5 — De melding noemt de echte Client

**Kernregel: een foutmelding hoort te zeggen wat er echt gebruikt is, niet wat er in de instellingen stond.**

## 1. Inleiding

**Waar we zijn:** bouwstap 2b, deelstap 5 van 7.

```
  bouwstap 2b
    1  schakel 1: geen verbinding                         (af)
    2  schakel 2–5: dezelfde vorm                         (af, jij schreef ze)
    3  schakel 5 strenger                                 (af, gat 2 van jou)
    4  elke except op zijn eigen schakel                  (af, gat 2 van jou)
    5  de melding noemt de echte client                   ← dit bestand
    6  "truncate": false in de payload
    7  de waarschuwing bij done_reason=length
```

In deel 4 kreeg elke fout de melding die bij hem hoort. Nu kijken we wat er ín die meldingen staat. Bij twee ervan klopt een gegeven niet: het adres en de wachttijd.

Het adres doe ik voor. De wachttijd is voor jou, en die gaat op dezelfde manier.

**Wat je al weet:**
- `chat()` maakt zelf een Client, of gebruikt die van jou: `http = client or httpx.Client(...)`, [rondleiding deel A](rondleiding__llm_client-a.md);
- in een test geven we altijd een eigen Client mee, met de nep-server erin: [les 02e](../02e-de-nep-server.md);
- `match` is een zoekpatroon: [les 02h](../02h-testen-dat-er-een-fout-komt.md).

**Na dit deel kun je:**
- uitleggen waarom een melding een verkeerd adres kan noemen, terwijl de code verder goed werkt;
- in een test een waarde kiezen die een toevallig groen uitsluit;
- zelf de melding over de timeout repareren.

**Nieuwe begrippen: geen.** Ook geen nieuwe Python-constructie.

## 2. Het probleem: twee meldingen die niet kloppen

Een voorbeeldbestand roept `chat()` twee keer aan met een eigen Client. Eerst op een adres waar niemand luistert, dan bij een server die opneemt en verder zwijgt. Het zet de melding naast het echte adres en een stopwatch.

Zo zag dat eruit vóór deze deelstap (echt gedraaid):

```
Niemand thuis
  echt adres   : http://localhost:18080
  echt gewacht : 0.0 s
  chat() meldt : Geen verbinding met Ollama op http://localhost:11434; draait de server?
Neemt op, maar zwijgt
  echt adres   : http://127.0.0.1:39987
  echt gewacht : 5.0 s
  chat() meldt : Timeout na 120.0 s (koude start? model te groot?)
```

De eerste stuurt je naar poort 11434, terwijl hij 18080 belde. De tweede beweert dat hij twee minuten wachtte, terwijl het er vijf seconden waren.

**Hoe komt dat?** `chat()` heeft eigen parameters, `base_url` en `timeout`. Daar maakt hij een Client mee, maar alleen als jij er geen meegeeft. Geef je er wel een, dan doen die twee parameters niets meer. Ze houden gewoon hun standaardwaarde, en juist die stond in de melding.

Bij de timeout is dat gemeen. Een `httpx.Client` zonder `timeout=` wacht namelijk maar 5 seconden. In bouwstap 4 geeft de meetlat zijn eigen Client mee. Vergeet je daar de timeout, dan breekt elke vraag af die langer dan 5 seconden duurt. Dat is er zo een, want alleen al de koude start duurt tot ongeveer 4 ([les 02b, stap 5](../02b-streaming-en-timeouts.md#stap-5--de-koude-start)).

En de melding zegt dan dat 120 seconden niet genoeg was. Dan ga je een kleiner model zoeken, terwijl je een instelling mist.

[Les 02i](../02i-de-gevangen-fout-en-zijn-oorzaak.md) wees het adres al aan. De timeout kwam pas boven toen ik dit naging.

## 3. De test, eerst rood

De test van schakel 1 bestaat al. Hij was groen, ook met het verkeerde adres, want hij zocht alleen naar `"Geen verbinding"`. Er komt dus geen test bij. De test die er is, wordt strenger:

```python
    client = httpx.Client(
        transport=httpx.MockTransport(nep_ollama),
        base_url="http://nep-ollama",
    )
    with pytest.raises(
        LLMError, match="Geen verbinding met Ollama op http://nep-ollama"
    ) as excinfo:
```

Vóór de reparatie (echt gedraaid, ingekort):

```
E   AssertionError: Regex pattern did not match.
E     Expected regex: 'Geen verbinding met Ollama op http://nep-ollama'
E     Actual message: 'Geen verbinding met Ollama op http://localhost:11434; draait de server?'
...
========================= 1 failed, 10 passed in 0.06s =========================
```

Rood om de goede reden: de soort klopt, de melding klopt, alleen het adres niet.

**Waarom `nep-ollama` hier zo goed werkt.** Dat adres is nergens een standaardwaarde. Staat het in de melding, dan kan het maar van één plek komen: onze Client. Had de test `http://localhost:11434` gebruikt, dan was hij groen geweest, ook mét de fout.

Dat geldt breder: **kies in een test een waarde die nergens de standaard is.** Dan kan hij niet per ongeluk kloppen.

## 4. De reparatie

In `chat()`, bij `except httpx.ConnectError`, verandert één woord:

```python
        raise LLMError(
            f"Geen verbinding met Ollama op {http.base_url}; draait de server?"
        ) from e
```

Er stond `{base_url}`, de parameter van `chat()`. Nu staat er `{http.base_url}`, en `http` is de Client die echt belde. Een Client onthoudt wat je hem meegaf, en met een punt vraag je het terug.

Dit klopt in beide gevallen. Gaf je een Client mee, dan is `http` die van jou. Gaf je er geen, dan is `http` de Client die `chat()` zelf maakte, met `base_url` erin.

De Client is op dat moment nog open, maar ook als hij dicht was, had je dit kunnen vragen. Het is alleen een gegeven dat hij bewaart.

Na de reparatie: `11 passed` (echt gedraaid). Nog steeds elf, want er kwam geen test bij.

## 5. Analogie

Op een certificaat noteer je de spanning die je gemeten hebt, niet de stand van de draaiknop op de voeding. Meestal zijn die twee gelijk. Het verschil telt juist als er iets mis is, en dan heb je de melding nodig.

Waar de vergelijking ophoudt: `http.base_url` is geen meting. Het blijft een instelling, maar wel die van het apparaat dat echt aan de draad hing.

## 6. Zelf proberen

```bash
uv run pytest -v
```

Verwacht: `11 passed`.

```bash
uv run python -m notes.code.voorbeelden.klopt_de_melding
```

Dit duurt ongeveer 5 seconden, en Ollama hoeft niet te draaien. Bij *Niemand thuis* hoort het adres nu te kloppen: twee keer `18080`. Bij *Neemt op, maar zwijgt* staat nog steeds `120.0 s`. Dat is jouw deel. Het poortnummer is daar bij jou anders dan in sectie 2, want dat wordt elke keer opnieuw gekozen.

Hoe [het bestand](voorbeelden/klopt_de_melding.py) een server nabootst, hoef je niet te kennen. Het gaat om de uitvoer.

## 7. Zelf schrijven: de timeout

Dezelfde twee stappen, nu voor schakel 2.

**Stap 1: de test strenger**, in `test_schakel_2_Het_duurt_te_lang_voor_er_antwoord_komt`.

| Wat | Invullen |
|---|---|
| de nep-Client | een regel erbij, onder `base_url`: `timeout=3.0,` |
| `match` | `"Timeout na 3.0 s"` |

Waarom 3.0? De standaard van `chat()` is 120, en die van httpx is 5. Met 3 kan de test niet per ongeluk kloppen.

**Stap 2: eerst rood.** Draai hem vóór je `chat()` aanraakt. Bij `Actual message` hoor je `Timeout na 120.0 s` te zien.

**Stap 3: de reparatie**, in `chat()` bij `except httpx.TimeoutException`. Let op één verschil met het adres. Een Client bewaart zijn timeout niet als één getal, maar als een pakketje van vier. Met `{http.timeout}` krijg je dan dit (echt gedraaid):

```
Timeout na Timeout(timeout=3.0) s
```

Je hebt er één van nodig: `http.timeout.read`, de tijd die hij op antwoord wacht. De andere drie staan op het [httpx-spiekbriefje](../naslag/httpx-spiekbriefje.md#heen-httpxrequest).

**Stap 4: controleren.** Verwacht `11 passed`. Draai daarna `klopt_de_melding` nog eens. Bij *Neemt op, maar zwijgt* hoort de melding dan `5.0 s` te noemen, net als de stopwatch. In een kopie heb ik dit nagelopen, en daar klopte het.

Ruff knipt de regel bij het opslaan in drieën, omdat hij te lang wordt. Dat hoort zo.

**Eén grens blijft over.** Geef je een Client met vier verschillende tijden, en duurt het *verbinden* te lang, dan noemt de melding toch de leestijd. Wij geven steeds één getal, en dat geldt voor alle vier. Dus dat laten we zo.

**Speelopdracht** (optioneel, na stap 4): geef in [`klopt_de_melding.py`](voorbeelden/klopt_de_melding.py) de tweede Client `timeout=2.0` mee. Let op de stopwatch en op de melding.

**Zo is het geworden** (jij schreef het, 30 december 2026):

```python
    except httpx.TimeoutException as e:
        raise LLMError(
            f"Timeout na {http.timeout.read} s (koude start? model te groot?)"
        ) from e
```

En `klopt_de_melding` geeft nu bij de zwijgende server (echt gedraaid):

```
  echt gewacht : 5.0 s
  chat() meldt : Timeout na 5.0 s (koude start? model te groot?)
```

## 8. Samenvatting

**Kern:** geef je `chat()` een eigen Client mee, dan doen `base_url` en `timeout` van `chat()` niets meer. Een melding die toch die parameters noemt, stuurt je de verkeerde kant op. Vraag het dus aan de Client zelf: `http.base_url` en `http.timeout.read`.

**Knoppen:** `client=` meegeven of niet · `timeout=` op je eigen Client (zonder is het 5 seconden).

**Foutmodi:**
- een melding met de instelling in plaats van wat er echt gebruikt is: je zoekt op het verkeerde adres;
- een test die alleen het begin van de melding controleert: groen, ook als het gegeven erin niet klopt;
- een testwaarde die ook de standaardwaarde is: groen bij toeval.

## 9. Wat nu

Deelstap 6: `"truncate": false` meesturen, zodat Ollama een te lange prompt weigert in plaats van stil inkort.
