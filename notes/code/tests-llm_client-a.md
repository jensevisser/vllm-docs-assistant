# Bouwstap 2a — De eerste test, met een nep-server

## 1. Inleiding

**Waar we zijn:** bouwstap 2 van 7 in Sprint 0. `chat()` werkt (bouwstap 1), en nu leggen we vast dát hij werkt, zonder dat Ollama ervoor hoeft te draaien.

```
  tests/test_llm_client.py ──▶ chat() ──▶ nep-server   ← deze stap
                                          (geen netwerk, geen Ollama, geen GPU)

  src/run_baseline.py      ──▶ chat() ══▶ Ollama       ← bouwstap 4
```

**Wat je al weet:** hoe `chat()` een verzoek verstuurt en het antwoord omzet naar een `ChatResult` (rondleiding [deel A](llm_client-a.md) en [deel D](llm_client-d.md)), en de vijf schakels die kunnen falen uit les [02c](../02c-wat-er-mis-kan-gaan.md), sectie 4 stap 2. Die tabel is ons testplan.

**Waarom dit nu:** vanaf bouwstap 3 gaan we `chat()` gebruiken om te meten, en daarna veranderen we hem nog een paar keer:

- een **vangnet** voor de fouten die nu langs `chat()` glippen (het gat uit [deel C](llm_client-c.md), sectie 6) — stap 2b;
- **`"truncate": false`** in het verzoek meesturen, zodat Ollama een te lange prompt niet stil inkort maar luid weigert (les [01b](../01b-wat-het-model-ziet.md), sectie 6; vastgelegd als [FM-001](../../FAILURE_MODES.md)) — stap 2b;
- een **tweede route** naar hetzelfde model: `/v1/chat/completions` in plaats van `/api/chat`. Dat is de deur van Ollama die de API van OpenAI nadoet, en de enige die vLLM straks aanbiedt. Wat dat precies is en wat er anders aan is, komt in les 05, vóór bouwstap 6.

Bij elke wijziging wil je binnen een seconde weten of de rest nog werkt. Dat is wat een test je geeft: niet "het lijkt te werken", maar een meting die je kunt herhalen.

**Na dit deel kun je:**
- uitleggen waarom we tegen een nep-server testen en niet tegen de echte Ollama;
- een pytest-test lezen en zelf draaien, en een faalmelding van pytest lezen;
- uitleggen wat een functie als argument is;
- uitleggen waarom pytest `src` eerst niet kon vinden.

**Nieuwe Python-constructie in dit deel (1):** een functie als argument. Daarnaast komt het pytest-gereedschap erbij: de naamregels, `assert`, en `httpx.MockTransport` als nep-server.

Open [`tests/test_llm_client.py`](../../tests/test_llm_client.py) ernaast.

## 2. Het probleem: waarom niet tegen de echte Ollama testen?

Je zou kunnen zeggen: `chat()` praat met Ollama, dus test hem tegen Ollama. Dat gaat op vier punten mis.

1. **Schakel 4 en 5 krijg je niet voor elkaar.** Ollama geeft altijd geldige JSON met een `message` erin. Juist het gedrag van `chat()` bij een kapot antwoord willen we vastleggen, en dat kan de echte server niet leveren (les 02c, sectie 3 stap 3).
2. **Het antwoord staat niet vast.** Hetzelfde verzoek geeft morgen andere tekst en een ander aantal tokens. Een test die `content == "hallo"` eist, faalt dan zonder dat er iets stuk is.
3. **Het is traag en het kost VRAM.** Een koude start duurt seconden (les 02b). Tests draai je tientallen keren per uur; die moeten in een fractie van een seconde klaar zijn.
4. **Het werkt alleen op mijn machine.** Later draait er een CI op GitHub (Project 3), en daar is geen Ollama en geen GPU.

Daarom bouwen we een **nep-server**: een paar regels Python die zich voordoen als Ollama en precies het antwoord teruggeven dat wij willen. Daarmee test je het leidingwerk van `chat()`: het verzoek, de foutafhandeling, het omzetten naar `ChatResult`. Dat is ook precies de afspraak in CLAUDE.md §6: tests controleren het leidingwerk, de inhoud van het model meten we met de evaluatieset.

Wat je met een nep-server **niet** test: of Ollama zelf doet wat je denkt. Of `done_reason` echt `"length"` heet, of een te lange prompt echt stil wordt ingekort — dat zijn metingen tegen de echte server. Die hebben we gedaan: zie [FM-001](../../FAILURE_MODES.md) in `FAILURE_MODES.md`, het logboek van gemeten manieren waarop de pijplijn kan falen (CLAUDE.md §8). Een nep-server die een verkeerd beeld van Ollama heeft, geeft een test die groen is en toch niets waard. Daarom staat er in het testbestand een **echt** antwoord van Ollama, overgenomen uit les 02a, en geen zelf verzonnen JSON.

## 3. Wat pytest doet

`pytest` is een programma dat je tests zoekt, draait en de uitslag toont. Het werkt op naam:

| pytest zoekt | Regel |
|---|---|
| bestanden | naam begint met `test_` (of eindigt op `_test.py`) |
| functies daarin | naam begint met `test_` |

Daarom heet ons bestand `tests/test_llm_client.py` en de functie `test_geldig_antwoord_wordt_chatresult`. Een functie zonder `test_` ervoor wordt niet gedraaid; dat is handig voor hulpfuncties.

Een test is dus een gewone functie zonder argumenten. Hij doet twee dingen: iets uitvoeren, en daarna controleren of het resultaat is wat je verwacht. Gaat de functie er zonder fout doorheen, dan is de test **passed**. Komt er een fout uit, dan **failed**.

Draaien doe je zo:

```bash
uv run pytest          # alles
uv run pytest -v       # met de naam van elke test erbij
```

## 4. `assert`: de controle

Controleren doe je met `assert`. De regel is simpel: **`assert <iets dat waar moet zijn>`**. Is het waar, dan gebeurt er niets en gaat Python verder. Is het niet waar, dan gooit Python een `AssertionError` — en daarmee faalt de test.

```python
assert 2 + 2 == 4       # waar: niets gebeurt
assert 2 + 2 == 5       # AssertionError
```

`assert` is geen pytest-ding, maar gewoon Python. Wat pytest eraan toevoegt, is de uitleg bij een mislukte controle. Had ik in regel 38 per ongeluk `"hallo wereld"` verwacht, dan krijg je dit op je scherm (echt gedraaid):

```
    assert isinstance(result, ChatResult)
>       assert result.content == "hallo wereld"
E       AssertionError: assert 'hallo' == 'hallo wereld'
E
E         - hallo wereld
E         + hallo

tests/test_llm_client.py:38: AssertionError
=========================== short test summary info ============================
FAILED tests/test_llm_client.py::test_geldig_antwoord_wordt_chatresult - Asse...
============================== 1 failed in 0.05s ===============================
```

Lees het van onderen, net als een traceback (les 02c, sectie 4 stap 4): onderaan welke test faalde, erboven op welke regel, en daarboven de vergelijking zelf. De `-` is wat je verwachtte, de `+` is wat er werkelijk uitkwam. Een gewone `assert` in Python geeft die vergelijking niet; pytest herschrijft je testbestand bij het inlezen zodat hij de waarden kan laten zien.

**Eén controle per regel.** In regel 37–43 staan zeven losse `assert`-regels in plaats van één grote met `and`. Dat is bewust: faalt er één, dan zegt de melding meteen welke. Met `and` zie je alleen dat het geheel niet klopte.

Let op regel 42, `assert result.seconds >= 0.0`. Daar staat geen vaste waarde, want de duur van een aanroep ligt niet vast — ook niet tegen een nep-server. Je controleert dus alleen dat het veld gevuld is met iets zinnigs. Dit is het verschil tussen *vastleggen wat vast is* en *doen alsof alles vast is*; precies zoals je bij een meting een tolerantie opgeeft en geen exact getal.

## 5. De nep-server: een functie als argument *(nieuwe constructie)*

### Het idee, los van ons project

Tot nu toe gaven we functies waarden mee: een getal, een tekst, een dict. Maar een functie is in Python zelf ook een waarde, en je kunt hem dus net zo goed meegeven. De functie die hem krijgt, bepaalt *wanneer* hij wordt aangeroepen; jij bepaalt *wat er dan gebeurt*.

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

Vergeet je de haakjes bij een aanroep, dan krijg je geen foutmelding, maar de functie zelf: `<function nep_multimeter at 0x...>`. Dat is een valkuil die je vooral in logregels tegenkomt — je logt dan een adres in plaats van een meting.

`meet_reeks` weet niets van multimeters. Het weet alleen: ik krijg iets dat ik met een getal kan aanroepen en dat een float teruggeeft. Dat is het hele mechanisme. De vakterm voor zo'n meegegeven functie is een **callback**: code die jij levert en die een ander stuk code terugbelt op het moment dat het nodig is.

### Hoe httpx dat gebruikt: `MockTransport`

Een `httpx.Client` doet zijn werk niet zelf: hij geeft het versturen door aan een **transport**, de onderste laag die echt het netwerk op gaat. Dat onderdeel is verwisselbaar, en httpx levert er zelf een nep-versie bij: `httpx.MockTransport`. Die gaat niet het netwerk op, maar roept jouw functie aan en gebruikt wat die teruggeeft als antwoord.

```python
def nep_ollama(request: httpx.Request) -> httpx.Response:   # regel 27
    return httpx.Response(200, json=ANTWOORD_OK)            # regel 28

client = httpx.Client(
    transport=httpx.MockTransport(nep_ollama),              # regel 31
    base_url="http://nep-ollama",                           # regel 32
)
```

- **`nep_ollama`** is de callback. Hij krijgt het verzoek dat `chat()` verstuurde als `httpx.Request`, en geeft een `httpx.Response` terug: hier statuscode 200 met `ANTWOORD_OK` als JSON-body. Dit is de hele nep-server: twee regels.
- **`httpx.MockTransport(nep_ollama)`** — hier staat de naam zonder haakjes achter `nep_ollama`: we geven de functie door, we roepen hem niet aan. httpx doet dat straks zelf, bij elk verzoek.
- **`base_url="http://nep-ollama"`** moet erbij, ook al gaat er niets het netwerk op. `chat()` verstuurt namelijk naar het pad `/api/chat`, en httpx moet daar een volledige URL van kunnen maken. Laat je `base_url` weg, dan krijg je een onduidelijke fout die niets met je test te maken heeft. De naam zelf doet niet mee: er is geen server met die naam, en dat hoeft ook niet.
- **`nep_ollama` staat ín de testfunctie.** Een `def` binnen een `def` mag, en het houdt de nep-server naast de test die hem gebruikt. Elke test krijgt zo zijn eigen nep-server met zijn eigen antwoord — en in de volgende stap hebben we er zes verschillende nodig.

Dat `chat()` een `client` als parameter heeft, is precies hiervoor gemaakt (rondleiding [deel A](llm_client-a.md)): *"`client` is bedoeld voor tests (nep-server); normaal laat je hem leeg."* Nu gebruiken we die ingang voor het eerst. Zonder die parameter zou `chat()` altijd zijn eigen echte client maken en kon je hem niet omleiden.

### Wat de nep-server binnenkrijgt

De nep-server ziet het echte verzoek. Laat je hem printen wat er binnenkomt, dan krijg je dit (echt gedraaid):

```
methode : POST
url     : http://nep-ollama/api/chat
body    : {"model":"qwen3.5:9b","messages":[{"role":"user","content":"zeg hallo"}],"stream":false,"think":false,"options":{}}
```

Dat is dus ook te controleren: niet alleen of `chat()` het antwoord goed verwerkt, maar ook of hij het juiste verzoek verstuurt. Daar gaat de test over die ik je aan het eind aanbied.

## 6. De test, regel voor regel

```python
    result = chat("qwen3.5:9b", [{"role": "user", "content": "zeg hallo"}], client=client)   # regel 34
    client.close()                                                                            # regel 35
```

Regel 34 is de hele aanroep: dezelfde `chat()` als altijd, maar met onze nep-client erbij. Het modelnaampje en de vraag doen hier niets — ze gaan naar de nep-server, die ze negeert. Ze staan er alleen omdat `chat()` ze nodig heeft.

Regel 35 ruimt de client op. `chat()` doet dat zelf niet bij een meegegeven client (rondleiding [deel B](llm_client-b.md), het `finally`-blok: `if client is None`), en dat is juist — wie de client maakt, ruimt hem op. Bij een nep-transport is er geen verbinding om te sluiten, dus het is netheid, geen noodzaak.

```python
    assert isinstance(result, ChatResult)      # regel 37
    assert result.content == "hallo"           # regel 38
    assert result.done_reason == "stop"        # regel 39
    assert result.tokens_in == 18              # regel 40
    assert result.tokens_out == 3              # regel 41
    assert result.seconds >= 0.0               # regel 42
    assert result.raw == ANTWOORD_OK           # regel 43
```

Dit is schakel 5 uit les 02c, van de goede kant bekeken: het antwoord is geldig, en nu moet elk veld op de juiste plek in `ChatResult` staan. De vertaalslag die `chat()` maakt, wordt hier regel voor regel vastgelegd: `prompt_eval_count` → `tokens_in` (18), `eval_count` → `tokens_out` (3). Draait iemand die twee ooit per ongeluk om, dan valt de test om.

Regel 43 controleert dat `raw` het **hele** antwoord bewaart, dus ook velden die `ChatResult` niet apart opslaat, zoals `load_duration`. Dat hebben we expres zo gebouwd (deel D, sectie 4) en daarmee ligt het nu vast.

## 7. Waarom pytest `src` eerst niet kon vinden

Voor de eerste keer draaien ging het mis (echt gedraaid):

```
collected 0 items / 1 error

==================================== ERRORS ====================================
__________________ ERROR collecting tests/test_llm_client.py ___________________
ImportError while importing test module '/home/jense/Projects/ai-projects/vllm-docs-assistant/tests/test_llm_client.py'.
...
tests/test_llm_client.py:5: in <module>
    from src.llm_client import ChatResult, chat
E   ModuleNotFoundError: No module named 'src'
```

Python zoekt een module `src` in een lijst mappen, en de projectmap zat daar niet bij: pytest start niet ín de projectmap, maar laadt het testbestand vanuit `tests/`. Zelf starten we met `uv run python -c ...` wel in de projectmap, en dan werkt `from src.llm_client import ...` juist wel — vandaar dat dit pas nu opvalt.

De oplossing staat in `pyproject.toml`:

```toml
[tool.pytest.ini_options]
pythonpath = ["."]   # zodat `from src.llm_client import chat` werkt in tests
```

`pythonpath = ["."]` zegt: zet de projectmap (de `.`) vooraan in de zoeklijst. Daarna vindt Python `src/llm_client.py` wel. Het staat in `pyproject.toml` zodat het voor iedereen geldt die de tests draait, ook straks in CI, en niemand het per ongeluk met een omgevingsvariabele hoeft te regelen.

Dezelfde fout komt terug bij `python src/run_baseline.py` in bouwstap 4. Daar is de oplossing anders: `python -m src.run_baseline`.

## 8. Zelf proberen

```bash
uv run pytest -v
```

Verwacht (echt gedraaid):

```
collected 1 item

tests/test_llm_client.py::test_geldig_antwoord_wordt_chatresult PASSED   [100%]

============================== 1 passed in 0.02s ===============================
```

Let op de tijd: honderdsten van seconden, en Ollama hoeft niet te draaien. Probeer dat laatste maar: stop Ollama en draai de test nog een keer.

Daarna het losse voorbeeld van een functie als argument:

```bash
uv run python notes/code/voorbeelden/functie_als_argument.py
```

**Speelopdrachten** (optioneel):
1. Verander in regel 38 `"hallo"` in iets anders en draai `uv run pytest`. Let op de laatste tien regels van de uitvoer.
2. Haal in regel 32 de regel met `base_url` weg en draai opnieuw. Let op *welke* fout je krijgt, en of die je in de richting van de oorzaak wijst.
3. Laat `nep_ollama` een antwoord zonder `message` teruggeven: `httpx.Response(200, json={"done": True})`. Let op welke van de zeven `assert`-regels als eerste klaagt — of dat de test al eerder stopt.

## 9. Samenvatting

**Kern:** een test is een functie die begint met `test_`, iets uitvoert en dat met `assert` controleert. In plaats van de echte Ollama gebruiken we een nep-server: een functie die een `httpx.Response` teruggeeft, meegegeven aan `httpx.MockTransport`. Daardoor draait de test in honderdsten van seconden, zonder GPU, met een antwoord dat precies vastligt. Het antwoord in de test is een echt gemeten antwoord van Ollama, zodat de nep-server geen verkeerd beeld van de werkelijkheid oplevert.

**Begrippen:**
- **nep-server** (*mock*): code die zich voordoet als een andere server, met een antwoord dat jij bepaalt.
- **transport**: de onderste laag van een `httpx.Client`, die het netwerk op gaat; verwisselbaar, en `MockTransport` is de nep-versie.
- **functie als argument** (*callback*): een functie doorgeven in plaats van aanroepen (zonder haakjes), zodat de ander hem op het juiste moment aanroept.
- **`assert`**: gewone Python-controle die een `AssertionError` gooit als hij niet waar is; pytest toont erbij welke waarden het waren.
- **`pythonpath`**: de lijst mappen waarin Python modules zoekt; in `pyproject.toml` zetten we de projectmap erbij.

**Knoppen:** `uv run pytest -v` voor de namen · `uv run pytest -k naam` voor één test · `uv run pytest -x` om te stoppen bij de eerste fout.

**Foutmodi:** bestands- of functienaam zonder `test_` (test wordt niet gedraaid) · `base_url` vergeten bij de nep-client · een nep-antwoord dat niet lijkt op wat de echte server stuurt · een vaste waarde eisen voor iets dat niet vastligt, zoals de duur · alle controles in één `assert` met `and`.

## 10. Wat nu

Dit is de goede kant van het verhaal: schakel 5 met een geldig antwoord. De volgende stap (2b) is de andere kant: de vier faalschakels uit les 02c, en het gat dat we in [deel C](llm_client-c.md), sectie 6 vonden. Daar komt één nieuw stuk gereedschap bij — hoe je test dat er een fout *moet* komen — en daarna repareren we `chat()` op de vier punten die jij op 1 november zelf hebt gereproduceerd (ze staan in `VOORTGANG.md` onder *Open / wankel*), plus `"truncate": false` uit [FM-001](../../FAILURE_MODES.md).

**Jij schrijft (optioneel):** een tweede test die controleert wat `chat()` *verstuurt*, niet wat hij teruggeeft. Het mechanisme heb je nu gezien, en de uitvoer in sectie 5 laat zien wat er binnenkomt. De bedoeling: `"stream": false` en `"think": false` zitten in de body, en het pad is `/api/chat`. Die twee knoppen ken je uit [deel A](llm_client-a.md), *Regels 43–49 — Het verzoek opbouwen*: zonder `stream: false` komt het antwoord in losse stukjes binnen (les [02b](../02b-streaming-en-timeouts.md)), en zonder `think: false` denkt dit model eerst na, wat de meting vervuilt. Twee aanwijzingen: in `nep_ollama` kun je `request.content` lezen, en met `json.loads(...)` maak je van die tekst weer een dict. Zeg het maar als je wilt dat ik hem voordoe.
