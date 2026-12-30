# Les 02i — De gevangen fout en zijn oorzaak

**Kernregel: de melding zegt wat je code dácht dat er misging, de oorzaak wat er écht gebeurde; een test die een fout verwacht, is pas af als hij ook naar de oorzaak kijkt.**

## 1. Inleiding

In [les 02h](02h-testen-dat-er-een-fout-komt.md) leerde je vastleggen dát er een fout komt, en welke melding hij heeft. Nu kijken we ín die fout. Een melding kan namelijk kloppen terwijl er iets heel anders misging, en dat wil je in bouwstap 2b kunnen betrappen.

```
  02h  testen dát er een fout komt                                (gelezen)
  02i  de gevangen fout en zijn oorzaak                           ← deze les
        └──▶ bouwstap 2b: de vijf faalschakels, en de reparaties
```

Wat je al weet:
- `pytest.raises` en `match`, en dat controles ná het blok horen: les [02h](02h-testen-dat-er-een-fout-komt.md), stap 1 en 2 en sectie 6;
- de oorzaak bewaren, en een foutmelding met lagen lezen: les [02c](02c-wat-er-mis-kan-gaan.md), stap 4;
- `raise ... from e`, dat de oorspronkelijke fout als oorzaak aan de nieuwe hangt: rondleiding [deel C](code/rondleiding__llm_client-c.md), sectie 4;
- de `+ where`-regel die pytest bij een mislukte `assert` laat zien: les [02d](02d-tests-en-pytest.md), stap 2;
- dat de nep-server bij schakel 1 en 2 zelf een fout gooit: les [02e](02e-de-nep-server.md), stap 5, en les [02f](02f-httpx-van-dichtbij.md), stap 5.

**Na deze les kun je:**
- de gevangen fout bekijken: zijn soort, zijn melding en zijn oorzaak;
- in een test vastleggen dat de oorzaak bewaard is, en de `where`-regels lezen als die test rood wordt;
- met een nep-server het transport laten falen, en zien wat `chat()` daarvan maakt.

**Nieuwe begrippen (2):** de gevangen fout (`excinfo`) · de `where`-regels.

De voorbeelden staan in [`code/voorbeelden/test_oorzaak_voorbeeld.py`](code/voorbeelden/test_oorzaak_voorbeeld.py). Weer de multimeter, met `lees()` uit 02h en twee broertjes. `lees_zonder_oorzaak()` gooit de oorzaak weg met `from None` ([deel C](code/rondleiding__llm_client-c.md)). En `lees_te_breed()` heeft een `except` die alles vangt:

```python
def lees_te_breed(antwoord: str) -> float:
    """Zelfde als lees(), maar de except vangt álles en noemt het toch 'geen getal'."""
    try:
        return float(antwoord)
    except Exception as e:
        raise MeetFout(f"Geen getal: '{antwoord}'") from e
```

## 2. Het probleem

Je zag het al in [les 02f, sectie 6](02f-httpx-van-dichtbij.md#6-waar-het-misgaat): `chat()` meldde "geen geldige JSON", terwijl er gewoon een adres ontbrak. Een test met `match="geen geldige JSON"` was daar groen geweest. De melding klopte, de oorzaak niet.

In het klein gebeurt hetzelfde met `lees_te_breed()`:

```python
def test_alleen_de_melding() -> None:
    with pytest.raises(MeetFout, match="Geen getal"):
        lees_te_breed(None)
```

Groen (echt gedraaid). Juiste soort, juiste melding. Maar bij `lees_te_breed(None)` is er geen tekst die geen getal is: er is helemaal geen tekst. `float(None)` geeft een `TypeError`, omdat `None` de verkeerde soort invoer is. De te brede `except` plakt daar toch het etiket "Geen getal" op.

Met alleen `pytest.raises` en `match` zie je dat niet. Daarvoor moet je ín de gevangen fout kijken.

## 3. Het idee in het kort

Geef het vangnet een naam, met `as excinfo`. Na het blok zit de gevangen fout daarin, en kun je hem bekijken zoals elk ander object: zijn soort, zijn melding, en de oorzaak die `from e` eraan hing.

Die oorzaak controleer je met een gewone `assert`, ná het blok. Wordt die rood, dan laat pytest in `where`-regels zien waar elke waarde vandaan kwam. Zo vind je de schuldige zonder een `print` toe te voegen.

## 4. Hoe het werkt, stap voor stap

### Stap 1 — De gevangen fout bekijken: `excinfo`

Soms wil je meer weten dan "juiste soort, juiste tekst". Dan geef je het vangnet een naam, met `as excinfo`:

```python
def test_bekijk_de_fout() -> None:
    with pytest.raises(MeetFout) as excinfo:
        lees("OVLD")
    print()
    print("excinfo.type            :", excinfo.type)
    print("str(excinfo.value)      :", str(excinfo.value))
    print("excinfo.value.__cause__ :", repr(excinfo.value.__cause__))
```

`excinfo` staat voor *exception info*. Na het blok zit de gevangen fout daarin. Dat is het eerste nieuwe begrip, de **gevangen fout**.

pytest slikt `print` normaal in. Met `-s` laat hij het wel zien (echt gedraaid):

```bash
uv run pytest notes/code/voorbeelden/test_oorzaak_voorbeeld.py -k bekijk -s -q
```

```
excinfo.type            : <class 'test_oorzaak_voorbeeld.MeetFout'>
str(excinfo.value)      : Geen getal: 'OVLD' (bereik overschreden?)
excinfo.value.__cause__ : ValueError("could not convert string to float: 'OVLD'")
.
1 passed, 2 deselected in 0.01s
```

Wat je daar ziet:
- `excinfo.type` is de soort fout die gevangen werd;
- `excinfo.value` is de fout zelf, het object dat `raise` gooide; `str(...)` daarvan geeft de melding;
- `excinfo.value.__cause__` is de oorzaak die `from e` eraan hing ([deel C, sectie 4](code/rondleiding__llm_client-c.md#4-een-fout-vertalen-raise--from-e-nieuwe-constructie)), hier de originele `ValueError` van `float()`.

Die twee lage streepjes aan beide kanten betekenen: dit is een naam van Python zelf, net als `__name__` uit [deel A](code/rondleiding__llm_client-a.md).

### Stap 2 — De oorzaak vastleggen, en de `where`-regels lezen

Waarom die oorzaak? De melding vertelt wat je code dácht dat er misging. De oorzaak vertelt wat er écht gebeurde. Meestal is dat hetzelfde, maar niet altijd; dat zag je in sectie 2.

Zo leg je de oorzaak vast:

```python
def test_oorzaak_is_bewaard() -> None:
    with pytest.raises(MeetFout) as excinfo:
        lees("OVLD")
    assert isinstance(excinfo.value.__cause__, ValueError)
```

Let op: de `assert` staat ná het blok, niet erin. Daarbinnen zou hij nooit draaien ([les 02h, sectie 6](02h-testen-dat-er-een-fout-komt.md#6-waar-het-misgaat)).

Gooit de code de oorzaak weg, zoals `lees_zonder_oorzaak()` doet, dan wordt dezelfde test rood (echt gedraaid):

```
>       assert isinstance(excinfo.value.__cause__, ValueError)
E       assert False
E        +  where False = isinstance(None, ValueError)
E        +    where None = MeetFout("Geen getal: 'OVLD'").__cause__
E        +      where MeetFout("Geen getal: 'OVLD'") = <ExceptionInfo MeetFout("Geen getal: 'OVLD'") tblen=2>.value
```

Die `where`-regels zijn het tweede nieuwe begrip. Zo laat pytest zien waar een waarde vandaan kwam (*where* is Engels voor "waarbij"). pytest vervangt je regel code stukje voor stukje door de waarden die eruit kwamen. Elke stap dieper springt één plek verder in. Het plusje vooraan betekent alleen: hoort bij de regel erboven.

Lees het als een gesprek:
- `assert False`: de controle kreeg `False`;
- waar kwam die `False` vandaan? Van `isinstance(None, ValueError)`;
- en die `None`? Van `MeetFout(...).__cause__`;
- en die `MeetFout`? Van `excinfo.value`.

De schuldige is de waarde die je niet verwachtte: die `None`. `__cause__` is leeg, er hangt dus geen oorzaak aan. Dat is de foutmodus "oorzaak weggegooid" uit [les 02c](02c-wat-er-mis-kan-gaan.md), en nu betrapt door een test.

In [les 02d, stap 2](02d-tests-en-pytest.md#stap-2--assert-de-controle) zag je al zo'n regel, met één laagje. Hier zijn het er drie, en dan loont het om ze zo te lezen: van de uitkomst bovenaan terug naar het begin van de keten. Je hoeft geen `print` toe te voegen om te zien wat erin zat.

### Stap 3 — Terug naar `chat()`: de nep-server laat het transport falen

Hier komt niets nieuws bij, alleen een toepassing van wat je al hebt. [Les 02e](02e-de-nep-server.md) en [02f](02f-httpx-van-dichtbij.md) zeiden het allebei al in stap 5: voor schakel 1 en 2 geeft de nep-server geen antwoord, maar gooit hij zelf de fout die het echte transport zou gooien.

Dat is gewoon de `raise` uit [deel C](code/rondleiding__llm_client-c.md), in de functie die je aan `MockTransport` meegeeft. `MockTransport` geeft die fout door alsof het netwerk het liet afweten. Dat gebeurt op station ③, het transport ([les 02f, stap 1](02f-httpx-van-dichtbij.md#stap-1--de-kaart)).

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

Dezelfde twee lagen als in [les 02c, stap 4](02c-wat-er-mis-kan-gaan.md#stap-4--de-oorzaak-bewaren-en-een-foutmelding-van-onderen-lezen), maar nu zonder dat je een poort hoeft te zoeken waar niets luistert. In een test vang je de onderste laag met `pytest.raises(LLMError, ...)`, en de bovenste laag is dan `excinfo.value.__cause__`.

Zie je trouwens het adres in de melding? `localhost:11434`, terwijl onze nep-client `http://nep-ollama` heeft. `chat()` zet zijn eigen parameter `base_url` in de melding, en die houdt zijn standaardwaarde als je een eigen client meegeeft.

In een test maakt dat niets uit, want we zoeken op `"Geen verbinding"`. Maar als de meetlat in bouwstap 4 een client met een ander adres meegeeft, noemt de melding het verkeerde adres. Die nemen we mee in 2b.

> **Dit gat is dicht** sinds [bouwstap 2b, deel 5](code/bouwstap__2b-5-echte-client.md). De melding noemt nu het adres van de Client zelf, hier dus `http://nep-ollama`.

## 5. Knoppen en keuzes

**Controleer je de oorzaak?** Ja, als je code een fout vertaalt met `from e`, en dat doet `chat()` bij schakel 1 tot en met 4. Dan ligt vast dat de vertaling bij de goede schakel gebeurde. Bij schakel 5 gooit `chat()` zelf een `LLMError` zonder `from`, dus daar valt geen oorzaak te controleren.

**Hoe nauw kies je de soort van de oorzaak?** Net als bij `pytest.raises`: zo nauw als kan. Bij schakel 1 verwacht je een `httpx.ConnectError`. Bij schakel 4 een `json.JSONDecodeError`, en níet een `ValueError`, ook al is een `JSONDecodeError` een soort `ValueError` ([deel C, de stamboom](code/rondleiding__llm_client-c.md#de-ouder-bepaalt-wie-hem-opvangt)).

Dat verschil is gemeten. Achter dezelfde melding "geen geldige JSON" zit bij een kapotte body een `JSONDecodeError`, en bij de client zonder adres uit [les 02f](02f-httpx-van-dichtbij.md) een gewone `ValueError`. Met `isinstance(..., ValueError)` keurt de test ze allebei goed. Met `json.JSONDecodeError` alleen de echte JSON-fout.

**Waar staat de controle?** Ná het blok, altijd. In het blok draait hij nooit ([les 02h, sectie 6](02h-testen-dat-er-een-fout-komt.md#6-waar-het-misgaat)).

## 6. Waar het misgaat

| Symptoom | Oorzaak |
|---|---|
| `isinstance(None, ...)` in de `where`-regels | geen oorzaak: `from e` vergeten, of `from None` gebruikt |
| groen, maar de fout kwam ergens anders vandaan | alleen soort en melding gecontroleerd, niet de oorzaak |
| de controle op de oorzaak wordt nooit rood | hij staat ín het `with`-blok, na de regel die de fout gooit |
| groen, terwijl er een andere fout onder zat | te ruime soort in `isinstance`, zoals `ValueError` waar `json.JSONDecodeError` hoort |

**Uitgewerkt voorbeeld: de melding liegt.** Terug naar `lees_te_breed(None)` uit sectie 2, nu mét een blik op de oorzaak:

```python
def controleer_ook_de_oorzaak() -> None:
    with pytest.raises(MeetFout, match="Geen getal") as excinfo:
        lees_te_breed(None)
    assert isinstance(excinfo.value.__cause__, ValueError)
```

Hernoem hem naar `test_ook_de_oorzaak` en draai hem (echt gedraaid):

```
E       assert False
E        +  where False = isinstance(TypeError("float() argument must be a string or a real number, not 'NoneType'"), ValueError)
E        +    where TypeError("float() argument must be a string or a real number, not 'NoneType'") = MeetFout("Geen getal: 'None'").__cause__
E        +      where MeetFout("Geen getal: 'None'") = <ExceptionInfo MeetFout("Geen getal: 'None'") tblen=2>.value
```

Lees de `where`-regels weer van boven naar beneden. De controle kreeg `False`, omdat de oorzaak een `TypeError` is en geen `ValueError`. En die `TypeError` vertelt het echte verhaal: `float()` kreeg `NoneType`, geen tekst.

De melding zei "Geen getal", de oorzaak zegt "verkeerd soort invoer". Pas met de controle op de oorzaak wordt de test rood om de goede reden.

In `chat()` zit hetzelfde gat, alleen met `except ValueError` om het hele `try`-blok ([les 02f, sectie 6](02f-httpx-van-dichtbij.md#6-waar-het-misgaat)). In bouwstap 2b repareren we dat, en een controle op de oorzaak is dan het meetpunt dat laat zien of het gat dicht is.

## 7. Zelf proberen

```bash
uv run pytest notes/code/voorbeelden/test_oorzaak_voorbeeld.py -v
```

Je hoort 3 keer `PASSED` te zien: `test_alleen_de_melding`, `test_bekijk_de_fout` en `test_oorzaak_is_bewaard`, en onderaan `3 passed` (echt gedraaid). De eerste is groen om de verkeerde reden (sectie 2).

De proef met `-s` staat bij stap 1, en het commando met `chat()` en een falend transport bij stap 3.

**Speelopdrachten** (optioneel):
1. Hernoem `controleer_oorzaak_kwijt` naar `test_oorzaak_kwijt` en draai. Lees de `where`-regels van boven naar beneden.
2. Hernoem `controleer_ook_de_oorzaak` en draai. Let op welke soort fout er in de tweede regel staat.
3. Vervang in het commando van stap 3 `httpx.ConnectError` door `httpx.ReadTimeout`. Let op de onderste regel.

## 8. Analogie

De oorzaak is het foutlogboek van een instrument. Het display toont `OL`, en dat zegt dat het misging. Het logboek zegt waardoor: overbelasting op de ingang, of een referentie die wegliep. `__cause__` is dat logboek, en de `where`-regels zijn het teruglezen: regel voor regel van het display terug naar de ingang, met alle tussenpunten al gemeten.

Waar de vergelijking ophoudt: een instrument houdt zijn logboek zelf bij. In Python staat er alleen een oorzaak als jouw code hem erbij zet, met `from e`. En een instrument laat meestal alleen de bovenste laag zien, terwijl een Python-fout met bewaarde oorzaak de hele keten bij zich draagt.

## 9. Samenvatting

**Kern:** de melding zegt wat je code dácht, de oorzaak wat er écht gebeurde. Met `as excinfo` bewaar je de gevangen fout; na het blok staat de oorzaak van `from e` in `excinfo.value.__cause__`, en die controleer je met `isinstance`. Wordt dat rood, dan lees je de `where`-regels van boven naar beneden: van de uitkomst terug naar het begin van de keten.

**Begrippen:**
- **De gevangen fout** (`excinfo`): het vangnet met een naam. Na het blok staan erin: `excinfo.type`, `excinfo.value` en `excinfo.value.__cause__`.
- **De `where`-regels**: pytest zet elke tussenwaarde van een mislukte `assert` op een eigen regel, steeds één stap dieper ingesprongen (*where* = waarbij).

**Knoppen:** de oorzaak controleren bij een vertaalde fout (schakel 1 tot en met 4) · de soort zo nauw als kan (`json.JSONDecodeError`, niet `ValueError`) · de controle ná het blok · `-s` om `print` te zien.

**Foutmodi:** een weggegooide oorzaak (`isinstance(None, ...)`) · alleen de melding gecontroleerd · de controle in het blok · een te ruime soort in `isinstance`.

## 10. Wat we hiermee gaan bouwen

In bouwstap 2b krijgt elke schakel uit [les 02e, stap 5](02e-de-nep-server.md#stap-5--de-vijf-schakels-zijn-het-testplan) een eigen test in [`tests/test_llm_client.py`](../tests/test_llm_client.py). Ze volgen allemaal hetzelfde patroon:
- een nep-server die het transport laat falen (schakel 1 en 2) of een slecht antwoord geeft (3 tot en met 5);
- daaromheen `pytest.raises(LLMError, match=...)`, met een stukje dat de schakel noemt;
- na het blok een controle op de oorzaak.

Schakel 1 doe ik voor, en daarbij leg ik `with` uit; de andere vier kun je zelf schrijven.

Daarna komen de reparaties, elk met een test die eerst rood is:
- het lijst-antwoord, dat nu een `AttributeError` geeft ([les 02h, sectie 6](02h-testen-dat-er-een-fout-komt.md#6-waar-het-misgaat));
- de `ReadError`, die nu nog als kale httpx-fout naar boven komt ([deel C, sectie 6](code/rondleiding__llm_client-c.md#6-wat-chat-nog-níet-opvangt));
- de te ruime `except ValueError` ([les 02f, sectie 6](02f-httpx-van-dichtbij.md#6-waar-het-misgaat)).

> **Alle drie zijn dicht:** het lijst-antwoord sinds [bouwstap 2b, deel 3](code/bouwstap__2b-3-antwoord-keuren.md), de andere twee sinds [deel 4](code/bouwstap__2b-4-vangnet.md).

De waarschuwing bij `done_reason=length` is geen fout maar een logregel. Daar heb je ander gereedschap voor nodig, dus die krijgt een eigen stap.
