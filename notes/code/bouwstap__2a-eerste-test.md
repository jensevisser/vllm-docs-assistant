# Bouwstap 2a — Onze eerste test, regel voor regel

## 1. Inleiding

**Waar we zijn:** bouwstap 2a van 7 in Sprint 0. `chat()` werkt, en nu leggen we vast *dat* hij werkt.

```
  tests/test_llm_client.py ──▶ chat() ──▶ nep-server   ← dit bestand
  src/run_baseline.py      ──▶ chat() ══▶ Ollama       ← bouwstap 4
```

**Wat je al weet:**
- wat een test is, wat `assert` doet, en hoe pytest tests vindt en draait: les [02d](../02d-tests-en-pytest.md);
- waarom we een nep-server gebruiken in plaats van de echte Ollama, en dat de parameter `client` van `chat()` de koppelplaats is: les [02e](../02e-de-nep-server.md);
- de vijf stations van httpx, en dat de nep-server op station ③ het transport vervangt: les [02f](../02f-httpx-van-dichtbij.md);
- hoe `chat()` het verzoek opbouwt en het antwoord omzet naar een `ChatResult`: rondleiding [deel A](rondleiding__llm_client-a.md) en [deel D](rondleiding__llm_client-d.md).

**Wat dit bestand toevoegt:** de les gaf het idee, hier staat de uitvoering. Hoe je een nep-server vóór `httpx` zet, hoe onze test eruitziet, en waarom pytest `src` eerst niet kon vinden.

**Na dit deel kun je:**
- onze test regel voor regel lezen en zeggen wat elke `assert` vastlegt;
- uitleggen wat een functie als argument is;
- uitleggen waarom er `base_url` bij de nep-client staat, en waarom `pythonpath` in `pyproject.toml`.

**Nieuwe Python-constructie in dit deel (1):** een functie als argument.

Open [`tests/test_llm_client.py`](../../tests/test_llm_client.py) ernaast.

## 2. Een functie als argument *(nieuwe constructie)*

### Het idee, los van ons project

Tot nu toe gaven we functies waarden mee: een getal, een tekst, een dict. Maar een functie is in Python zelf ook een waarde, en je kunt hem dus net zo goed meegeven. De functie die hem krijgt, bepaalt *wanneer* hij wordt aangeroepen. Jij bepaalt *wat er dan gebeurt*.

Het voorbeeld staat in [`voorbeelden/functie_als_argument.py`](voorbeelden/functie_als_argument.py):

```python
def meet_reeks(lees_af, aantal: int) -> list[float]:
    """Roep `lees_af` een paar keer aan en geef de metingen terug."""
    metingen = []
    for n in range(aantal):
        metingen.append(lees_af(n))
    return metingen


def nep_multimeter(n: int) -> float:
    return 10.0003

def oplopend(n: int) -> float:
    return 10.0 + n * 0.1

print(meet_reeks(nep_multimeter, 3))
print(meet_reeks(oplopend, 3))
print(nep_multimeter)
print(nep_multimeter(0))
```

Uitvoer (echt gedraaid):

```
[10.0003, 10.0003, 10.0003]
[10.0, 10.1, 10.2]
<function nep_multimeter at 0x7fb8b451dc60>
10.0003
```

Het verschil zit in de haakjes:

| Je schrijft | Betekenis |
|---|---|
| `nep_multimeter` | de functie **zelf**, als waarde die je kunt doorgeven |
| `nep_multimeter(0)` | **roep hem aan** met argument 0, en gebruik wat eruit komt |

Vergeet je de haakjes bij een aanroep, dan krijg je geen foutmelding, maar de functie zelf: `<function nep_multimeter at 0x...>`. Dat is een valkuil die je vooral in logregels tegenkomt: je logt dan een adres in plaats van een meting.

`meet_reeks` weet niets van multimeters. Het weet alleen: ik krijg iets dat ik met een getal kan aanroepen, en dat een float teruggeeft. De vakterm voor zo'n meegegeven functie is **callback**. Het is code die jij levert, en die het andere stuk code aanroept zodra het nodig is. Dat belt jouw code als het ware terug.

### Zo komt de nep-server vóór httpx

Een `httpx.Client` gaat niet zelf het netwerk op. Hij geeft dat door aan een **transport**, de onderste laag ([les 02f, stap 3](../02f-httpx-van-dichtbij.md#stap-3--het-transport-de-laag-die-echt-verstuurt-station-③)). Dat onderdeel is verwisselbaar, en httpx levert er zelf een nep-versie bij: `httpx.MockTransport`. Die gaat niet het netwerk op. Hij roept jouw functie aan, en gebruikt wat die teruggeeft als antwoord.

```python
def nep_ollama(request: httpx.Request) -> httpx.Response:   # regel 29
    return httpx.Response(200, json=ANTWOORD_OK)            # regel 30

client = httpx.Client(
    transport=httpx.MockTransport(nep_ollama),              # regel 33
    base_url="http://nep-ollama",                            # regel 34
)
```

- **`nep_ollama`** is de callback, en daarmee de hele nep-server uit [les 02e](../02e-de-nep-server.md): twee regels. Hij krijgt het verzoek dat `chat()` verstuurde als `httpx.Request`, en geeft een `httpx.Response` terug: hier statuscode 200, met `ANTWOORD_OK` als JSON-body.
- **`httpx.MockTransport(nep_ollama)`**: hier staat de naam zonder haakjes. We geven de functie door; we roepen hem niet aan. httpx doet dat zelf, bij elk verzoek.
- **`base_url="http://nep-ollama"`** moet erbij, ook al gaat er niets het netwerk op. `chat()` verstuurt naar het pad `/api/chat`, en httpx moet daar een volledige URL van kunnen maken. Laat je `base_url` weg, dan krijg je een onduidelijke fout die niets met je test te maken heeft. De naam zelf doet niet mee: er is geen server met die naam, en dat hoeft ook niet.
- **`nep_ollama` staat ín de testfunctie.** Een `def` binnen een `def` mag, en zo houdt elke test zijn eigen nep-server met zijn eigen antwoord naast zich. In bouwstap 2b hebben we er vijf verschillende nodig.

De parameter `client` van `chat()` is precies hiervoor gemaakt (rondleiding [deel A](rondleiding__llm_client-a.md)): *"`client` is bedoeld voor tests (nep-server); normaal laat je hem leeg."* Nu gebruiken we die ingang voor het eerst. Zonder die parameter zou `chat()` altijd zijn eigen echte client maken, en kon je hem niet omleiden.

## 3. De test, regel voor regel

```python
ANTWOORD_OK = {                                             # regel 10
    "model": "qwen3.5:9b",
    "message": {"role": "assistant", "content": "hallo"},
    "done_reason": "stop",
    "prompt_eval_count": 18,
    "eval_count": 3,
    ...                                                      # en de duurvelden
}
```

Dit is het antwoord dat de echte Ollama ons gaf in [les 02a, sectie 4](../02a-vraag-en-antwoord-over-http.md#4-hoe-het-werkt-stap-voor-stap), letterlijk overgenomen. Zo werkt de regel uit [les 02e, stap 3](../02e-de-nep-server.md#stap-3--wat-je-erin-zet-een-gemeten-antwoord): een nep-antwoord moet een *gemeten* antwoord zijn.

```python
    result = chat(                                                              # regel 36
        "qwen3.5:9b", [{"role": "user", "content": "zeg hallo"}], client=client
    )
    client.close()                                                              # regel 39
```

Regels 36–38 zijn de hele aanroep: dezelfde `chat()` als altijd, maar met onze nep-client erbij. Ruff heeft hem over drie regels verdeeld, omdat hij op één regel langer werd dan 88 tekens. De modelnaam en de vraag doen hier niets: ze gaan naar de nep-server, die ze negeert. Ze staan er alleen omdat `chat()` ze nodig heeft.

Regel 39 ruimt de client op. Bij een meegegeven client doet `chat()` dat zelf niet (rondleiding [deel B](rondleiding__llm_client-b.md), het `finally`-blok: `if client is None`). Dat is juist: wie de client maakt, ruimt hem op. Bij een nep-transport is er geen verbinding om te sluiten, dus het is netheid, geen noodzaak.

```python
    assert isinstance(result, ChatResult)      # regel 41
    assert result.content == "hallo"           # regel 42
    assert result.done_reason == "stop"        # regel 43
    assert result.tokens_in == 18              # regel 44
    assert result.tokens_out == 3              # regel 45
    assert result.seconds >= 0.0               # regel 46
    assert result.raw == ANTWOORD_OK           # regel 47
```

Dit is schakel 5 uit [les 02c](../02c-wat-er-mis-kan-gaan.md), van de goede kant bekeken. Het antwoord is geldig, en nu moet elk veld op de juiste plek in `ChatResult` staan. De vertaalslag die `chat()` maakt, ligt hiermee regel voor regel vast: `prompt_eval_count` → `tokens_in` (18), `eval_count` → `tokens_out` (3). Draait iemand die twee ooit per ongeluk om, dan valt de test om.

Twee regels verdienen aandacht:

- **Regel 46** eist geen vaste waarde, want de duur van een aanroep ligt niet vast, ook niet tegen een nep-server ([les 02d, sectie 5](../02d-tests-en-pytest.md#5-knoppen-en-keuzes)). We controleren alleen dat het veld met iets zinnigs gevuld is.
- **Regel 47** controleert dat `raw` het **hele** antwoord bewaart, dus ook velden die `ChatResult` niet apart opslaat, zoals `load_duration`. Dat hebben we expres zo gebouwd ([deel D, sectie 4](rondleiding__llm_client-d.md#4-een-eigen-resultaat-dataclass-nieuwe-constructie)), en nu ligt het vast.

### Wat de nep-server binnenkrijgt

De nep-server ziet het echte verzoek. Laat je hem printen wat er binnenkomt, dan krijg je dit (echt gedraaid):

```
methode : POST
url     : http://nep-ollama/api/chat
body    : {"model":"qwen3.5:9b","messages":[{"role":"user","content":"zeg hallo"}],"stream":false,"think":false,"options":{}}
```

Dat kun je dus ook controleren. Niet alleen of `chat()` het antwoord goed verwerkt, maar ook of hij het juiste verzoek *verstuurt*. Daar gaat sectie 6 over.

## 4. Waarom pytest `src` eerst niet kon vinden

Voor de eerste keer draaien ging het mis (echt gedraaid):

```
collected 0 items / 1 error

tests/test_llm_client.py:5: in <module>
    from src.llm_client import ChatResult, chat
E   ModuleNotFoundError: No module named 'src'
```

Python zoekt een module `src` in een lijst mappen, en de projectmap zat daar niet bij: pytest laadt het testbestand vanuit `tests/`. Zelf starten we met `uv run python -c ...` wél in de projectmap. Dan werkt `from src.llm_client import ...` gewoon, en daarom viel dit pas nu op.

De oplossing staat in `pyproject.toml`, naast de `testpaths` uit [les 02d](../02d-tests-en-pytest.md):

```toml
[tool.pytest.ini_options]
pythonpath = ["."]     # zet de projectmap vooraan in de zoeklijst van Python
testpaths = ["tests"]
```

Het staat in `pyproject.toml`, zodat het geldt voor iedereen die de tests draait, ook straks in CI. Dan hoeft niemand het met een omgevingsvariabele te regelen.

Dezelfde fout komt terug bij `python src/run_baseline.py` in bouwstap 4. Daar is de oplossing anders: `python -m src.run_baseline`.

## 5. Zelf proberen

```bash
uv run pytest -v
```

Verwacht (echt gedraaid, met je spion-test uit sectie 6 erbij):

```
collecting ... collected 2 items

tests/test_llm_client.py::test_geldig_antwoord_wordt_chatresult PASSED   [ 50%]
tests/test_llm_client.py::test_chat_verstuurt_juiste_verzoek PASSED      [100%]

============================== 2 passed in 0.03s ===============================
```

Let op de tijd: honderdsten van seconden, en Ollama hoeft niet te draaien. Probeer dat laatste maar: stop Ollama en draai de test nog een keer.

```bash
uv run python notes/code/voorbeelden/functie_als_argument.py
```

**Speelopdrachten** (optioneel):
1. Verander in regel 42 `"hallo"` in iets anders en draai `uv run pytest`. Let op de laatste tien regels van de uitvoer.
2. Haal in regel 34 de regel met `base_url` weg en draai opnieuw. Let op *welke* fout je krijgt, en of die je in de richting van de oorzaak wijst.
3. Laat `nep_ollama` een antwoord zonder `message` teruggeven: `httpx.Response(200, json={"done": True})`. Let op welke van de zeven `assert`-regels als eerste klaagt, of dat de test al eerder stopt.

## 6. Zelf schrijven (optioneel)

Dit hoort bij deze bouwstap, niet bij de volgende. Het beste moment is nu, vóór bouwstap 2b: het patroon is nog vers, en in 2b komt er op dezelfde plek `"truncate": false` bij. Sla je het over, dan doe ik de spion in bouwstap 2b voor.

**De opdracht:** een tweede test die controleert wat `chat()` *verstuurt*, niet wat hij teruggeeft. Dat is een spion, zoals de nep-multimeter in [les 02e, stap 4](../02e-de-nep-server.md#stap-4--stub-of-spion-antwoorden-of-ook-meekijken). Het mechanisme heb je in deze bouwstap gezien, en sectie 3 laat zien wat er binnenkomt.

De bedoeling: `"stream": false` en `"think": false` zitten in de body, en het pad is `/api/chat`.

Die twee knoppen ken je uit [deel A, *Regels 43–49 — Het verzoek opbouwen*](rondleiding__llm_client-a.md#regels-4349--het-verzoek-opbouwen-nieuwe-constructie-x-or-y). Zonder `stream: false` komt het antwoord in losse stukjes binnen (les [02b](../02b-streaming-en-timeouts.md)). Zonder `think: false` denkt dit model eerst na, en dat vervuilt de meting.

**Twee aanwijzingen:** in `nep_ollama` kun je `request.content` lezen, en met `json.loads(...)` maak je van die tekst weer een dict.

Wat `request` precies is en wat erin zit, staat in les [02f](../02f-httpx-van-dichtbij.md), stap 2.

*Gedaan op 24 november 2026:* `test_chat_verstuurt_juiste_verzoek` in [`tests/test_llm_client.py`](../../tests/test_llm_client.py). Groen, en rood (`KeyError: 'stream'`) zodra `"stream": False` uit `chat()` verdwijnt, terwijl de stub-test groen bleef.

Zeg het maar als je wilt dat ik hem voordoe, of "review" als je hem geschreven hebt.

## 7. Samenvatting

**Kern:** de nep-server uit [les 02e](../02e-de-nep-server.md) is in de praktijk een functie die een `httpx.Response` teruggeeft. Die geef je mee aan `httpx.MockTransport`, en via de parameter `client` komt hij in `chat()`. Onze test stuurt het gemeten antwoord uit [les 02a](../02a-vraag-en-antwoord-over-http.md) erdoor en legt met zeven `assert`-regels vast dat elk veld op de juiste plek in `ChatResult` komt. `pythonpath = ["."]` zorgt dat pytest `src` kan vinden.

**Begrippen:** functie als argument (*callback*) · transport · `httpx.MockTransport` · `pythonpath`.

**Knoppen:** `uv run pytest -v` voor de namen · `-k naam` voor één test · `-x` om te stoppen bij de eerste fout.

**Foutmodi:** `base_url` vergeten bij de nep-client · haakjes zetten achter de callback (dan geef je het resultaat door in plaats van de functie) · een vaste waarde eisen voor iets dat niet vastligt, zoals de duur.

## 8. Wat nu

Bouwstap 2b doet de andere kant: de faalschakels uit [les 02c](../02c-wat-er-mis-kan-gaan.md). Daarvoor komt er één nieuw stuk gereedschap bij: testen *dát* er een fout komt (les [02h](../02h-testen-dat-er-een-fout-komt.md) en [02i](../02i-de-gevangen-fout-en-zijn-oorzaak.md)).

Daarna repareren we `chat()` op de vier punten die jij op 1 november zelf hebt gereproduceerd. Ze staan in [`VOORTGANG.md`](../../VOORTGANG.md) onder *Open / wankel*. Daar komt `"truncate": false` uit [FM-001](../../FAILURE_MODES.md#fm-001-ollama-kort-een-te-lange-prompt-stil-in) nog bij.
