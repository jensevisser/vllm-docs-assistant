# Les 02h — Testen dát er een fout komt

**Kernregel: een test voor een foutpad slaagt als de juiste fout komt, en faalt als er geen fout komt of een andere.**

## 1. Inleiding

**Waar we zijn:** de goede kant van `chat()` ligt vast. Nu de vijf manieren waarop het mis kan gaan.

```
  02c  wat er mis kan gaan (vijf schakels)
  02d  een test: assert, pytest, eerst rood dan groen
  02e  de nep-server: stub en spion
  02f  httpx van dichtbij: waar de nep-server inhaakt
        └──▶ bouwstap 2a: het goede antwoord, en je eigen spion   (af)
  02h  testen dát er een fout komt                                ← deze les
        └──▶ bouwstap 2b: de vijf faalschakels, en de reparaties
```

**Wat je al weet:**
- uit les [02d](02d-tests-en-pytest.md): wat een test is, dat een fout in de test een `F` geeft, en dat een test die nooit rood kan worden niets bewijst (stap 6);
- uit les [02e](02e-de-nep-server.md), stap 5: het testplan, één nep-antwoord per schakel. Voor schakel 1 en 2 gooit de nep-server zelf een fout;
- uit de rondleiding [deel B](code/llm_client-b.md): `try / except`, en dat een fout die niemand opvangt naar boven gaat;
- uit [deel C](code/llm_client-c.md): `raise`, een eigen fouttype als `MeetFout`, en `raise ... from e`, dat de oorzaak bewaart.

**Waarom deze les nu:** in bouwstap 2a was het goede resultaat een `ChatResult`. In bouwstap 2b is het goede resultaat een **fout**: geen verbinding moet een `LLMError` geven. Alles uit les 02d gaat ervan uit dat een test slaagt als er niets misgaat. Hier moet het andersom.

**Na deze les kun je:**
- een test schrijven die slaagt als er een bepaalde fout komt, en zeggen wanneer hij rood wordt;
- controleren welke melding de fout heeft, zonder in de val van de speciale tekens te lopen;
- de gevangen fout bekijken en controleren dat de oorzaak bewaard is;
- twee manieren herkennen waarop zo'n test groen is om de verkeerde reden.

**Nieuwe begrippen (3):** een verwachte fout (`pytest.raises`) · de melding als zoekpatroon (`match`) · de gevangen fout en zijn oorzaak (`excinfo`).

Er komt één nieuwe Python-vorm in voor: `with`. Die leg ik uit in de bouwuitleg van 2b. Hier lees je hem als vaste zinsbouw (stap 1).

Alle voorbeelden staan in [`code/voorbeelden/test_fout_verwacht_voorbeeld.py`](code/voorbeelden/test_fout_verwacht_voorbeeld.py). Het is de multimeter uit deel C: `lees("OVLD")` moet een `MeetFout` geven, want "OVLD" is geen getal.

```python
def lees(antwoord: str) -> float:
    """Zet het antwoord van een multimeter om naar een getal in volt."""
    try:
        return float(antwoord)
    except ValueError as e:
        raise MeetFout(f"Geen getal: '{antwoord}' (bereik overschreden?)") from e
```

## 2. Het probleem

We willen vastleggen dat `lees("OVLD")` een `MeetFout` geeft. Met wat je nu weet, zijn er twee pogingen.

**Poging 1: aanroepen en controleren.**

```python
def controleer_naief() -> None:
    waarde = lees("OVLD")
    assert waarde is None
```

Hernoemd naar `test_naief` en gedraaid (echt gedraaid, ingekort):

```
>           raise MeetFout(f"Geen getal: '{antwoord}' (bereik overschreden?)") from e
E           test_fout_verwacht_voorbeeld.MeetFout: Geen getal: 'OVLD' (bereik overschreden?)
...
FAILED notes/code/voorbeelden/test_fout_verwacht_voorbeeld.py::test_naief - t...
1 failed in 0.03s
```

Rood, terwijl `lees()` precies doet wat hij moet. De test komt nooit bij de `assert`: de fout gaat naar boven (deel B), de test stopt, en pytest noteert een `F` (les 02d, stap 5).

**Poging 2: de fout zelf opvangen.**

```python
def test_met_try() -> None:
    try:
        lees("OVLD")
    except MeetFout:
        pass
```

Groen. Maar kijk wat er gebeurt met een gewone meetwaarde, die géén fout geeft:

```python
def test_met_try_zonder_fout() -> None:
    try:
        lees("+1.00003E+01")
    except MeetFout:
        pass
```

Ook groen. Er wordt niets gecontroleerd: komt er een fout, dan vang je hem op; komt er geen, dan gebeurt er niets. Stel dat iemand `lees()` "repareert" door bij een fout `0.0` terug te geven. Dan blijft deze test groen. Dit is de test uit les 02d, stap 6 die nooit rood kan worden.

Je hebt dus iets anders nodig: een test die **groen** is als de fout komt, en **rood** als hij niet komt.

## 3. Het idee in het kort

pytest heeft daar gereedschap voor: **`pytest.raises`**. Je zet het om de regel die de fout moet geven, en zegt vooraf welke soort fout je verwacht. Komt die, dan is de test groen en vangt pytest de fout op. Komt er geen fout, of een andere, dan is de test rood. Daarna kun je de gevangen fout zelf bekijken: zijn melding (welke schakel?) en zijn oorzaak (is hij goed vertaald?).

## 4. Hoe het werkt, stap voor stap

### Stap 1 — Een verwachte fout: `pytest.raises`

```python
def test_ovld_geeft_meetfout() -> None:
    with pytest.raises(MeetFout):
        lees("OVLD")
```

Lees het als: *"in het ingesprongen blok hieronder moet een `MeetFout` komen."* De regel met `with` zet een vangnet klaar. Het ingesprongen blok is waar de fout moet vallen. Na het blok kijkt pytest of hij gevallen is. Hoe `with` werkt, komt in de bouwuitleg.

Deze **verwachte fout**, het eerste nieuwe begrip, kent drie uitkomsten:

| Wat er in het blok gebeurt | Uitslag |
|---|---|
| de verwachte soort fout | groen: de fout is opgevangen, de test gaat door na het blok |
| geen fout | rood: `Failed: DID NOT RAISE MeetFout` |
| een andere soort fout | rood: die fout gaat gewoon naar boven |

De tweede rij, met een gewone meetwaarde in het blok (echt gedraaid):

```
    def test_geen_fout() -> None:
        """Rood: er komt geen fout, want dit is een gewoon getal."""
>       with pytest.raises(MeetFout):
             ^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE MeetFout
```

*DID NOT RAISE* betekent: de fout bleef uit. Dit is de rode test die poging 2 nooit kon geven.

De derde rij, met `pytest.raises(ZeroDivisionError)` om `lees("OVLD")` heen: onderaan de melding staat gewoon de `MeetFout`, net als bij poging 1. `pytest.raises` vangt dus alleen de soort die je noemt, precies zoals `except` (deel B). Ook de regel uit deel C geldt: noem je een ouder, dan vang je ook de kinderen. `pytest.raises(LLMError)` vangt dus straks ook een `LLMTimeoutError`, mochten we die ooit maken.

Eigenlijk is `pytest.raises` een `except` met een controle erbij: "en als er níets te vangen viel, is dat een fout".

### Stap 2 — Welke melding: `match`

In ons project geven alle vijf schakels dezelfde soort fout, `LLMError` (les [02c](02c-wat-er-mis-kan-gaan.md), stap 3). Dat was een bewuste keuze, maar het betekent dat `pytest.raises(LLMError)` bij elke schakel groen is. Een test voor schakel 1 blijft ook groen als `chat()` per ongeluk de timeout-melding geeft. Wat de schakels onderscheidt, is de **melding**.

Daarvoor heeft `pytest.raises` een tweede argument, `match`:

```python
def test_melding_met_stukje() -> None:
    with pytest.raises(MeetFout, match="Geen getal"):
        lees("OVLD")
```

pytest zoekt `"Geen getal"` ergens in de melding. Een stuk is genoeg; de hele melding hoeft niet.

Nu de val. Je zou denken: dan zet ik voor de zekerheid de hele melding erin.

```python
    with pytest.raises(MeetFout, match="Geen getal: 'OVLD' (bereik overschreden?)"):
        lees("OVLD")
```

Echt gedraaid:

```
E       AssertionError: Regex pattern did not match.
E         Expected regex: "Geen getal: 'OVLD' (bereik overschreden?)"
E         Actual message: "Geen getal: 'OVLD' (bereik overschreden?)"
E        Did you mean to `re.escape()` the regex?
```

Rood, terwijl de twee teksten teken voor teken gelijk zijn. De reden staat in de eerste regel: *regex pattern*. `match` is geen gewone tekst, maar een **zoekpatroon**, het tweede nieuwe begrip. De vakterm is *regular expression*, kort *regex*: een kleine taal waarin een paar tekens een eigen betekenis hebben. Drie daarvan staan in onze meldingen:

| Teken | Betekenis in een zoekpatroon | Waar het in onze meldingen staat |
|---|---|---|
| `( )` | groepeert; de haakjes zelf worden niet gezocht | `(koude start? model te groot?)` |
| `?` | het teken ervoor mag ontbreken | `draait de server?` |
| `.` | elk willekeurig teken | `Timeout na 120.0 s`, `message.content` |

Het patroon hierboven zoekt dus `... 'OVLD' bereik overschreden` (met of zonder de laatste `n`), zónder haakjes eromheen. De echte melding heeft wel haakjes, dus er is geen match.

De punt is verraderlijk op een andere manier: hij past op elk teken, dus ook op een echte punt. `match="120.0"` is groen, maar zou ook groen zijn bij `120x0`. Dat breekt niets, het is alleen ruimer dan je denkt.

Er zijn twee nette oplossingen:
1. **Een stuk zonder speciale tekens**, zoals `match="Geen getal"`. Meestal is dat genoeg, en de test breekt niet als je de rest van de melding later herschrijft.
2. **`re.escape(melding)`**, als je de hele melding wilt vastleggen. `re` is de module van Python voor zoekpatronen (`import re`), en `escape` zet voor elk speciaal teken een `\`, zodat het weer gewoon een teken is. Echt gedraaid:

   ```
   Geen\ getal:\ 'OVLD'\ \(bereik\ overschreden\?\)
   ```

   De haakjes en het vraagteken hebben nu een `\` ervoor. Meer hoef je van regex voor onze tests niet te weten.

### Stap 3 — De gevangen fout zelf: `excinfo`

Soms wil je meer weten dan "de juiste soort, met deze tekst". Dan geef je het vangnet een naam:

```python
def test_bekijk_de_fout() -> None:
    with pytest.raises(MeetFout) as excinfo:
        lees("OVLD")
    print()
    print("excinfo.type            :", excinfo.type)
    print("str(excinfo.value)      :", str(excinfo.value))
    print("excinfo.value.__cause__ :", repr(excinfo.value.__cause__))
```

`as excinfo` geeft het vangnet de naam `excinfo` (*exception info*). Na het blok zit de gevangen fout erin. Dit is het derde nieuwe begrip. pytest laat `print` normaal niet zien; met `-s` wel (echt gedraaid):

```bash
uv run pytest notes/code/voorbeelden/test_fout_verwacht_voorbeeld.py -k bekijk -s -q
```

```
excinfo.type            : <class 'test_fout_verwacht_voorbeeld.MeetFout'>
str(excinfo.value)      : Geen getal: 'OVLD' (bereik overschreden?)
excinfo.value.__cause__ : ValueError("could not convert string to float: 'OVLD'")
.
1 passed, 8 deselected in 0.01s
```

- **`excinfo.type`**: de soort fout die gevangen werd.
- **`excinfo.value`**: de fout zelf, het object dat `raise` gooide. `str(...)` geeft de melding.
- **`excinfo.value.__cause__`**: de oorzaak die `from e` eraan hing (deel C, sectie 4). Hier de oorspronkelijke `ValueError` van `float()`. Namen met twee lage streepjes aan beide kanten zijn van Python zelf, net als `__name__` uit deel A.

**Waarom de oorzaak controleren?** De melding zegt wat `chat()` dácht dat er misging; de oorzaak zegt wat er écht gebeurde. Meestal is dat hetzelfde, maar niet altijd. In les [02f](02f-httpx-van-dichtbij.md), sectie 6 zag je een geval waar ze uit elkaar lopen: de melding zei "geen geldige JSON", terwijl de oorzaak een ontbrekend adres was. Een test die alleen naar de melding kijkt, was daar groen geweest.

Zo leg je de oorzaak vast:

```python
def test_oorzaak_is_bewaard() -> None:
    with pytest.raises(MeetFout) as excinfo:
        lees("OVLD")
    assert isinstance(excinfo.value.__cause__, ValueError)
```

De `assert` staat **ná** het blok, niet erin; waarom, staat in sectie 6. In het voorbeeldbestand staat ook `lees_zonder_oorzaak()`, die de oorzaak weggooit met `from None` (deel C). Dezelfde test daarop (echt gedraaid):

```
>       assert isinstance(excinfo.value.__cause__, ValueError)
E       assert False
E        +  where False = isinstance(None, ValueError)
E        +    where None = MeetFout("Geen getal: 'OVLD'").__cause__
```

Lees de `where`-regels van boven naar beneden (les 02d, stap 2): `__cause__` is `None`, dus er hangt geen oorzaak aan. Dat is de foutmodus "oorzaak weggegooid" uit les 02c, nu door een test betrapt.

### Stap 4 — Terug naar `chat()`: de nep-server laat het transport falen

Hier komt geen nieuw begrip bij, alleen een toepassing. Les 02e (stap 5) en 02f (stap 5) zeiden het al: voor schakel 1 en 2 geeft de nep-server geen antwoord, maar gooit hij zelf de fout die het echte transport zou gooien. Dat is de `raise` uit deel C, in de functie die je aan `MockTransport` geeft. `MockTransport` geeft die fout door alsof het netwerk faalde, op station ③.

Zelf proberen (Ollama hoeft niet te draaien):

```bash
uv run python -c "
import httpx
from src.llm_client import chat

def nep_ollama(request):
    raise httpx.ConnectError('[Errno 111] Connection refused', request=request)

client = httpx.Client(transport=httpx.MockTransport(nep_ollama), base_url='http://nep-ollama')
chat('qwen3.5:9b', [{'role': 'user', 'content': 'hallo'}], client=client)
"
```

Echt gedraaid, alleen de regels met `File` en code weggelaten:

```
Traceback (most recent call last):
httpx.ConnectError: [Errno 111] Connection refused

The above exception was the direct cause of the following exception:

Traceback (most recent call last):
src.llm_client.LLMError: Geen verbinding met Ollama op http://localhost:11434; draait de server?
```

Dezelfde twee lagen als in les 02c, stap 4, maar nu zonder een poort waar niets luistert. In een test vang je de onderste laag met `pytest.raises(LLMError, ...)`, en is de bovenste laag `excinfo.value.__cause__`.

**Let op het adres in de melding:** `localhost:11434`, terwijl onze nep-client `http://nep-ollama` heeft. `chat()` zet zijn eigen parameter `base_url` in de melding, en die houdt zijn standaardwaarde als je een eigen client meegeeft. In een test maakt dat niet uit, want we zoeken op `"Geen verbinding"`. Maar geeft de meetlat in bouwstap 4 een client mee met een ander adres, dan noemt de melding het verkeerde adres. Dat nemen we mee in 2b.

## 5. Knoppen en keuzes

- **Welke soort verwacht je?** Zo nauw als kan. Bij ons `LLMError`, nooit `Exception` (sectie 6 laat zien waarom).
- **Hoeveel van de melding?** Een stuk dat de schakel noemt, zonder `( )` of `?`: `"Geen verbinding"`, `"Timeout na"`, `"HTTP 404"`, `"geen geldige JSON"`. Dat legt de schakel vast en laat de rest van de tekst vrij. Wil je de hele melding vastleggen, omdat de exacte tekst ertoe doet, gebruik dan `re.escape`.
- **De oorzaak controleren of niet?** Wel als je code een fout vertaalt met `from e`, en dat doet `chat()` bij schakel 1 tot en met 4. Dan legt de test vast dat de vertaling bij de juiste schakel gebeurde. Bij schakel 5 gooit `chat()` zelf een `LLMError` zonder `from`; daar is geen oorzaak om te controleren.
- **Wat staat er in het blok?** Alleen de aanroep die de fout moet geven. Het maken van de nep-client staat ervóór, de controles staan erna. Een fout uit een voorbereidende regel zou anders voor de verwachte fout kunnen doorgaan, en regels na de fout worden nooit uitgevoerd.

## 6. Waar het misgaat

| Symptoom | Oorzaak |
|---|---|
| `Failed: DID NOT RAISE ...` | er kwam geen fout. Bij een test die je eerst rood wilt zien is dat goed nieuws; anders slikt de code de fout in, of is de invoer niet fout genoeg |
| rood met een heel andere fout, bijv. `TypeError` | de code gaf een andere soort dan je verwachtte; `pytest.raises` laat die door |
| `Regex pattern did not match`, terwijl de teksten gelijk zijn | `( )`, `?` of `.` in `match`; neem een stuk zonder die tekens, of `re.escape` |
| groen, terwijl de code een heel andere fout gaf | te brede soort: `pytest.raises(Exception)` |
| een `assert` in het `with`-blok faalt nooit | na de fout stopt het blok; de regels erna draaien niet |
| `isinstance(None, ...)` in de melding | geen oorzaak: `from e` vergeten of `from None` gebruikt |

**Uitgewerkt voorbeeld: te breed.** In het voorbeeldbestand staat deze test, en hij is groen:

```python
def test_te_breed() -> None:
    with pytest.raises(Exception):
        lees(None)
```

Maar `lees(None)` geeft geen `MeetFout`. `float(None)` geeft een `TypeError`, en die vangt `lees()` niet op, want daar staat alleen `except ValueError`. Omdat `TypeError`, net als bijna elke fout, van `Exception` erft (deel C, de stamboom), vangt `pytest.raises(Exception)` hem toch op. Groen, om een reden die niets met de bedoeling te maken heeft. Met `MeetFout` in plaats van `Exception` (echt gedraaid):

```
>           return float(antwoord)
E           TypeError: float() argument must be a string or a real number, not 'NoneType'
...
FAILED notes/code/voorbeelden/test_fout_verwacht_voorbeeld.py::test_te_breed
```

Nu zie je wat er echt gebeurt. In ons project ligt dezelfde val klaar. Een van de bevindingen van 1 november: geeft Ollama een lijst terug in plaats van een dict, dan struikelt `chat()` op `data.get(...)`. Vandaag nagemeten met een nep-server die `[1, 2]` terugstuurt:

```
AttributeError: 'list' object has no attribute 'get'
```

Een test met `pytest.raises(Exception)` voor "vreemd antwoord" zou daar groen zijn, en de bevinding verstoppen. Met `pytest.raises(LLMError)` is hij rood, met precies deze `AttributeError` onderaan. Dat is het "eerst rood" waarmee we de reparatie in 2b beginnen.

**Ook groen om de verkeerde reden:** een controle ín het blok, na de regel die de fout geeft.

```python
def test_assert_na_de_fout() -> None:
    with pytest.raises(MeetFout):
        lees("OVLD")
        assert False, "deze regel wordt nooit bereikt"
```

`assert False` faalt altijd, en toch is de test groen. De fout van `lees()` verlaat het blok meteen (deel C: een `raise` verlaat het blok), dus de regel eronder draait nooit. Controles horen ná het blok, zoals in stap 3.

## 7. Zelf proberen

```bash
uv run pytest notes/code/voorbeelden/test_fout_verwacht_voorbeeld.py -v
```

Verwacht (echt gedraaid): 9 keer `PASSED`, van `test_met_try` tot en met `test_assert_na_de_fout`, en onderaan `9 passed`. De functies die met `controleer_` beginnen, staan er niet bij. Twee van de groene tests zijn groen om de verkeerde reden (sectie 6).

Bij stap 3 staat de proef met `-s`, en bij stap 4 het commando met `chat()` en een nep-server die het transport laat falen.

**Speelopdrachten** (optioneel):
1. Hernoem `controleer_geen_fout` naar `test_geen_fout` en draai opnieuw. Let op de regel die met `Failed:` begint.
2. Verander in `test_te_breed` het woord `Exception` in `MeetFout`. Let op welke fout er nu onderaan staat, en op welke regel.
3. Hernoem `controleer_melding_letterlijk` en draai. Lees de laatste regel van de melding, en maak de test op twee manieren groen.

## 8. Analogie

**Een verwachte fout is een overbereiktest.** Bij sommige keuringen zet je bewust een waarde boven het bereik op een instrument, en controleer je dat het display `OL` toont en geen getal. De test slaagt juist als de foutindicatie komt. Toont het display toch een getal, dan keur je af: dat is *DID NOT RAISE*.

De rest past er ook in:
- `match` is controleren **welke** indicatie er staat: `OL` is goed, `Err 21: reference unstable` is ook een foutmelding, maar niet die van deze test.
- `pytest.raises(Exception)` is elke foutmelding goedkeuren. Dan keur je een instrument met een kapotte referentie goed op een overbereiktest.
- `__cause__` is het logboek van het instrument: niet alleen *dat* het afschakelde, maar ook waardoor.

**Waar de vergelijking ophoudt:** een overbereiktest belast het instrument, en de reactie heeft een tijd en een niveau, met een tolerantie. `pytest.raises` kost niets en is binair: de fout kwam of hij kwam niet. En een instrument toont alleen de bovenste laag; een Python-fout met bewaarde oorzaak bevat de hele keten.

## 9. Samenvatting

**Kern:** een test voor een foutpad slaagt als de juiste fout komt, en faalt als er geen fout komt of een andere. `pytest.raises(Soort)` zet een vangnet om de aanroep; met `match` controleer je de melding, en met `as excinfo` bekijk je na het blok de fout zelf en zijn oorzaak. `match` is een zoekpatroon, dus `( )`, `?` en `.` doen daar iets anders dan je verwacht.

**Begrippen:**
- **Verwachte fout** (`pytest.raises`): een test die groen is als in het blok de genoemde soort fout komt (of een kind ervan), en rood bij geen fout (`DID NOT RAISE`) of een andere fout.
- **Zoekpatroon** (`match`, *regex*): pytest zoekt het patroon ergens in de melding. Een paar tekens hebben een eigen betekenis; `re.escape` maakt alles letterlijk.
- **De gevangen fout** (`excinfo`): na het blok zit de fout in `excinfo.value`; de oorzaak van `from e` staat in `excinfo.value.__cause__`.

**Knoppen:** de soort zo nauw als kan · een stuk van de melding of `re.escape` · de oorzaak controleren bij een vertaalde fout · alleen de aanroep in het blok · `-s` om `print` te zien.

**Foutmodi:** `DID NOT RAISE` (de fout bleef uit) · een andere soort dan verwacht · speciale tekens in `match` · te breed met `Exception` · een `assert` in het blok die nooit draait · een weggegooide oorzaak.

## 10. Wat we hiermee gaan bouwen

In bouwstap 2b krijgt elke schakel uit les 02e, stap 5 een eigen test in `tests/test_llm_client.py`, met hetzelfde patroon: een nep-server die het transport laat falen (schakel 1 en 2) of een slecht antwoord geeft (3 tot en met 5); daaromheen `pytest.raises(LLMError, match=...)` met een stuk dat de schakel noemt; en na het blok de oorzaak. Ik doe schakel 1 voor, en leg daarbij `with` uit; de andere vier kun je zelf schrijven. Daarna de reparaties, elk met een test die eerst rood is: een lijst-antwoord (nu een `AttributeError`, sectie 6), een `ReadError` die nu als kale httpx-fout naar boven komt (deel C, sectie 6), en de te ruime `except ValueError` (les 02f, sectie 6). De waarschuwing bij `done_reason=length` is geen fout maar een logregel. Die vraagt ander gereedschap en krijgt een eigen stap.
