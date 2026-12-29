# pytest — spiekbriefje

Tests schrijven en draaien. De theorie staat in les [02d](../02d-tests-en-pytest.md) en [02e](../02e-de-nep-server.md), onze eigen test in [`../code/bouwstap__2a-eerste-test.md`](../code/bouwstap__2a-eerste-test.md).

**Inhoud**
- [Namen: wat pytest vindt](#namen-wat-pytest-vindt)
- [Draaien](#draaien)
- [Controleren met assert](#controleren-met-assert)
- [Floats vergelijken: pytest.approx](#floats-vergelijken-pytestapprox)
- [De uitslag: punt, F en E](#de-uitslag-punt-f-en-e)
- [Een nep-server voor httpx](#een-nep-server-voor-httpx)
- [Testen dat er een fout komt: pytest.raises](#testen-dat-er-een-fout-komt-pytestraises)
- [src niet gevonden](#src-niet-gevonden)

## Namen: wat pytest vindt

| pytest zoekt | Regel |
|---|---|
| mappen | standaard de hele projectmap; wij zetten tests in `tests/` |
| bestanden | naam begint met `test_` (of eindigt op `_test.py`) |
| functies | naam begint met `test_` |

Een functie zonder `test_` wordt niet gedraaid: handig voor hulpfuncties.

## Draaien

```bash
uv run pytest                 # alles
uv run pytest -v              # met de naam van elke test
uv run pytest -x              # stop bij de eerste fout
uv run pytest -k chatresult   # alleen tests met dit stuk in de naam
uv run pytest tests/test_llm_client.py::test_geldig_antwoord_wordt_chatresult   # precies één
uv run pytest -q              # korte uitvoer
uv run pytest --tb=short      # bij rood: per stap alleen de regel waar het misging
uv run pytest -s              # laat print-regels uit de tests zien
```

Uitslag per test: `.` = passed, `F` = failed, `E` = fout buiten de test zelf (bijv. bij het inlezen).

## Controleren met assert

```python
assert 2 + 2 == 4       # waar: niets gebeurt
assert 2 + 2 == 5       # AssertionError → test faalt
```

`assert` is gewoon Python; pytest toont erbij welke waarden het waren:

```
E       AssertionError: assert 'hallo' == 'hallo wereld'
E         - hallo wereld        ← verwacht
E         + hallo               ← werkelijk
```

**De `where`-regels** (*where* = waarbij): bij een samengestelde controle zet pytest elke tussenwaarde op een eigen regel, steeds één stap dieper ingesprongen. Het plusje betekent: hoort bij de regel erboven.

```
E       assert False
E        +  where False = isinstance(None, ValueError)
E        +    where None = MeetFout("Geen getal: 'OVLD'").__cause__
```

Van boven naar beneden: de uitkomst, en dan waar elke waarde vandaan kwam. De schuldige is de waarde die je niet verwachtte (hier `None`). Twee tussenwaarden op hetzelfde niveau: de tweede begint met `and` in plaats van `where`. *Zie: les [02i](../02i-de-gevangen-fout-en-zijn-oorzaak.md), stap 2.*

Eén controle per regel, niet alles in één `assert ... and ...`: dan zie je meteen welke faalt.
Leg alleen vast wat vastligt. Een duur is niet vast: `assert result.seconds >= 0.0`, geen vaste waarde.

## Floats vergelijken: pytest.approx

```python
0.1 + 0.2 == 0.3                      # False: 0.30000000000000004
0.1 + 0.2 == pytest.approx(0.3)       # True
pytest.approx(0.3, rel=1e-3)          # relatieve tolerantie: een promille
pytest.approx(0.3, abs=0.01)          # absolute marge: 0,01
```

Standaard is `rel=1e-6`, een miljoenste van de waarde. Exact vergelijken mag bij tekst, tokenaantallen en statuscodes; alles wat berekend is met floats krijgt een tolerantie.
*Zie: les [02d](../02d-tests-en-pytest.md), stap 3 · [`../code/voorbeelden/test_tolerantie_voorbeeld.py`](../code/voorbeelden/test_tolerantie_voorbeeld.py).*

## De uitslag: punt, F en E

| Teken | Betekenis |
|---|---|
| `.` | geslaagd |
| `F` | *failed*: de test is gedraaid en er kwam een fout uit (niet alleen een `assert`: ook een `TypeError` in je code) |
| `E` | *error*: het ging mis buiten de test, bijv. bij het inlezen (`collected 0 items / 1 error`) |

**Eén uitslag per testfunctie, niet per regel.** Groen = de functie liep tot het eind zonder dat er een fout uit kwam. `assert` en `pytest.raises` kunnen een test alleen rood maken; groen is: niemand maakte bezwaar.
Bij een `F` toont pytest ook de waarden waarmee de functie werd aangeroepen (`a = 0.1, b = '0.2'`).
**Nooit gezien dat een test rood werd? Dan weet je niet of hij meet.** Schrijf hem vóór de reparatie, of sloop even iets.
*Zie: les [02d](../02d-tests-en-pytest.md), stap 5 en 6.*

## Een nep-server voor httpx

```python
def nep_ollama(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json=ANTWOORD_OK)      # ook: 404, kapotte body, ...

client = httpx.Client(
    transport=httpx.MockTransport(nep_ollama),        # functie doorgeven, niet aanroepen
    base_url="http://nep-ollama",                     # nodig: chat() post naar "/api/chat"
)
```

Geen netwerk, geen Ollama, geen GPU; een test draait in honderdsten van seconden.
In de nep-server is het verzoek te lezen: `request.method`, `request.url`, `request.content` (bytes).
Gebruik een **echt gemeten** antwoord als nep-antwoord; verzin er geen.
**`raise` of `return`?** Doe wat de echte server en het netwerk doen. Komt er niets terug (geen verbinding, timeout), dan `raise httpx.ConnectError(..., request=request)`. Komt er wél een antwoord, ook een slecht (404, geen JSON), dan `return httpx.Response(...)`: de fout maakt je eigen code (`raise_for_status()`, `.json()`). `raise httpx.Response(...)` geeft `TypeError: exceptions must derive from BaseException`.
**`json=None` is geen JSON `null`:** httpx leest het als "geen JSON meegegeven" en stuurt een lege body (`b''`), en dat is geen geldige JSON. Wil je echt `null` sturen, gebruik dan `content=b"null"`.
*Zie: [`tests/test_llm_client.py`](../../tests/test_llm_client.py) · bouwstap [2b, deel 3, sectie 8](../code/bouwstap__2b-3-antwoord-keuren.md#8-zelf-proberen) (de speelopdracht).*

**Stub of spion.** Een stub geeft alleen een antwoord terug en test dus de terugweg. Een spion bewaart ook wat hij binnenkrijgt, zodat de test na de aanroep kan controleren wat er *verstuurd* is:

```python
ontvangen: list[str] = []

def nep_multimeter(opdracht: str) -> str:
    ontvangen.append(opdracht)      # meekijken
    return "+1.00003E+01"

meet_spanning(10, nep_multimeter)
assert ontvangen == ["MEAS:VOLT:DC? 10"]
```

Met alleen een stub blijft een test groen als je code het verkeerde verzoek stuurt.
*Zie: les [02e](../02e-de-nep-server.md), stap 4 · [`../code/voorbeelden/test_spion_voorbeeld.py`](../code/voorbeelden/test_spion_voorbeeld.py).*

## Testen dat er een fout komt: pytest.raises

Een test die een fout verwacht, is groen als de soort fout komt die je noemt, en rood als er geen fout komt of een fout van een andere soort.

```python
with pytest.raises(LLMError):                             # groen als LLMError (of een kind ervan) komt
    chat(...)

with pytest.raises(LLMError, match="Geen verbinding"):    # én de melding bevat dit patroon
    chat(...)

with pytest.raises(LLMError) as excinfo:                  # de fout bewaren voor na het blok
    chat(...)
assert isinstance(excinfo.value.__cause__, httpx.ConnectError)   # controles ná het blok
assert excinfo.value.__cause__ is None    # zelf gegooid, zonder from (schakel 5)
```

| In het blok gebeurt | Uitslag |
|---|---|
| de genoemde soort, of een kind ervan | groen |
| geen fout | rood: `Failed: DID NOT RAISE LLMError` |
| een andere soort | rood: die fout gaat gewoon naar boven; pytest noemt de soort die je verwachtte niet, dus lees de onderste `E`-regel |

**`match` is een zoekpatroon (regex)**, en pytest zoekt het ergens in de melding: een stuk is genoeg. Tekens met een eigen betekenis: `( )` groepeert (de haakjes zelf worden niet gezocht), `?` maakt het teken ervoor optioneel, `.` is elk teken. De hele melding letterlijk: `match=re.escape(melding)`, met `import re`. Bij een mislukte match zegt pytest `Regex pattern did not match` en stelt zelf `re.escape()` voor.

| In `excinfo` | Wat |
|---|---|
| `excinfo.type` | de soort fout |
| `excinfo.value` | de fout zelf; `str(excinfo.value)` is de melding |
| `excinfo.value.__cause__` | de oorzaak uit `from e`; `None` als die er niet is |

Valkuilen: `pytest.raises(Exception)` is groen bij elke fout, ook bij een `TypeError` door een tikfout · een `assert` in het blok, na de regel die de fout geeft, draait nooit · zet alleen de aanroep in het blok, de voorbereiding ervoor · een fouttest is vaak meteen groen; zet de `except` in de code even uit om hem één keer rood te zien · een fouttest is ook groen als je code álles afkeurt; daarom hoort er altijd een test met een goed antwoord naast.

Van binnen: het oordeel valt in `__exit__` van `pytest.raises`, bij het verlaten van het blok. Zie [Python-spiekbriefje, *with*](python-spiekbriefje.md#with-werk-vooraf-en-achteraf-context-manager).
*Zie: les [02h](../02h-testen-dat-er-een-fout-komt.md) (`pytest.raises`, `match`) en [02i](../02i-de-gevangen-fout-en-zijn-oorzaak.md) (`excinfo`, de oorzaak) · bouwstap [2b, deel 1](../code/bouwstap__2b-1-geen-verbinding.md) (de test voor schakel 1) en [deel 3](../code/bouwstap__2b-3-antwoord-keuren.md) (eerst rood, dan repareren) · [`../code/voorbeelden/test_fout_verwacht_voorbeeld.py`](../code/voorbeelden/test_fout_verwacht_voorbeeld.py) en [`test_oorzaak_voorbeeld.py`](../code/voorbeelden/test_oorzaak_voorbeeld.py).*

## src niet gevonden

```
E   ModuleNotFoundError: No module named 'src'
```

pytest laadt het testbestand vanuit `tests/`, dus de projectmap zit niet in de zoeklijst van Python. Oplossing in `pyproject.toml`:

```toml
[tool.pytest.ini_options]
pythonpath = ["."]
```

Bij een script in `src/` is de oplossing anders: `uv run python -m src.run_baseline`, niet `python src/run_baseline.py`.
