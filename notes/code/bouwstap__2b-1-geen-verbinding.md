# Bouwstap 2b, deel 1 — Schakel 1 in een test

**Kernregel: een fouttest legt drie dingen vast: de soort fout, de melding en de oorzaak. Hij is pas af als je hem één keer rood hebt gezien.**

## 1. Inleiding

**Waar we zijn:** bouwstap 2b, deelstap 1 van 7. In 2a legden we vast dat een goed antwoord goed aankomt. Nu het omgekeerde: als er iets misgaat, moet `chat()` een `LLMError` geven. Schakel 1, geen verbinding, doe ik hier voor.

```
  bouwstap 2b
    1  schakel 1: geen verbinding                         ← dit bestand
    2  schakel 2–5: dezelfde vorm                         (jij schrijft)
    3  schakel 5 strenger: lijst-antwoord en content: null
    4  elke except op zijn eigen schakel
    5  de melding noemt de echte client
    6  "truncate": false in de payload
    7  de waarschuwing bij done_reason=length
```

**Wat je al weet:**
- de nep-server en de parameter `client`: [bouwstap 2a](bouwstap__2a-eerste-test.md);
- `pytest.raises`, `match` en `excinfo`: les [02h](../02h-testen-dat-er-een-fout-komt.md) en [02i](../02i-de-gevangen-fout-en-zijn-oorzaak.md).

**Na dit deel kun je:**
- de test voor schakel 1 lezen, en zeggen welke drie dingen hij vastlegt;
- in een paar zinnen zeggen wat `with` doet.

**Nieuwe Python-constructie (1):** `with`, alleen het idee. Hoe Python het van binnen regelt, staat in het zijpad [`with` van binnen](zijpad__with-van-binnen.md). Dat heb je niet nodig voor de volgende stap.

Open [`tests/test_llm_client.py`](../../tests/test_llm_client.py) ernaast. De nieuwe test staat op regel 77–91.

## 2. De test

```python
def test_schakel_1_geen_verbinding() -> None:                                    # regel 77
    """Schakel 1: geen verbinding wordt een LLMError, met de ConnectError als oorzaak."""

    def nep_ollama(request: httpx.Request) -> httpx.Response:                    # regel 80
        raise httpx.ConnectError("[Errno 111] Connection refused", request=request)

    client = httpx.Client(                                                       # regel 83
        transport=httpx.MockTransport(nep_ollama),
        base_url="http://nep-ollama",
    )
    with pytest.raises(LLMError, match="Geen verbinding") as excinfo:            # regel 87
        chat("qwen3.5:9b", [{"role": "user", "content": "zeg hallo"}], client=client)
    client.close()                                                               # regel 89

    assert isinstance(excinfo.value.__cause__, httpx.ConnectError)               # regel 91
```

Bovenin het bestand kwamen `pytest` en `LLMError` erbij in de imports.

**De nep-server (regel 80–81)** antwoordt niet. Hij gooit de fout die httpx gooit als Ollama niet draait. Dat trucje zag je in [les 02i, stap 3](../02i-de-gevangen-fout-en-zijn-oorzaak.md#stap-3--terug-naar-chat-de-nep-server-laat-het-transport-falen).

`request=request` geeft de fout het verzoek mee, net als bij een echte fout. Laat je het weg, dan vult httpx het zelf aan (nagemeten). Het is dus netheid.

**De client (regel 83–86)** is dezelfde als in 2a.

**Het vangnet (regel 87–88).** Lees het als: "in dit blok moet een `LLMError` vallen, met `Geen verbinding` in de melding." In het blok staat alleen de aanroep.

Waarom `Geen verbinding`? Dat stuk staat alleen in de melding van schakel 1, en er zitten geen haakjes of vraagtekens in. Het adres laat ik weg, want dat klopt nu nog niet. Dat repareren we in deelstap 5.

**Opruimen (regel 89)** gaat net als in 2a.

**De oorzaak (regel 91)** controleer je ná het blok. De originele `ConnectError` moet aan de `LLMError` hangen.

Samen leggen de regels 87 en 91 drie dingen vast:

| Controle | Waarom |
|---|---|
| de soort is `LLMError` | de meetlat vangt straks alleen `LLMError` op |
| de melding bevat `Geen verbinding` | anders is een melding van een andere schakel ook goed |
| de oorzaak is een `ConnectError` | anders zie je niet meer wat er écht misging |

Die drie controles geven samen één uitslag. `PASSED` hoort bij de hele testfunctie, niet bij één regel. Groen betekent: de functie liep tot het eind, en geen enkele controle maakte bezwaar. Een controle kan een test dus alleen rood maken.

## 3. Kan hij rood worden?

De test was meteen groen, want `chat()` deed dit al goed. Maar een test die je nooit rood hebt gezien, bewijst niets ([les 02d, stap 6](../02d-tests-en-pytest.md#stap-6--eerst-rood-dan-groen)).

Dus heb ik in `chat()` de `except httpx.ConnectError` even uitgezet, en `uv run pytest` gedraaid. De belangrijkste regels (echt gedraaid):

```
tests/test_llm_client.py ..F                                             [100%]
...
        with pytest.raises(LLMError, match="Geen verbinding") as excinfo:
>           chat("qwen3.5:9b", [{"role": "user", "content": "zeg hallo"}], client=client)
...
E       httpx.ConnectError: [Errno 111] Connection refused
...
FAILED tests/test_llm_client.py::test_schakel_1_geen_verbinding - httpx.Conne...
========================= 1 failed, 2 passed in 0.09s ==========================
```

Rood, en om de goede reden. Zonder die `except` komt de `ConnectError` kaal uit `chat()`. Het vangnet wacht op een `LLMError`, en laat hem dus door.

Daarna heb ik `chat()` teruggezet.

## 4. Wat `with` doet *(nieuwe constructie)*

`with` regelt werk vooraf en werk achteraf rond een blok code. Het werk achteraf gebeurt altijd, ook als het blok met een fout eindigt.

```python
with iets as naam:
    blok
```

1. **Vooraf:** `iets` doet zijn voorbereiding. Met `as naam` krijg je iets om mee te werken in het blok.
2. **Het blok draait.** Komt er een fout, dan stopt het blok meteen.
3. **Achteraf:** `iets` doet zijn afronding. Altijd.

Twee voorbeelden laten zien wat dat werk achteraf kan zijn.

**Een client die zichzelf sluit.** Bij een `httpx.Client` is het werk achteraf: de client sluiten. Het voorbeeld staat in [`voorbeelden/with_opruimen.py`](voorbeelden/with_opruimen.py):

```python
with httpx.Client() as client:
    print("  in het blok, gesloten?", client.is_closed)
print("  na het blok, gesloten?", client.is_closed)
```

Het bestand doet dit twee keer: één keer gewoon, en één keer met een fout in het blok (echt gedraaid):

```
1. Gewoon einde
  in het blok, gesloten? False
  na het blok, gesloten? True

2. Een fout in het blok
  in het blok, gesloten? False
  fout opgevangen: er gaat iets mis in het blok
  na de fout, gesloten? True
```

Ook na de fout is de client gesloten. Dat is wat onze `client.close()` op regel 89 doet, maar dan gegarandeerd. Wordt onze test rood, dan komt Python nooit op regel 89. Met `with` gebeurt het sluiten toch.

**`pytest.raises` keurt de fout.** Bij `pytest.raises` is het werk achteraf: de fout keuren. Kwam de verwachte fout, dan vangt hij hem op en stopt hem in `excinfo`. Kwam er geen fout, of een andere, dan wordt de test rood.

Daarom is `excinfo` pas ná het blok gevuld: het keuren gebeurt achteraf. En daarom horen je controles op `excinfo` na het blok.

Een object dat zo met `with` samenwerkt, heet een **context manager**.

## 5. Zelf proberen

```bash
uv run pytest -v
```

Verwacht (echt gedraaid):

```
collecting ... collected 3 items

tests/test_llm_client.py::test_geldig_antwoord_wordt_chatresult PASSED   [ 33%]
tests/test_llm_client.py::test_chat_verstuurt_juiste_verzoek PASSED      [ 66%]
tests/test_llm_client.py::test_schakel_1_geen_verbinding PASSED          [100%]

============================== 3 passed in 0.03s ===============================
```

```bash
uv run python notes/code/voorbeelden/with_opruimen.py
```

De uitvoer staat in sectie 4. Ollama hoeft voor geen van beide te draaien.

**Speelopdrachten** (optioneel):
1. Vervang in de test op regel 81 `httpx.ConnectError` door `httpx.ConnectTimeout`, en laat de tekst staan. Draai `uv run pytest`. Let op de regels `Expected` en `Actual`.
2. Bouw de test om naar `with httpx.Client(...) as client:`, zonder `client.close()`. Let op de inspringing: welk blok zit in welk?

Zet opdracht 1 daarna terug. Opdracht 2 mag blijven als je hem beter vindt; dan kijk ik hem na bij de review.

## 6. Zelf schrijven: deelstap 2

De volgende deelstap is voor jou: de tests voor schakel 2 tot en met 5. Elke test volgt het patroon van sectie 2. Alleen de nep-server, het stuk voor `match` en de oorzaak verschillen.

| Schakel | Wat de nep-server doet | Verwachte oorzaak |
|---|---|---|
| 2 wachten | gooit `httpx.ReadTimeout("timed out", request=request)` | `httpx.ReadTimeout` |
| 3 statuscode | geeft `httpx.Response(404, json={"error": "model 'bestaatniet' not found"})` | `httpx.HTTPStatusError` |
| 4 JSON | geeft `httpx.Response(200, text="dit is geen json")` | `json.JSONDecodeError` |
| 5 inhoud | geeft `httpx.Response(200, json={"done": True})` | geen: `chat()` gooit deze zelf, niet vanuit een `except` |

Let op het verschil tussen "gooit" en "geeft". Bij schakel 1 en 2 komt er niets terug, en gooit het transport een fout: `raise`. Bij schakel 3 tot en met 5 komt er wél een antwoord, alleen een slecht: `return`. De fout maakt `chat()` daar zelf, bijvoorbeeld met `raise_for_status()`.

Kies voor `match` zelf een stuk van de melding. De meldingen staan in [les 02c, stap 3](../02c-wat-er-mis-kan-gaan.md#stap-3--eén-eigen-soort-fout-llmerror). Pas op voor de haakjes in de meldingen van schakel 2 en 4.

Bij schakel 5 controleer je na het blok dat er géén oorzaak is. `json` staat al bovenin het testbestand.

De tests zijn meteen groen. Maak ze dus elk één keer rood, zoals in sectie 3: zet in `chat()` de bijbehorende `except` met zijn `raise` uit. Bij schakel 5 is dat de `if` met zijn `raise`. Zet het daarna terug, en controleer met `git status` dat alleen het testbestand gewijzigd is.

Schrijf je ze zelf, zeg dan "review". Wil je dat ik ze voordoe, zeg dan "door".

## 7. Samenvatting

**Kern:** een fouttest legt drie dingen vast: de soort fout (`pytest.raises`), de melding (`match`) en de oorzaak (een `assert` na het blok). Is hij meteen groen, zet dan de `except` in de code even uit om hem één keer rood te zien.

`with` regelt werk vooraf en werk achteraf rond een blok, en dat werk achteraf gebeurt altijd. Bij `pytest.raises` is dat het keuren van de fout. Daarom is `excinfo` pas na het blok gevuld.

**Begrippen:**
- **`with`**: werk vooraf en achteraf rond een blok; achteraf gebeurt altijd.
- **context manager**: een object dat met `with` samenwerkt, zoals `pytest.raises(...)` of een `httpx.Client`.

**Foutmodi:**
- een fouttest die je nooit rood hebt gezien;
- regels in het blok ná de aanroep: die draaien nooit;
- opruimen na het blok zonder `with`: dat wordt overgeslagen als de test rood wordt.

## 8. Wat nu

Deelstap 2: schakel 2 tot en met 5, zie sectie 6. Het zijpad [`with` van binnen](zijpad__with-van-binnen.md) lees je wanneer je wilt.
