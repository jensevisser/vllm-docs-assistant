# Les 02d — Tests: vastleggen dat het werkt

**Kernregel: een test is een herhaalbare keuring van je code, en een test die je nooit rood hebt zien worden, bewijst niets.**

## 1. Inleiding

**Waar we zijn:** `chat()` werkt. Voordat we hem verbouwen, maken we het meetinstrument waarmee we zien dat hij blijft werken.

```
  02a  het verzoek en het antwoord
  02b  streaming, wachten, de koude start
  02c  wat er onderweg mis kan gaan (vijf schakels)
  02d  een test: vastleggen dat het werkt          ← deze les
  02e  een nep-server: testen zonder Ollama
  02f  httpx van dichtbij: waar de nep-server inhaakt
        │
        └──▶ bouwstap 2a: onze eerste test, en zelf een spion schrijven
             daarna les 02h en 02i (testen dát er een fout komt) en bouwstap 2b

  zijpad:  02g  httpx.post of een eigen Client
```

**Wat je al weet:**
- de hele `chat()` uit de rondleiding: het verzoek opbouwen en versturen ([deel A](code/rondleiding__llm_client-a.md)), fouten opvangen ([deel B](code/rondleiding__llm_client-b.md)), fouten gooien en vertalen naar `LLMError` ([deel C](code/rondleiding__llm_client-c.md)), en het antwoord omzetten naar een `ChatResult` ([deel D](code/rondleiding__llm_client-d.md));
- de vijf schakels die kunnen falen: les [02c](02c-wat-er-mis-kan-gaan.md), sectie 4;
- dat een float niet precies is wat hij lijkt: het [Python-spiekbriefje](naslag/python-spiekbriefje.md). Dat komt hier terug.

Aan alle vier de delen van `chat()` komen we in bouwstap 2b.

**Waarom deze les nu:** in bouwstap 2b veranderen we `chat()` op vijf punten:
- een vangnet voor fouten die er nu langs glippen;
- een smallere `except`;
- een betere waarschuwing;
- een extra controle op het antwoord;
- `"truncate": false` in het verzoek.

Elke wijziging kan iets anders breken. En met de hand ga je dat niet elke keer controleren.

Eén opmerking over de volgorde. De eerste test staat al in de repo (bouwstap 2a); hij is geschreven vóór deze les bestond. De uitleg daarbij is daarna herschreven, zodat die alleen nog over onze eigen test gaat. De theorie staat nu hier en in [les 02e](02e-de-nep-server.md) en [02f](02f-httpx-van-dichtbij.md). Lees dus eerst deze drie lessen, en daarna [`code/bouwstap__2a-eerste-test.md`](code/bouwstap__2a-eerste-test.md).

**Na deze les kun je:**
- een testbestand lezen, draaien en de foutmelding van pytest van onder naar boven lezen;
- uitleggen wat `assert` precies vergelijkt, en waarom `==` bij floats een valkuil is;
- uitleggen waarom pytest soms zegt dat er niets te draaien viel;
- uitleggen waarom je een test eerst rood wilt zien.

**Nieuwe begrippen (4):** een test · `assert` · pytest · eerst rood, dan groen.

## 2. Het probleem

Je hebt `chat()` gebouwd en hem één keer met de hand geprobeerd: er kwam een antwoord, de `404` gaf een nette melding, de timeout ook. Mooi. Maar dat was *toen*.

Nu komen er vijf wijzigingen. Na elke wijziging zou je alles opnieuw moeten doornemen: Ollama starten, wachten tot het model geladen is, een goed verzoek, een `404`, een timeout, een verbinding die er niet is.

Dat is elke keer een paar minuten werk, dus je doet het niet elke keer. En dan verandert er op een dag iets kleins, waardoor de timeout-melding stuk is. Dat merk je pas weken later, als je een meting niet kunt verklaren.

Dat is het verschil tussen *ik heb het één keer gezien* en *het wordt elke keer opnieuw gecontroleerd*. In jouw vak: een instrument waarvan iemand zegt dat het goed is, tegenover een instrument met een keuringsrapport dat je kunt herhalen.

## 3. Het idee in het kort

Een **test** is een klein stukje code dat jouw code draait met een bekende invoer. Daarna controleert hij of eruit komt wat je verwacht. Je schrijft die controle één keer op. Opnieuw doen kost daarna een halve seconde, dus doe je het wel elke keer. Het resultaat is geen tekst om te lezen, maar een uitspraak: goed of niet goed.

## 4. Hoe het werkt, stap voor stap

### Stap 1 — Wat een test is

Een test is gewoon een functie zonder argumenten. Hij doet twee dingen: iets uitvoeren, en daarna controleren of het resultaat klopt. Komt die functie er zonder fout door, dan is de test geslaagd.

Het voorbeeld staat in [`code/voorbeelden/test_meting_voorbeeld.py`](code/voorbeelden/test_meting_voorbeeld.py):

```python
def naar_volt(aflezing: str) -> float:
    """Zet een aflezing als "10.0003 V" om naar een getal in volt."""
    getal, eenheid = aflezing.split()
    if eenheid == "mV":
        return float(getal) / 1000
    return float(getal)


def test_volt_blijft_volt() -> None:
    assert naar_volt("10.0003 V") == 10.0003


def test_millivolt_wordt_volt() -> None:
    assert naar_volt("250 mV") == 0.25
```

Boven staat code die iets doet, daaronder twee tests die hem gebruiken. Meer is het niet: twee gevallen die je met de hand ook zou proberen, maar nu opgeschreven zodat de computer ze elke keer opnieuw doet.

```bash
uv run pytest notes/code/voorbeelden/test_meting_voorbeeld.py -v
```

```
collecting ... collected 2 items

notes/code/voorbeelden/test_meting_voorbeeld.py::test_volt_blijft_volt PASSED [ 50%]
notes/code/voorbeelden/test_meting_voorbeeld.py::test_millivolt_wordt_volt PASSED [100%]

============================== 2 passed in 0.01s ===============================
```

### Stap 2 — `assert`: de controle

Controleren doe je met **`assert`**, gevolgd door iets dat waar moet zijn. Is het waar, dan gebeurt er niets en loopt de functie door. Is het niet waar, dan stopt Python met een `AssertionError`, en daarmee faalt de test.

```python
assert 2 + 2 == 4       # waar: niets gebeurt
assert 2 + 2 == 5       # AssertionError
```

`assert` is geen pytest-ding maar gewoon Python. Wat pytest eraan toevoegt, is de uitleg bij een mislukte controle. Ik heb in het voorbeeld even `10.0003` in `10.0` veranderd. Dan krijg je dit:

```
=================================== FAILURES ===================================
____________________________ test_volt_blijft_volt _____________________________

    def test_volt_blijft_volt() -> None:
>       assert naar_volt("10.0003 V") == 10.0
E       AssertionError: assert 10.0003 == 10.0
E        +  where 10.0003 = naar_volt('10.0003 V')

notes/code/voorbeelden/test_meting_voorbeeld.py:17: AssertionError
=========================== short test summary info ============================
FAILED notes/code/voorbeelden/test_meting_voorbeeld.py::test_volt_blijft_volt
========================= 1 failed, 1 passed in 0.03s ==========================
```

Lees het van onderen, net als een foutmelding met lagen ([les 02c, stap 4](02c-wat-er-mis-kan-gaan.md#stap-4--de-oorzaak-bewaren-en-een-foutmelding-van-onderen-lezen)):

1. onderaan: welke test faalde, en dat de andere wel slaagde;
2. daarboven: in welk bestand en op welke regel;
3. daarboven: de vergelijking zelf, `10.0003 == 10.0`, met de `>` die de regel aanwijst;
4. de regel met `+ where`: waar die 10.0003 vandaan kwam.

Die `+ where`-regel is het verschil met een kale Python-`assert`: die zegt alleen dát het misging, niet met welke waarden. Zo hoef je niet eerst een `print` toe te voegen om te zien wat eruit kwam.

### Stap 3 — Wat `assert` precies vergelijkt

`==` betekent **exact gelijk**, en dat is bij floats bijna nooit wat je bedoelt. Probeer maar:

```bash
uv run python -c "print(0.1 + 0.2); print(0.1 + 0.2 == 0.3)"
```

```
0.30000000000000004
False
```

Een computer bewaart een getal in bits. 0,1 en 0,2 passen daar niet precies in, net zoals ⅓ niet precies in een decimaal getal past. De som zit er een fractie naast, en `== 0.3` is dus onwaar. Op het [Python-spiekbriefje, *Plaatshouders in tekst*](naslag/python-spiekbriefje.md#plaatshouders-in-tekst-s-en-2f) stond dit al bij het afronden: 2,675 ligt opgeslagen als 2,67499999999999982.

In een test ziet dat er zo uit (uit [`code/voorbeelden/test_tolerantie_voorbeeld.py`](code/voorbeelden/test_tolerantie_voorbeeld.py), met de controle hernoemd naar `test_`):

```
>       assert som(0.1, 0.2) == 0.3
E       assert 0.30000000000000004 == 0.3
E        +  where 0.30000000000000004 = som(0.1, 0.2)
```

De oplossing: geef een **tolerantie** op in plaats van een exacte waarde. Daar heeft pytest gereedschap voor: `pytest.approx`.

```python
import pytest

def test_som_met_tolerantie() -> None:
    assert som(0.1, 0.2) == pytest.approx(0.3)
```

Dat slaagt. `approx` gebruikt standaard een relatieve tolerantie van 1·10⁻⁶: een miljoenste van de waarde. Je kunt hem ook zelf zetten. `pytest.approx(0.3, rel=1e-3)` geeft een promille, `pytest.approx(0.3, abs=0.01)` een absolute marge van 0,01. Dat is precies de afweging die je bij meten ook maakt: welke afwijking is nog in orde?

In onze eigen test komt dit niet voor, want tokens en teksten zijn exact. Maar het geldt voor elke berekende waarde. In Sprint 1 gaan we cosine similarity berekenen, en dan heb je `approx` nodig.

### Stap 4 — Hoe pytest je tests vindt

**pytest** is een programma dat je tests zoekt, draait en de uitslag toont. Het zoekt op naam:

| pytest zoekt | Regel |
|---|---|
| bestanden | de naam begint met `test_` (of eindigt op `_test.py`) |
| functies daarin | de naam begint met `test_` |

Een afspraak, geen natuurwet, maar wel een strenge: een functie zonder `test_` ervoor wordt **niet** gedraaid. In het voorbeeldbestand staat daarom onderaan expres dit:

```python
def controleer_nul() -> None:
    """Deze controle is fout, maar pytest draait hem niet: de naam begint niet met test_."""
    assert naar_volt("0 V") == 1.0
```

Die controle is onzin: `0 V` is geen 1 volt. Toch zag je hierboven `collected 2 items` en `2 passed`. Pytest heeft hem niet eens bekeken.

Handig voor hulpfuncties, maar ook een valkuil. Noem je een test per ongeluk `controleer_timeout`, dan draait hij nooit, en denk je dat alles goed is.

Hetzelfde geldt voor bestandsnamen. Wijs je pytest naar een bestand zonder `test_` in de naam, dan vindt hij niets:

```bash
uv run pytest notes/code/voorbeelden/functie_als_argument.py
```

```
collected 0 items

============================ no tests ran in 0.01s =============================
```

Let op dat dit **geen foutmelding** is. Er staat geen rood en geen `FAILED`. Als je snel kijkt, lijkt "no tests ran" bijna op succes.

Zonder argumenten kijkt pytest in de mappen die in `pyproject.toml` staan:

```toml
[tool.pytest.ini_options]
pythonpath = ["."]
testpaths = ["tests"]
```

`testpaths = ["tests"]` zegt: zoek alleen in `tests/`. Daarom draait `uv run pytest` alleen onze projecttests, en niet de voorbeeldbestanden in `notes/`. Die haal je er met de hand bij, zoals hierboven. Wat `pythonpath` doet, staat in de [bouwuitleg, sectie 4](code/bouwstap__2a-eerste-test.md#4-waarom-pytest-src-eerst-niet-kon-vinden).

### Stap 5 — De uitslag lezen: punt, F en E

Tijdens het draaien zet pytest voor elke test één teken op je scherm:

| Teken | Betekenis |
|---|---|
| `.` | geslaagd |
| `F` | *failed*: de test is gedraaid en er kwam een fout uit |
| `E` | *error*: het ging mis **buiten** de test zelf, bijvoorbeeld bij het inlezen van het bestand |

Een `F` is dus niet alleen een mislukte `assert`. Ook een gewone fout in de code die je test, geeft een `F`. Dan toont pytest de hele weg erheen:

```
    def test_met_een_fout_erin() -> None:
>       assert som(0.1, "0.2") == pytest.approx(0.3)
               ^^^^^^^^^^^^^^^

notes/code/voorbeelden/test_tolerantie_voorbeeld.py:29:
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

a = 0.1, b = '0.2'

    def som(a: float, b: float) -> float:
>       return a + b
               ^^^^^
E       TypeError: unsupported operand type(s) for +: 'float' and 'str'
```

Let op wat je hier gratis krijgt: `a = 0.1, b = '0.2'`, de waarden waarmee `som` werd aangeroepen. Bij het zoeken naar een fout is dat vaak het halve werk.

Een `E` zag je in bouwstap 2a al, toen het testbestand zelf niet ingelezen kon worden:

```
collected 0 items / 1 error
...
E   ModuleNotFoundError: No module named 'src'
```

Nul tests gedraaid, één fout. Dat is iets anders dan een rode test, en je lost het ook anders op.

### Stap 6 — Eerst rood, dan groen

Nog één gewoonte, en het is de belangrijkste van deze les: **een test die je nooit rood hebt zien worden, bewijst niets.**

Een test die per ongeluk niets controleert, is groen. Een test met een verkeerde naam wordt niet gedraaid, en dan is de uitslag ook groen. Een test die een regel code test die nooit wordt uitgevoerd: groen. In alle drie de gevallen denk je dat je iets hebt vastgelegd, terwijl je niets hebt.

De remedie is simpel: zorg dat je de test één keer hebt zien falen om de reden die je bedoelt. Dat kan op twee manieren:

1. **Schrijf de test voordat je repareert.** Hij faalt, want het probleem is er nog. Dan repareer je, en hij wordt groen. Je hebt dan niet alleen de reparatie, maar ook het bewijs dat de test de reparatie echt meet.
2. **Sloop even iets.** Verander de verwachte waarde, of haal een regel uit de code weg, kijk of de test rood wordt, en zet het terug.

In bouwstap 2b doen we de eerste variant, voor alle vijf de reparaties: eerst de test die de huidige fout laat zien, dan de reparatie. Zo controleer je in een meetopstelling ook eerst of je detector een signaal *kan* zien. Pas daarna verbind je conclusies aan het ontbreken ervan.

## 5. Knoppen en keuzes

- **Eén controle per regel of alles in één `assert`?** Eén per regel: dan zegt de melding meteen welke faalde. Met `and` zie je alleen dat het geheel niet klopte.
- **Exact of met tolerantie?** Teksten, tokenaantallen en statuscodes: exact. Alles wat berekend is met floats: `pytest.approx`, met een tolerantie die je kunt uitleggen.
- **Wat leg je vast en wat laat je vrij?** Alleen wat echt vastligt. De duur van een aanroep bijvoorbeeld niet. Daarvan controleren we alleen dat het een zinnig getal is.
- **Vlaggen die je echt gebruikt:** `-v` (naam per test), `-q` (kort), `-x` (stop bij de eerste fout), `-k naam` (alleen tests met dit stuk in de naam), en een los pad of `bestand::functie` voor precies één test. Ze staan op het [pytest-spiekbriefje](naslag/pytest-spiekbriefje.md).
- **Hoeveel moet je testen?** Elke schakel die kan falen en elke reparatie die we doen. Niet elk denkbaar geval: een test die nooit rood kan worden, is onderhoud zonder opbrengst.

## 6. Waar het misgaat

| Symptoom | Oorzaak |
|---|---|
| `no tests ran`, maar je denkt dat alles goed is | bestands- of functienaam begint niet met `test_` |
| Test is altijd groen, ook als je de code sloopt | geen `assert`, een `assert` op iets dat altijd waar is, of de test wordt niet gedraaid |
| Test faalt op een getal dat er goed uitziet | `==` op floats; `0.1 + 0.2` is niet `0.3` |
| Test faalt en je weet niet welke controle | alle controles in één `assert ... and ...` |
| Test die soms faalt zonder dat er iets veranderde | een waarde vastgelegd die niet vastligt, zoals een duur |

**Uitgewerkt voorbeeld.** Je schrijft een test voor de timeout en noemt hem `controleer_timeout`. Je draait `uv run pytest` en leest `1 passed`. Alles lijkt goed. Maar die 1 is je oude test; die van de timeout is nooit gedraaid, want zijn naam begint niet met `test_`.

Een maand later verbouw je de foutafhandeling, de timeout-melding gaat stuk, en geen enkele test wordt rood.

Dit is dezelfde soort fout als een foutmodus die stil faalt ([FM-001](../FAILURE_MODES.md#fm-001-ollama-kort-een-te-lange-prompt-stil-in)): niet een verkeerd antwoord, maar géén antwoord. Je merkt het alleen als je het **aantal** gedraaide tests leest, en niet alleen de kleur. En als je de test één keer rood hebt gezien (stap 6).

## 7. Zelf proberen

```bash
uv run pytest notes/code/voorbeelden/test_meting_voorbeeld.py -v
```

Verwacht: `collected 2 items` en twee keer `PASSED`, in ongeveer 0,01 s.

```bash
uv run pytest notes/code/voorbeelden/test_tolerantie_voorbeeld.py -v
uv run python -c "print(0.1 + 0.2)"
```

Verwacht: één test die slaagt, en daaronder `0.30000000000000004`.

```bash
uv run pytest
```

Verwacht: alleen onze twee projecttests, `2 passed`: de stub uit bouwstap 2a en je eigen spion-test. De voorbeeldbestanden tellen niet mee, door `testpaths`.

**Speelopdrachten** (optioneel):
1. Verander in `test_volt_blijft_volt` de verwachte waarde in `10.0` en draai opnieuw. Let op de laatste zes regels.
2. Hernoem in [`test_tolerantie_voorbeeld.py`](code/voorbeelden/test_tolerantie_voorbeeld.py) de functie `controleer_zonder_tolerantie` naar `test_zonder_tolerantie` en draai. Let op het getal in de melding. Hernoem daarna `controleer_met_een_fout_erin`, vergelijk de twee meldingen, en let op wat er bij de tweede extra staat.
3. Hernoem `test_millivolt_wordt_volt` naar `controleer_millivolt` en draai opnieuw. Let op het getal achter `collected`.

## 8. Analogie

**Een test is een keuringsrapport, geen meting.** Een meting geeft een waarde met een onzekerheid. Een keuring zegt: binnen tolerantie, ja of nee.

Een test doet hetzelfde met code: de procedure staat vast, de uitkomst is goed of niet goed, en iemand anders kan hem overdoen en hetzelfde krijgen. Daarom schrijf je hem op in een bestand in plaats van hem één keer met de hand te doen.

**Waar de vergelijking ophoudt:**
- Een keuringsrapport noemt de onzekerheid van de meting zelf. Een test is binair: groen of rood. De tolerantie moet je er zelf in zetten (`pytest.approx`), en als je dat vergeet, keurt hij op oneindige precisie.
- Een keuring dekt wat in de procedure staat. Dat geldt ook voor een test. Maar daar is de verleiding groter om te denken dat "alle tests groen" betekent dat alles werkt. Het betekent alleen: de gevallen die je hebt opgeschreven, werken.

## 9. Samenvatting

**Kern:** een test is een functie die jouw code met een bekende invoer draait en met `assert` controleert of het resultaat klopt. Pytest vindt tests op naam, draait ze en toont per test een `.`, `F` of `E`, met bij een fout de waarden erbij. `==` betekent exact gelijk, dus berekende floats vergelijk je met `pytest.approx`. En een test die je nooit rood hebt zien worden, bewijst niets.

**Begrippen:**
- **Test**: functie zonder argumenten die iets uitvoert en daarna controleert; komt hij er zonder fout door, dan is hij geslaagd.
- **`assert`**: gewone Python-controle die een `AssertionError` gooit als hij niet waar is; pytest toont erbij welke waarden het waren.
- **pytest**: zoekt bestanden en functies waarvan de naam met `test_` begint, draait ze en toont de uitslag.
- **Eerst rood, dan groen**: je wilt een test één keer hebben zien falen om de reden die je bedoelt, anders weet je niet of hij meet.

**Knoppen:** één controle per regel · exact of `pytest.approx` (`rel`, `abs`) · `-v`, `-q`, `-x`, `-k`, `bestand::functie` · `testpaths` en `pythonpath` in `pyproject.toml`.

**Foutmodi:** naam zonder `test_` (draait nooit; `no tests ran` leest als succes) · test zonder `assert` · `==` op floats · alles in één `assert` · een waarde vastleggen die niet vastligt.

## 10. Wat we hiermee gaan bouwen

Een test heeft een invoer nodig die vastligt. Dat is precies wat de echte Ollama niet geeft: hetzelfde model gaf met dezelfde prompt en dezelfde seed op 25 oktober 53 tokens en op 1 november 43.

En twee van de vijf schakels uit [les 02c](02c-wat-er-mis-kan-gaan.md) kun je met de echte server helemaal niet maken. Daarom zetten we in de volgende les iets neps op de plaats van Ollama: les [02e](02e-de-nep-server.md).
