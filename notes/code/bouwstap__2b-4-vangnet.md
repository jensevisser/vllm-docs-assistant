# Bouwstap 2b, deel 4 — Elke `except` op zijn eigen schakel

**Kernregel: zet een `except` alleen om de regel waar zijn fout vandaan kan komen, en zet het vangnet voor de rest als laatste.**

## 1. Inleiding

**Waar we zijn:** bouwstap 2b, deelstap 4 van 7.

```
  bouwstap 2b
    1  schakel 1: geen verbinding                         (af)
    2  schakel 2–5: dezelfde vorm                         (af, jij schreef ze)
    3  schakel 5 strenger                                 (af, gat 2 van jou)
    4  elke except op zijn eigen schakel                  ← dit bestand
    5  de melding noemt de echte client
    6  "truncate": false in de payload
    7  de waarschuwing bij done_reason=length
```

In deel 3 keurden we het antwoord strenger. Nu gaan we een stukje terug in de keten, naar de vier `except`-regels. Daar zitten ook twee gaten in. Het ene laat te veel door, het andere pakt te veel op.

We werken weer in dezelfde volgorde: eerst een test die rood is, dan de reparatie. Gat 1 doe ik voor, gat 2 is voor jou.

**Wat je al weet:**
- Python loopt de `except`-regels van boven naar beneden langs, en de eerste die past, wint: [rondleiding deel B, sectie 4](rondleiding__llm_client-b.md#4-in-onze-code-regels-5268);
- een `except` vangt een soort én alles wat ervan erft: [deel C, sectie 3](rondleiding__llm_client-c.md#3-een-eigen-soort-fout-maken-nieuwe-constructie);
- op welk station een fout ontstaat: [les 02f, stap 5](../02f-httpx-van-dichtbij.md#stap-5--waar-elke-fout-ontstaat);
- eerst rood, dan repareren: [deel 3](bouwstap__2b-3-antwoord-keuren.md#4-de-test-eerst-rood).

**Na dit deel kun je:**
- uitleggen wat een vangnet is, en waarom het onderaan hoort;
- aanwijzen wanneer een `except` te ruim staat;
- zelf de `except ValueError` op zijn plek zetten.

**Nieuwe begrippen (2):** het vangnet, en een smal `try`-blok. Geen nieuwe Python-constructie.

Open [`src/llm_client.py`](../../src/llm_client.py) en [`tests/test_llm_client.py`](../../tests/test_llm_client.py) ernaast. De reparatie staat op regel 64–65, de nieuwe test op regel 201–215.

## 2. Het probleem: twee gaten

Ik heb `chat()` een paar storingen voorgeschoteld. De eerste twee met een echt servertje dat de verbinding verbreekt, de rest met een verkeerde instelling. Zo reageerde `chat()` vóór deze deelstap (echt gedraaid):

| Wat er gebeurt | `chat()` deed |
|---|---|
| de verbinding wordt hard verbroken | kale `ReadError` |
| de server hangt netjes op, maar het antwoord is niet compleet | kale `RemoteProtocolError` |
| `base_url="localhost:11434"`, dus `http://` vergeten | kale `UnsupportedProtocol` |
| `temperature` is geen geldig getal | `LLMError: Antwoord is geen geldige JSON (stream per ongeluk aan?)` |

**Gat 1: er glipt iets langs.** De bovenste drie komen kaal naar boven. Dat is het gat uit [deel C, sectie 6](rondleiding__llm_client-c.md#6-wat-chat-nog-níet-opvangt). De meetlat vangt straks alleen `LLMError`. Herstart Ollama bij vraag 17, dan stopt de hele run.

**Gat 2: de verkeerde melding.** De onderste rij is wél een `LLMError`, maar hij liegt. Er is helemaal geen antwoord. Er is zelfs nog niets verstuurd.

Dit is dezelfde fout als in [les 02f, sectie 6](../02f-httpx-van-dichtbij.md#6-waar-het-misgaat), waar een ontbrekend adres als JSON-probleem werd gemeld.

Twee gaten, één oorzaak: de `except`-regels passen niet precies op hun schakels.

## 3. Gat 1: de test, eerst rood

```python
def test_vangnet_verbinding_valt_weg() -> None:                                  # regel 201
    """Vangnet: valt de verbinding weg, dan wordt dat een LLMError, met de ReadError als oorzaak."""

    def nep_ollama(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadError("[Errno 104] Connection reset by peer", request=request)

    client = httpx.Client(
        transport=httpx.MockTransport(nep_ollama),
        base_url="http://nep-ollama",
    )
    with pytest.raises(LLMError, match="Verzoek aan Ollama mislukt") as excinfo:  # regel 211
        chat("qwen3.5:9b", [{"role": "user", "content": "zeg hallo"}], client=client)
    client.close()

    assert isinstance(excinfo.value.__cause__, httpx.ReadError)                  # regel 215
```

Dit is de vorm van schakel 1 en 2: de nep-server antwoordt niet, maar gooit de fout die het echte transport zou gooien. De tekst `[Errno 104] Connection reset by peer` heb ik overgenomen van een echte verbroken verbinding.

De melding op regel 211 bestond nog niet in `chat()`. Die gaat de reparatie maken.

Vóór de reparatie (echt gedraaid, ingekort):

```
tests/test_llm_client.py .........F                                      [100%]
...
>       raise httpx.ReadError("[Errno 104] Connection reset by peer", request=request)
E       httpx.ReadError: [Errno 104] Connection reset by peer

tests/test_llm_client.py:205: ReadError
...
FAILED tests/test_llm_client.py::test_vangnet_verbinding_valt_weg - httpx.Rea...
========================= 1 failed, 9 passed in 0.10s ==========================
```

Rood om de goede reden. We wilden een `LLMError`, en er kwam een kale `ReadError`.

## 4. De reparatie: een vangnet

```python
    except httpx.TimeoutException as e:                                          # regel 56
        raise LLMError(f"Timeout na {timeout} s (koude start? model te groot?)") from e
    except httpx.ConnectError as e:                                              # regel 58
        raise LLMError(
            f"Geen verbinding met Ollama op {base_url}; draait de server?"
        ) from e
    except httpx.HTTPStatusError as e:                                           # regel 62
        raise LLMError(f"HTTP {e.response.status_code}: {e.response.text}") from e
    except httpx.RequestError as e:                                              # regel 64, nieuw
        raise LLMError(f"Verzoek aan Ollama mislukt ({type(e).__name__}: {e})") from e
```

Twee regels erbij, 64 en 65. Om te zien waarom juist `RequestError`, heb je de stamboom van httpx nodig (uit httpx 0.28.1 zelf gehaald, ingekort):

```
HTTPError
 ├─ RequestError                 ← ons vangnet: deze, en alles eronder
 │   ├─ TransportError
 │   │   ├─ TimeoutException     ← heeft zijn eigen except (ReadTimeout, ConnectTimeout, ...)
 │   │   ├─ NetworkError
 │   │   │   ├─ ConnectError     ← heeft zijn eigen except
 │   │   │   └─ ReadError
 │   │   ├─ ProtocolError
 │   │   │   └─ RemoteProtocolError
 │   │   └─ UnsupportedProtocol
 │   └─ DecodingError
 └─ HTTPStatusError              ← heeft zijn eigen except, valt buiten het vangnet
```

`RequestError` is de stamvader van alles wat er bij een verzoek mis kan gaan. Eén `except` op die plek vangt de hele tak. Ook soorten waar ik nu niet aan denk, of die een latere versie van httpx erbij maakt.

Dat noem ik het **vangnet**: een brede `except` ná de specifieke, voor alles waar geen eigen regel voor is.

**De melding.** De andere meldingen doen een gok: "draait de server?". Het vangnet kan dat niet, want het weet niet wat het opvangt. Dus zegt het eerlijk alleen wat er binnenkwam: de soort en de tekst.

De soort komt uit `type(e).__name__`. `type(e)` is de class van de fout, en `.__name__` is de naam daarvan als tekst: `"ReadError"`.

Na de reparatie: `10 passed` (echt gedraaid).

## 5. Waarom het vangnet onderaan hoort

Kijk nog eens naar de stamboom. Een `ConnectError` ís ook een `RequestError`. Hij past dus op twee `except`-regels, en dan beslist de volgorde.

Het voorbeeld [`voorbeelden/welke_except_vangt.py`](voorbeelden/welke_except_vangt.py) gooit zes httpx-fouten door twee functies. Dezelfde drie `except`-regels, alleen staat het vangnet één keer onderaan en één keer bovenaan. De uitvoer noemt de `except` die won (echt gedraaid):

```
de fout               vangnet onderaan    vangnet bovenaan
ReadTimeout           TimeoutException    RequestError
ConnectError          ConnectError        RequestError
ReadError             RequestError        RequestError
RemoteProtocolError   RequestError        RequestError
UnsupportedProtocol   RequestError        RequestError
DecodingError         RequestError        RequestError
```

Links krijgt elke fout zijn eigen melding, en het net vangt de rest. Rechts vangt het net alles, en de andere twee komen nooit meer aan de beurt. Python waarschuwt daar niet voor.

## 6. Knoppen en keuzes

**`RequestError` of `TransportError`?** In [deel C](rondleiding__llm_client-c.md) stond eerst `TransportError`. Die zit één tak lager en mist `DecodingError`: een antwoord dat ingepakt binnenkomt en niet uit te pakken is. Zo'n antwoord past ook bij "verzoek mislukt". Daarom een tak hoger.

**Waarom niet meteen `except Exception`?** Dan vang je ook je eigen tikfouten. Een `NameError` in `chat()` wordt dan "Verzoek aan Ollama mislukt", en de meetlat gaat vrolijk door met de volgende vraag. Het net hoort zo breed te zijn als httpx, niet breder.

**Hoe breed mag een `except` zijn?** Dat heeft twee kanten. *Welke soort* vang je, en *om welke regels* staat het `try`-blok? Gat 1 ging over de soort: die was te smal. Gat 2 gaat over de regels: dat zijn er te veel.

## 7. Analogie

In een schakelkast heeft elke groep zijn eigen automaat, en daarvoor zit de hoofdzekering. Gaat er in de keuken iets mis, dan valt de keukengroep uit en weet je waar je moet zoeken. De hoofdzekering is er voor wat de groepen niet afvangen.

Zo staan ook onze `except`-regels: per schakel een automaat, met `RequestError` als hoofdzekering.

Waar de vergelijking ophoudt: bij zekeringen zorgen de waardes ervoor dat de groep eerst uitvalt. In Python bestaat dat niet. Alleen de volgorde in het bestand telt. Zet je de hoofdzekering bovenaan, dan valt die altijd als eerste.

## 8. Zelf proberen

```bash
uv run pytest -v
```

Verwacht: `10 passed`. Heb je sectie 9 al gedaan, dan `11 passed`.

```bash
uv run python notes/code/voorbeelden/welke_except_vangt.py
```

De uitvoer staat in sectie 5.

**Zelf een verbinding laten wegvallen.** Dit is de leukste, want hier is niets nagemaakt. Je hebt twee terminals nodig. Ollama hoeft niet te draaien.

Terminal 1 speelt de server. `socat` luistert en toont wat er binnenkomt, maar antwoordt nooit (je kent hem van het [httpx-spiekbriefje](../naslag/httpx-spiekbriefje.md#heen-httpxrequest); meer in het [zijpad `socat`](zijpad__socat.md)):

```bash
socat -u TCP-LISTEN:18080,reuseaddr STDOUT
```

Terminal 2, in de projectmap:

```bash
uv run python -c "
from src.llm_client import chat
chat('qwen3.5:9b', [{'role': 'user', 'content': 'hoi'}], base_url='http://localhost:18080')
"
```

In terminal 1 zie je het verzoek binnenkomen, en terminal 2 wacht. Druk nu in terminal 1 op Ctrl+C. De laatste regel in terminal 2 hoort dan te zijn (echt gedraaid):

```
src.llm_client.LLMError: Verzoek aan Ollama mislukt (RemoteProtocolError: Server disconnected without sending a response.)
```

Geen `ReadError` deze keer. `socat` hangt bij Ctrl+C netjes op, en dan heet het bij httpx een `RemoteProtocolError`. Het net vangt ze allebei.

**Speelopdracht** (optioneel): zet in `chat()` de regels 64–65 boven regel 56, zodat het vangnet bovenaan staat. Draai `uv run pytest`. Let op wélke tests rood worden, en op de regels `Expected regex` en `Actual message`. Zet het daarna terug.

## 9. Zelf schrijven: gat 2, de te ruime `except ValueError`

Kijk naar het `try`-blok zoals het er nu staat:

```python
    try:
        response = http.post("/api/chat", json=payload)                          # regel 53
        response.raise_for_status()
        data = response.json()                                                   # regel 55
    ...
    except ValueError as e:                                                      # regel 66
        raise LLMError("Antwoord is geen geldige JSON (stream per ongeluk aan?)") from e
```

De melding op regel 67 gaat over regel 55. Maar het `try`-blok loopt over drie regels, dus een `ValueError` uit regel 53 krijgt dezelfde melding. En die bestaat. httpx moet van je dict eerst JSON maken, en dat lukt niet altijd.

Een voorbeeld is `nan`, *not a number*. Dat is de waarde die Python gebruikt als er geen geldig getal is, een soort `OVLD`. JSON kent geen `nan`, dus httpx weigert, nog voordat er iets verstuurd is.

De oplossing is een **smal `try`-blok**: alleen de regel waar die ene fout vandaan mag komen.

**Wat hoort er dan wél uit te komen?** De kale `ValueError`. Dat lijkt in strijd met gat 1, maar dit is een ander soort fout. Een `LLMError` betekent: er ging iets mis met Ollama, noteer het en ga door. Een onmogelijke `temperature` is een fout in ons eigen programma. Die gaat bij elke vraag opnieuw mis, dus dan wil je dat de run stopt.

**Stap 1: de test**, onderaan het testbestand.

| Wat | Invullen |
|---|---|
| nep-server | een goed antwoord: `httpx.Response(200, json=ANTWOORD_OK)` |
| aanroep van `chat()` | als altijd, met als derde argument `{"temperature": float("nan")}` |
| verwachte soort | `ValueError`, niet `LLMError` |
| `match` | `"not JSON compliant"` (een stuk van de melding van Python) |
| oorzaak | hoeft niet: er wordt niets vertaald |

**Stap 2: eerst rood.** Draai hem vóór je `chat()` aanraakt. Zoek de onderste `E`-regel, en kijk welke fout er als oorzaak boven staat.

**Stap 3: de reparatie.** Haal `data = response.json()` en de `except ValueError` uit het grote blok, en geef ze samen een eigen `try`. Zet dat ná het `finally`-stuk en vóór de regel met `seconds`.

De Client is dan al dicht, maar dat geeft niet. De body is met `http.post` in zijn geheel binnengekomen, en `.json()` leest alleen wat er al is.

Verwacht na afloop: `11 passed`. Ik heb deze oplossing in een kopie nagelopen, en daar klopte dat. Let erop dat ook de test van schakel 4 groen blijft: die bewaakt dat echte onzin nog steeds de JSON-melding krijgt.

**Zo is het geworden** (jij schreef het, 29 december 2026):

```python
    try:
        response = http.post("/api/chat", json=payload)
        response.raise_for_status()
    except httpx.TimeoutException as e:
        ...                                    # de vier httpx-soorten, ongewijzigd
    finally:
        if client is None:
            http.close()
    try:
        data = response.json()
    except ValueError as e:
        raise LLMError("Antwoord is geen geldige JSON (stream per ongeluk aan?)") from e
```

Er zijn dus twee verschillende `ValueError`s, en de vraag is steeds wie de fout maakte:

| Waar | Wat ging er mis | Wie | Wat eruit komt |
|---|---|---|---|
| versturen, `http.post` | `nan` past niet in JSON | wij | kale `ValueError`, de run stopt |
| lezen, `response.json()` | Ollama stuurt onzin terug | Ollama | `LLMError`, noteren en door |

Om `http.post` staat geen `except ValueError` meer. Niemand vangt hem, dus hij komt vanzelf kaal naar buiten.

**Een klein blok ín het grote werkt niet.** Een `except` vangt alles wat uit zijn `try`-blok komt, ook wat een binnenste blok opnieuw gooit. De kleine `try` moet er dus naast staan, niet erin.

**Twee tests houden hem op zijn plek** (beide nagelopen in een kopie). Zet je alles terug in het grote blok, dan wordt de nieuwe test rood. Haal je de kleine `try` weg, dan wordt die van schakel 4 rood.

## 10. Samenvatting

**Kern:** een `except` hoort alleen om de regel te staan waar zijn fout vandaan kan komen. Anders krijgt een andere fout zijn melding, en zoek je op het verkeerde station. Voor alles waar geen eigen regel voor is, staat er onderaan een vangnet. In `chat()` is dat `httpx.RequestError`.

**Begrippen:**
- **vangnet**: een brede `except` ná de specifieke, voor de rest van de familie. De melding noemt de soort en de tekst, want meer weet hij niet.
- **smal `try`-blok**: alleen de regel(s) waar die ene fout vandaan mag komen.

**Knoppen:** hoe breed de soort is (`TransportError`, `RequestError`, `Exception`) · hoeveel regels er in het `try`-blok staan.

**Foutmodi:**
- het vangnet bovenaan: de specifieke meldingen verdwijnen, zonder waarschuwing;
- `except Exception` als vangnet: je eigen tikfouten worden als storing van Ollama gemeld;
- een `try`-blok over te veel regels: de juiste soort, maar de verkeerde melding.

## 11. Wat nu

Beide gaten zijn dicht. Nu komt deelstap 5: de melding bij geen verbinding noemt nu de parameter `base_url`, en niet het adres waar de Client echt heen belde.
