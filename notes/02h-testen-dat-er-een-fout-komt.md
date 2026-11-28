# Les 02h — Testen dát er een fout komt

**Kernregel: een test voor een foutpad slaagt als de juiste fout komt, en faalt als er geen fout komt of een andere.**

## 1. Inleiding

Tot nu toe was een test geslaagd als er niets misging. In bouwstap 2b draaien we dat om: daar is een fout juist het goede antwoord. Geen verbinding met Ollama? Dan hoort `chat()` een `LLMError` te geven, en een test moet dat kunnen vastleggen.

```
  02c  wat er mis kan gaan (vijf schakels)
  02d  een test: assert, pytest, eerst rood dan groen
  02e  de nep-server: stub en spion
  02f  httpx van dichtbij: waar de nep-server inhaakt
        └──▶ bouwstap 2a: het goede antwoord, en je eigen spion   (af)
  02h  testen dát er een fout komt                                ← deze les
        └──▶ bouwstap 2b: de vijf faalschakels, en de reparaties
```

Je hebt al bijna alles wat je nodig hebt:
- hoe een test werkt, en dat een test die nooit rood kan worden niets bewijst: les [02d](02d-tests-en-pytest.md), stap 6;
- het testplan, met per schakel een eigen nep-antwoord; bij schakel 1 en 2 gooit de nep-server zelf een fout: les [02e](02e-de-nep-server.md), stap 5;
- `try / except`, en dat een fout naar boven gaat: rondleiding [deel B](code/llm_client-b.md);
- `raise`, een eigen fouttype en `from e`: rondleiding [deel C](code/llm_client-c.md).

Wat nog ontbreekt, is een manier om tegen pytest te zeggen: hier verwacht ik een fout.

**Na deze les kun je:**
- een test schrijven die slaagt als er een bepaalde fout komt, en zeggen wanneer hij rood wordt;
- controleren welke melding de fout heeft, zonder in de val van de speciale tekens te lopen;
- de gevangen fout bekijken en controleren dat de oorzaak bewaard is;
- twee manieren herkennen waarop zo'n test groen is om de verkeerde reden.

**Nieuwe begrippen (3):** een verwachte fout (`pytest.raises`) · de melding als zoekpatroon (`match`) · de gevangen fout en zijn oorzaak (`excinfo`).

Er zit ook een nieuw stukje Python in, `with`. Dat bewaar ik voor de bouwuitleg van 2b; hier lees je het gewoon als vaste zinsbouw (stap 1).

Alle voorbeelden staan in [`code/voorbeelden/test_fout_verwacht_voorbeeld.py`](code/voorbeelden/test_fout_verwacht_voorbeeld.py). Het is de multimeter uit deel C weer: `lees("OVLD")` moet een `MeetFout` geven, want "OVLD" is geen getal.

```python
def lees(antwoord: str) -> float:
    """Zet het antwoord van een multimeter om naar een getal in volt."""
    try:
        return float(antwoord)
    except ValueError as e:
        raise MeetFout(f"Geen getal: '{antwoord}' (bereik overschreden?)") from e
```

## 2. Het probleem

Stel, je wilt vastleggen dat `lees("OVLD")` een `MeetFout` geeft. Met wat je nu kent, kom je op twee ideeën. Ze werken allebei niet.

Het eerste: gewoon aanroepen en kijken wat eruit komt.

```python
def controleer_naief() -> None:
    waarde = lees("OVLD")
    assert waarde is None
```

Hernoem hem naar `test_naief`, draai hem, en dit krijg je (echt gedraaid, ingekort):

```
>           raise MeetFout(f"Geen getal: '{antwoord}' (bereik overschreden?)") from e
E           test_fout_verwacht_voorbeeld.MeetFout: Geen getal: 'OVLD' (bereik overschreden?)
...
FAILED notes/code/voorbeelden/test_fout_verwacht_voorbeeld.py::test_naief - t...
1 failed in 0.03s
```

Rood. Terwijl `lees()` precies doet wat hij moet doen. De test komt niet eens bij de `assert`: de fout gaat naar boven (deel B), de test stopt, en pytest schrijft een `F` op (les 02d, stap 5).

Tweede idee: dan vang ik de fout zelf op.

```python
def test_met_try() -> None:
    try:
        lees("OVLD")
    except MeetFout:
        pass
```

Groen. Dat ziet er beter uit. Maar probeer hetzelfde eens met een gewone meetwaarde, eentje die géén fout geeft:

```python
def test_met_try_zonder_fout() -> None:
    try:
        lees("+1.00003E+01")
    except MeetFout:
        pass
```

Ook groen. En daar zit het probleem: deze test controleert helemaal niets. Komt er een fout, dan vang je hem. Komt er geen, dan gebeurt er ook niets. Als iemand `lees()` morgen "repareert" door bij een fout gewoon `0.0` terug te geven, blijft deze test vrolijk groen. Dat is precies de test uit les 02d die nooit rood kan worden.

Wat je wilt, is het omgekeerde: groen als de fout komt, rood als hij uitblijft.

## 3. Het idee in het kort

pytest heeft daar een kant-en-klaar stuk gereedschap voor: `pytest.raises`. Je zet het om de regel die de fout moet geven, en zegt erbij welke soort je verwacht. Komt die fout, dan vangt pytest hem op en is de test groen. Komt er geen fout, of een andere, dan is hij rood. En achteraf kun je de gevangen fout nog bekijken: wat staat er in de melding (welke schakel was het?), en wat was de oorzaak (is hij goed vertaald?).

## 4. Hoe het werkt, stap voor stap

### Stap 1 — Een verwachte fout: `pytest.raises`

```python
def test_ovld_geeft_meetfout() -> None:
    with pytest.raises(MeetFout):
        lees("OVLD")
```

Lees het zo: *"in het blok hieronder moet een `MeetFout` vallen."* De regel met `with` zet een vangnet klaar, het ingesprongen stuk eronder is waar de fout moet vallen, en na dat blok kijkt pytest of er iets in het net ligt. Hoe `with` precies werkt, komt in de bouwuitleg.

Dat is het eerste nieuwe begrip, de **verwachte fout**. Er kunnen drie dingen gebeuren:

| Wat er in het blok gebeurt | Uitslag |
|---|---|
| de verwachte soort fout | groen: de fout is opgevangen, de test gaat door na het blok |
| geen fout | rood: `Failed: DID NOT RAISE MeetFout` |
| een andere soort fout | rood: die fout gaat gewoon naar boven |

De tweede rij ziet er zo uit, met een gewone meetwaarde in het blok (echt gedraaid):

```
    def test_geen_fout() -> None:
        """Rood: er komt geen fout, want dit is een gewoon getal."""
>       with pytest.raises(MeetFout):
             ^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE MeetFout
```

*DID NOT RAISE*: de fout bleef uit. Dat is precies de rode test die het tweede idee uit sectie 2 nooit kon geven.

En de derde rij? Zet `pytest.raises(ZeroDivisionError)` om `lees("OVLD")` heen, en onderaan de melding staat gewoon de `MeetFout`, net als bij het eerste idee. `pytest.raises` vangt alleen de soort die je noemt, net als `except` (deel B).

De regel uit deel C geldt ook: noem je een ouder, dan vang je de kinderen mee. Hangen we ooit een `LLMTimeoutError` onder `LLMError`, dan vangt `pytest.raises(LLMError)` die gewoon.

Eigenlijk is `pytest.raises` dus een `except` met één controle extra: als er níets te vangen viel, is dát de fout.

### Stap 2 — Welke melding: `match`

Nu wordt het interessant voor ons project. Alle vijf schakels geven dezelfde soort fout, `LLMError`; dat was een bewuste keuze in les [02c](02c-wat-er-mis-kan-gaan.md), stap 3. Maar het betekent ook dat `pytest.raises(LLMError)` bij elke schakel groen is. Je test voor schakel 1 merkt niets als `chat()` per ongeluk de timeout-melding geeft. Wat de schakels uit elkaar houdt, is de **melding**.

Daarvoor heeft `pytest.raises` een tweede argument, `match`:

```python
def test_melding_met_stukje() -> None:
    with pytest.raises(MeetFout, match="Geen getal"):
        lees("OVLD")
```

pytest zoekt dan `"Geen getal"` ergens in de melding. Een stukje is genoeg, de hele zin hoeft niet.

En nu de val. Je denkt misschien: voor de zekerheid zet ik de hele melding erin.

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

Rood. Leg de twee regels naast elkaar en je ziet geen verschil, want er ís geen verschil. Het zit 'm in dat ene woord bovenaan: *regex*.

pytest leest wat je bij `match` invult niet als gewone tekst, maar als een **zoekpatroon**, het tweede nieuwe begrip. Zo'n patroon (vakterm: *regular expression*, kort *regex*) is een mini-taal waarin een paar tekens stiekem iets anders betekenen. Haakjes bijvoorbeeld. Die zoekt hij niet, die gebruikt hij om te groeperen. En onze meldingen staan vol haakjes. Vandaar.

Drie van die tekens kom je in onze meldingen tegen:

| Teken | Betekenis in een zoekpatroon | Waar het in onze meldingen staat |
|---|---|---|
| `( )` | groepeert; de haakjes zelf worden niet gezocht | `(koude start? model te groot?)` |
| `?` | het teken ervoor mag ontbreken | `draait de server?` |
| `.` | elk willekeurig teken | `Timeout na 120.0 s`, `message.content` |

Het patroon van hierboven zoekt dus naar `... 'OVLD' bereik overschreden` (met of zonder die laatste `n`), zonder haakjes eromheen. De echte melding heeft wel haakjes. Geen match.

De punt is op een andere manier verraderlijk. Die past op elk teken, dus ook op een echte punt. `match="120.0"` is groen, maar was ook groen geweest bij `120x0`. Kapot gaat er niets van; het patroon is alleen ruimer dan je denkt.

Je hebt twee nette uitwegen.

De eerste, en meestal de beste: neem een stukje zonder speciale tekens, zoals `match="Geen getal"`. Dat is genoeg om de schakel vast te leggen, en als je later de rest van de melding herschrijft, breekt je test niet.

De tweede, als je echt de hele melding wilt vastleggen: `re.escape(melding)`. `re` is de module van Python voor zoekpatronen (`import re`), en `escape` zet een `\` voor elk speciaal teken, zodat het weer een gewoon teken wordt. Echt gedraaid:

```
Geen\ getal:\ 'OVLD'\ \(bereik\ overschreden\?\)
```

Zie je de `\` voor de haakjes en het vraagteken? Meer regex heb je voor onze tests niet nodig.

### Stap 3 — De gevangen fout zelf: `excinfo`

Soms wil je meer weten dan "juiste soort, juiste tekst". Dan geef je het vangnet een naam:

```python
def test_bekijk_de_fout() -> None:
    with pytest.raises(MeetFout) as excinfo:
        lees("OVLD")
    print()
    print("excinfo.type            :", excinfo.type)
    print("str(excinfo.value)      :", str(excinfo.value))
    print("excinfo.value.__cause__ :", repr(excinfo.value.__cause__))
```

Met `as excinfo` (*exception info*) krijgt het vangnet een naam, en na het blok zit de gevangen fout daarin. Dat is het derde nieuwe begrip. pytest slikt `print` normaal in; met `-s` laat hij het wel zien (echt gedraaid):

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

Wat je daar ziet:
- `excinfo.type` is de soort fout die gevangen werd;
- `excinfo.value` is de fout zelf, het object dat `raise` gooide; `str(...)` daarvan geeft de melding;
- `excinfo.value.__cause__` is de oorzaak die `from e` eraan hing (deel C, sectie 4), hier de originele `ValueError` van `float()`.

Die twee lage streepjes aan beide kanten betekenen: dit is een naam van Python zelf, net als `__name__` uit [deel A](code/llm_client-a.md).

Waarom zou je die oorzaak willen controleren? De melding vertelt wat `chat()` dácht dat er misging. De oorzaak vertelt wat er écht gebeurde. Meestal is dat hetzelfde, maar niet altijd.

In les [02f](02f-httpx-van-dichtbij.md), sectie 6 zag je een geval waar ze uit elkaar liepen: de melding zei "geen geldige JSON", terwijl er gewoon een adres ontbrak. Een test die alleen naar de melding kijkt, was daar vrolijk groen geweest.

Zo leg je de oorzaak vast:

```python
def test_oorzaak_is_bewaard() -> None:
    with pytest.raises(MeetFout) as excinfo:
        lees("OVLD")
    assert isinstance(excinfo.value.__cause__, ValueError)
```

Let op: de `assert` staat ná het blok, niet erin. Waarom dat uitmaakt, zie je in sectie 6. In het voorbeeldbestand staat ook een `lees_zonder_oorzaak()`, die de oorzaak weggooit met `from None` (deel C). Dezelfde test daarop (echt gedraaid):

```
>       assert isinstance(excinfo.value.__cause__, ValueError)
E       assert False
E        +  where False = isinstance(None, ValueError)
E        +    where None = MeetFout("Geen getal: 'OVLD'").__cause__
```

Lees de `where`-regels van boven naar beneden, zoals in les 02d, stap 2: `__cause__` is `None`, er hangt dus geen oorzaak aan. Dat is de foutmodus "oorzaak weggegooid" uit les 02c, en nu betrapt door een test.

### Stap 4 — Terug naar `chat()`: de nep-server laat het transport falen

Hier komt niets nieuws bij, alleen een toepassing van wat je al hebt. Les 02e en 02f zeiden het allebei al in stap 5: voor schakel 1 en 2 geeft de nep-server geen antwoord, maar gooit hij zelf de fout die het echte transport zou gooien.

Dat is gewoon de `raise` uit deel C, in de functie die je aan `MockTransport` meegeeft. `MockTransport` geeft die fout door alsof het netwerk het liet afweten, op station ③.

Probeer maar (Ollama hoeft niet te draaien):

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

Echt gedraaid, met de regels met `File` en code weggelaten:

```
Traceback (most recent call last):
httpx.ConnectError: [Errno 111] Connection refused

The above exception was the direct cause of the following exception:

Traceback (most recent call last):
src.llm_client.LLMError: Geen verbinding met Ollama op http://localhost:11434; draait de server?
```

Dezelfde twee lagen als in les 02c, stap 4, maar nu zonder dat je een poort hoeft te zoeken waar niets luistert. In een test vang je de onderste laag met `pytest.raises(LLMError, ...)`, en de bovenste laag is dan `excinfo.value.__cause__`.

Zie je trouwens het adres in de melding? `localhost:11434`, terwijl onze nep-client `http://nep-ollama` heeft. `chat()` zet zijn eigen parameter `base_url` in de melding, en die houdt zijn standaardwaarde als je een eigen client meegeeft.

In een test maakt dat niets uit, want we zoeken op `"Geen verbinding"`. Maar als de meetlat in bouwstap 4 een client met een ander adres meegeeft, noemt de melding het verkeerde adres. Die nemen we mee in 2b.

## 5. Knoppen en keuzes

**Welke soort verwacht je?** Zo nauw als kan. Bij ons is dat `LLMError`, nooit `Exception`; in sectie 6 zie je waarom.

**Hoeveel van de melding leg je vast?** Een stukje dat de schakel noemt, zonder `( )` of `?`: `"Geen verbinding"`, `"Timeout na"`, `"HTTP 404"`, `"geen geldige JSON"`. Dan ligt de schakel vast en is de rest van de tekst vrij. Doet de exacte tekst er wél toe, gebruik dan `re.escape`.

**Controleer je de oorzaak?** Ja, als je code een fout vertaalt met `from e`, en dat doet `chat()` bij schakel 1 tot en met 4. Dan ligt vast dat de vertaling bij de goede schakel gebeurde. Bij schakel 5 gooit `chat()` zelf een `LLMError` zonder `from`, dus daar valt geen oorzaak te controleren.

**Wat zet je in het blok?** Alleen de aanroep die de fout moet geven. Het maken van de nep-client komt ervóór, de controles komen erna. Anders kan een fout uit een voorbereidende regel voor de verwachte fout doorgaan, en regels ná de fout draaien sowieso nooit.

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

Klinkt goed, maar `lees(None)` geeft helemaal geen `MeetFout`. `float(None)` geeft een `TypeError`, en die vangt `lees()` niet op, want daar staat alleen `except ValueError`. Omdat `TypeError`, net als bijna elke fout, van `Exception` afstamt (deel C, de stamboom), vangt `pytest.raises(Exception)` hem toch.

Groen dus, om een reden die niets met de bedoeling te maken heeft. Zet er `MeetFout` neer in plaats van `Exception`, en je ziet wat er echt aan de hand is (echt gedraaid):

```
>           return float(antwoord)
E           TypeError: float() argument must be a string or a real number, not 'NoneType'
...
FAILED notes/code/voorbeelden/test_fout_verwacht_voorbeeld.py::test_te_breed
```

In ons project ligt precies dezelfde val klaar. Een van de bevindingen van 1 november: als Ollama een lijst terugstuurt in plaats van een dict, struikelt `chat()` over `data.get(...)`. Vandaag nagemeten met een nep-server die `[1, 2]` terugstuurt:

```
AttributeError: 'list' object has no attribute 'get'
```

Met `pytest.raises(Exception)` voor "vreemd antwoord" was die test groen geweest, en had hij de bevinding netjes verstopt. Met `pytest.raises(LLMError)` is hij rood, met precies deze `AttributeError` onderaan. En dat is het "eerst rood" waarmee we de reparatie in 2b beginnen.

Nog een manier om groen te zijn om de verkeerde reden: een controle ín het blok, na de regel die de fout geeft.

```python
def test_assert_na_de_fout() -> None:
    with pytest.raises(MeetFout):
        lees("OVLD")
        assert False, "deze regel wordt nooit bereikt"
```

`assert False` faalt altijd, en toch is de test groen. De fout van `lees()` springt meteen het blok uit (deel C: een `raise` verlaat het blok), dus de regel eronder komt nooit aan de beurt. Controles horen ná het blok, zoals in stap 3.

## 7. Zelf proberen

```bash
uv run pytest notes/code/voorbeelden/test_fout_verwacht_voorbeeld.py -v
```

Je hoort 9 keer `PASSED` te zien, van `test_met_try` tot en met `test_assert_na_de_fout`, en onderaan `9 passed` (echt gedraaid). De functies die met `controleer_` beginnen, staan er niet tussen. En onthoud: twee van die groene tests zijn groen om de verkeerde reden (sectie 6).

De proef met `-s` staat bij stap 3, en het commando met `chat()` en een falend transport bij stap 4.

**Speelopdrachten** (optioneel):
1. Hernoem `controleer_geen_fout` naar `test_geen_fout` en draai opnieuw. Let op de regel die met `Failed:` begint.
2. Verander in `test_te_breed` het woord `Exception` in `MeetFout`. Let op welke fout er nu onderaan staat, en op welke regel.
3. Hernoem `controleer_melding_letterlijk` en draai. Lees de laatste regel van de melding, en maak de test op twee manieren groen.

## 8. Analogie

Een verwachte fout is eigenlijk een overbereiktest. Bij sommige keuringen zet je bewust een waarde boven het bereik op een instrument en kijk je of het display `OL` toont, en geen getal. De test slaagt juist áls de foutindicatie komt. Staat er toch een getal, dan keur je af. Dat is *DID NOT RAISE*.

De rest past er ook in. `match` is kijken wélke indicatie er staat: `OL` is goed, `Err 21: reference unstable` is ook een foutmelding, maar niet die van deze test. `pytest.raises(Exception)` is elke foutmelding goedkeuren, en dan keur je een instrument met een kapotte referentie goed op een overbereiktest. En `__cause__` is het logboek: niet alleen dát het afschakelde, maar ook waardoor.

Waar de vergelijking ophoudt: een overbereiktest belast het instrument, en de reactie heeft een tijd en een niveau, met een tolerantie. `pytest.raises` kost niets en kent maar twee uitkomsten: de fout kwam, of hij kwam niet. En een instrument laat alleen de bovenste laag zien, terwijl een Python-fout met bewaarde oorzaak de hele keten bij zich draagt.

## 9. Samenvatting

**Kern:** een test voor een foutpad slaagt als de juiste fout komt, en faalt als er geen fout komt of een andere. `pytest.raises(Soort)` zet een vangnet om de aanroep; met `match` controleer je de melding, en met `as excinfo` bekijk je na het blok de fout zelf en zijn oorzaak. `match` is een zoekpatroon, dus `( )`, `?` en `.` doen daar iets anders dan je verwacht.

**Begrippen:**
- **Verwachte fout** (`pytest.raises`): een test die groen is als in het blok de genoemde soort fout komt (of een kind ervan), en rood bij geen fout (`DID NOT RAISE`) of een andere fout.
- **Zoekpatroon** (`match`, *regex*): pytest zoekt het patroon ergens in de melding. Een paar tekens hebben een eigen betekenis; `re.escape` maakt alles letterlijk.
- **De gevangen fout** (`excinfo`): na het blok zit de fout in `excinfo.value`; de oorzaak van `from e` staat in `excinfo.value.__cause__`.

**Knoppen:** de soort zo nauw als kan · een stuk van de melding of `re.escape` · de oorzaak controleren bij een vertaalde fout · alleen de aanroep in het blok · `-s` om `print` te zien.

**Foutmodi:** `DID NOT RAISE` (de fout bleef uit) · een andere soort dan verwacht · speciale tekens in `match` · te breed met `Exception` · een `assert` in het blok die nooit draait · een weggegooide oorzaak.

## 10. Wat we hiermee gaan bouwen

In bouwstap 2b krijgt elke schakel uit les 02e, stap 5 een eigen test in `tests/test_llm_client.py`, en ze volgen allemaal hetzelfde patroon. Een nep-server die het transport laat falen (schakel 1 en 2) of een slecht antwoord geeft (3 tot en met 5). Daaromheen `pytest.raises(LLMError, match=...)` met een stukje dat de schakel noemt. En na het blok de oorzaak.

Schakel 1 doe ik voor, en daarbij leg ik `with` uit; de andere vier kun je zelf schrijven.

Daarna komen de reparaties, elk met een test die eerst rood is: het lijst-antwoord (nu een `AttributeError`, zie sectie 6), de `ReadError` die nu nog als kale httpx-fout naar boven komt (deel C, sectie 6), en de te ruime `except ValueError` (les 02f, sectie 6).

De waarschuwing bij `done_reason=length` is geen fout maar een logregel. Daar heb je ander gereedschap voor nodig, dus die krijgt een eigen stap.
