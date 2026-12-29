# Les 02h — Testen dát er een fout komt

**Kernregel: een test die een fout verwacht, is groen als de soort fout komt die je noemt, en rood als er geen fout komt of een fout van een andere soort.**

## 1. Inleiding

Tot nu toe was een test groen als er niets misging. In bouwstap 2b draaien we dat om: daar is een fout juist het goede antwoord. Geen verbinding met Ollama? Dan hoort `chat()` een `LLMError` te geven, en een test moet dat kunnen vastleggen.

```
  02c  wat er mis kan gaan (vijf schakels)
  02d  een test: assert, pytest, eerst rood dan groen
  02e  de nep-server: stub en spion
  02f  httpx van dichtbij: waar de nep-server inhaakt
        └──▶ bouwstap 2a: het goede antwoord, en je eigen spion   (af)
  02h  testen dát er een fout komt                                ← deze les
  02i  de gevangen fout en zijn oorzaak
        └──▶ bouwstap 2b: de vijf faalschakels, en de reparaties
```

Je hebt al bijna alles wat je nodig hebt:
- hoe een test werkt, en dat een test die nooit rood kan worden niets bewijst: les [02d](02d-tests-en-pytest.md), stap 6;
- het testplan, met per schakel een eigen nep-antwoord; bij schakel 1 en 2 gooit de nep-server zelf een fout: les [02e](02e-de-nep-server.md), stap 5;
- `try / except`, en dat een fout naar boven gaat: rondleiding [deel B](code/rondleiding__llm_client-b.md);
- `raise`, een eigen fouttype en `from e`: rondleiding [deel C](code/rondleiding__llm_client-c.md).

Wat nog ontbreekt, is een manier om tegen pytest te zeggen: hier verwacht ik een fout.

**Na deze les kun je:**
- een test schrijven die slaagt als er een bepaalde fout komt, en zeggen wanneer hij rood wordt;
- controleren welke melding de fout heeft, zonder in de val van de speciale tekens te lopen;
- twee manieren herkennen waarop zo'n test groen is om de verkeerde reden.

**Nieuwe begrippen (2):** een verwachte fout (`pytest.raises`) · de melding als zoekpatroon (`match`).

In het vervolg, les [02i](02i-de-gevangen-fout-en-zijn-oorzaak.md), kijk je ín de gevangen fout: wat zit erin, en waar kwam hij vandaan?

Er zit ook een nieuw stukje Python in: `with`. Hoe dat precies werkt, komt in de [bouwuitleg van 2b, deel 1](code/bouwstap__2b-1-geen-verbinding.md#4-wat-with-doet-nieuwe-constructie), en uitgebreider in het zijpad [`with` van binnen](code/zijpad__with-van-binnen.md). Hier lees je het gewoon als vaste zinsbouw (stap 1).

Alle voorbeelden staan in [`code/voorbeelden/test_fout_verwacht_voorbeeld.py`](code/voorbeelden/test_fout_verwacht_voorbeeld.py). Het is weer de multimeter uit [deel C](code/rondleiding__llm_client-c.md): `lees("OVLD")` moet een `MeetFout` geven, want "OVLD" is geen getal.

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

Rood. Terwijl `lees()` precies doet wat hij moet doen. De test komt niet eens bij de `assert`. De fout gaat naar boven ([deel B](code/rondleiding__llm_client-b.md)), de test stopt, en pytest schrijft een `F` op ([les 02d, stap 5](02d-tests-en-pytest.md#stap-5--de-uitslag-lezen-punt-f-en-e)).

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

Ook groen. En daar zit het probleem: deze test controleert helemaal niets. Komt er een fout, dan vang je hem. Komt er geen, dan gebeurt er ook niets.

Als iemand `lees()` morgen "repareert" door bij een fout gewoon `0.0` terug te geven, blijft deze test vrolijk groen. Dat is precies de test uit [les 02d](02d-tests-en-pytest.md) die nooit rood kan worden.

Wat je wilt, is het omgekeerde: groen als de fout komt, rood als hij uitblijft.

## 3. Het idee in het kort

pytest heeft daar een kant-en-klaar stuk gereedschap voor: `pytest.raises`. Je zet het om de regel die de fout moet geven, en zegt erbij welke soort je verwacht. Komt die fout, dan vangt pytest hem op en is de test groen. Komt er geen fout, of een fout van een andere soort, dan is hij rood.

Met een tweede argument controleer je ook de melding van de fout. En juist die melding houdt onze vijf schakels uit elkaar.

## 4. Hoe het werkt, stap voor stap

### Stap 1 — Een verwachte fout: `pytest.raises`

```python
def test_ovld_geeft_meetfout() -> None:
    with pytest.raises(MeetFout):
        lees("OVLD")
```

Lees het zo: *"in het blok hieronder moet een `MeetFout` vallen."* De regel met `with` hangt een vangnet op. Het ingesprongen stuk eronder is de plek waar de fout moet vallen. Na dat blok kijkt pytest of er iets in het net ligt. Hoe `with` precies werkt, komt in de bouwuitleg.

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

En de derde rij, een andere soort fout. "Andere" gaat hier over de soort: de naam tussen de haakjes. Wat er in de melding staat, komt pas in stap 2.

`pytest.raises` vangt alleen de soort die je noemt, net als `except` (rondleiding [deel B, sectie 2](code/rondleiding__llm_client-b.md#2-een-fout-opvangen-try--except--finally-nieuwe-constructie)). Elke andere soort valt door het net heen en gaat gewoon naar boven, alsof er geen net hing. De test stopt en wordt rood, net als bij het eerste idee uit sectie 2.

Wanneer gebeurt dat? Als je code iets anders doet dan je dacht. Stel, je gaat ervan uit dat `lees()` van elk onzin-antwoord een `MeetFout` maakt, dus ook van `None`:

```python
def controleer_andere_fout() -> None:
    with pytest.raises(MeetFout):
        lees(None)
```

Hernoem hem naar `test_andere_fout` en draai hem. Dit krijg je (echt gedraaid, ingekort):

```
    def test_andere_fout() -> None:
        """Rood: er komt wel een fout, maar een andere soort (TypeError, geen MeetFout)."""
        with pytest.raises(MeetFout):
>           lees(None)
...
>           return float(antwoord)
                   ^^^^^^^^^^^^^^^
E           TypeError: float() argument must be a string or a real number, not 'NoneType'
...
FAILED notes/code/voorbeelden/test_fout_verwacht_voorbeeld.py::test_andere_fout
```

Rood, en terecht. `float(None)` geeft geen `ValueError` maar een `TypeError`, en `lees()` vangt alleen `ValueError`. Die `TypeError` komt dus ongemoeid uit `lees()`. Het net van `pytest.raises(MeetFout)` laat hem door, en de test valt om.

Je test heeft een gat in `lees()` gevonden: niet elk onzin-antwoord wordt een `MeetFout`.

Let op wat er níet staat: nergens "MeetFout verwacht". pytest vergelijkt hier niets; hij laat de andere fout gewoon door. Dat het de verkeerde soort is, zie je zelf aan de onderste `E`-regel: daar staat `TypeError`, en jij vroeg om `MeetFout`. Bij de tweede rij zei pytest het nog zelf (`DID NOT RAISE`). Hier moet jij het zien.

De regel uit [deel C, de stamboom](code/rondleiding__llm_client-c.md#de-ouder-bepaalt-wie-hem-opvangt) geldt ook: noem je een ouder, dan vang je de kinderen mee. Hangen we ooit een `LLMTimeoutError` onder `LLMError`, dan vangt `pytest.raises(LLMError)` die gewoon.

Eigenlijk is `pytest.raises` dus een `except` met één controle extra: als er níets te vangen viel, is dát de fout.

### Stap 2 — Welke melding: `match`

Nu wordt het interessant voor ons project. Alle vijf schakels geven dezelfde soort fout, `LLMError`. Dat was een bewuste keuze in les [02c](02c-wat-er-mis-kan-gaan.md), stap 3.

Maar daardoor is `pytest.raises(LLMError)` bij elke schakel groen. Je test voor schakel 1 merkt niets als `chat()` per ongeluk de timeout-melding geeft. Wat de schakels uit elkaar houdt, is de **melding**.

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

Voor pytest staat er dus: zoek `Geen getal: 'OVLD' bereik overschreden`, en de `n` aan het eind mag ook ontbreken. Haakjes zoekt hij niet. De echte melding heeft ze wel. Geen match.

De punt is op een andere manier verraderlijk. Die past op elk teken, dus ook op een echte punt. `match="120.0"` is groen, maar was ook groen geweest bij `120x0`. Kapot gaat er niets van; het patroon is alleen ruimer dan je denkt.

Je hebt twee nette uitwegen.

De eerste, en meestal de beste: neem een stukje zonder speciale tekens, zoals `match="Geen getal"`. Dat is genoeg om de schakel vast te leggen, en als je later de rest van de melding herschrijft, breekt je test niet.

De tweede, als je echt de hele melding wilt vastleggen: `re.escape(melding)`. `re` is de module van Python voor zoekpatronen (`import re`). `escape` zet een `\` voor elk speciaal teken, zodat het weer een gewoon teken wordt. Echt gedraaid:

```
Geen\ getal:\ 'OVLD'\ \(bereik\ overschreden\?\)
```

Zie je de `\` voor de haakjes en het vraagteken? Voor de spaties zet hij er ook een; dat kan geen kwaad. Meer regex heb je voor onze tests niet nodig.

## 5. Knoppen en keuzes

**Welke soort verwacht je?** Zo nauw als kan. Bij ons is dat `LLMError`, nooit `Exception`; in sectie 6 zie je waarom.

**Hoeveel van de melding leg je vast?** Een stukje dat de schakel noemt, zonder `( )` of `?`: `"Geen verbinding"`, `"Timeout na"`, `"HTTP 404"`, `"geen geldige JSON"`. Dan ligt de schakel vast en is de rest van de tekst vrij. Doet de exacte tekst er wél toe, gebruik dan `re.escape`.

**Wat zet je in het blok?** Alleen de aanroep die de fout moet geven. De voorbereiding, zoals straks het maken van een nep-client, komt ervóór. De controles komen erna. Twee redenen: anders kan een fout in de voorbereiding worden aangezien voor de verwachte fout, en regels ná de fout draaien sowieso nooit.

## 6. Waar het misgaat

| Symptoom | Oorzaak |
|---|---|
| `Failed: DID NOT RAISE ...` | er kwam geen fout. Bij een test die je eerst rood wilt zien is dat goed nieuws; anders slikt de code de fout in, of is de invoer niet fout genoeg |
| rood met een heel andere fout, bijv. `TypeError` | de code gaf een andere soort dan je verwachtte; `pytest.raises` laat die door |
| `Regex pattern did not match`, terwijl de teksten gelijk zijn | `( )`, `?` of `.` in `match`; neem een stuk zonder die tekens, of `re.escape` |
| groen, terwijl de code een heel andere fout gaf | te brede soort: `pytest.raises(Exception)` |
| een `assert` in het `with`-blok faalt nooit | na de fout stopt het blok; de regels erna draaien niet |

**Uitgewerkt voorbeeld: te breed.** In het voorbeeldbestand staat deze test, en hij is groen:

```python
def test_te_breed() -> None:
    with pytest.raises(Exception):
        lees(None)
```

Klinkt goed, maar het is dezelfde `lees(None)` als in stap 1. Die geeft geen `MeetFout`, maar een `TypeError` die `lees()` niet opvangt. Alleen: bijna elke fout stamt af van `Exception`, ook `TypeError` (rondleiding [deel C, de stamboom](code/rondleiding__llm_client-c.md#de-ouder-bepaalt-wie-hem-opvangt)). Dus vangt `pytest.raises(Exception)` hem toch.

Groen dus, om een reden die niets met de bedoeling te maken heeft. Zet er `MeetFout` neer in plaats van `Exception`, en je hebt precies de rode test uit stap 1, met de `TypeError` onderaan. Dat is wat er echt aan de hand is.

In ons project ligt precies dezelfde val klaar. Een van de bevindingen van 1 november: als Ollama een lijst terugstuurt in plaats van een dict, struikelt `chat()` over `data.get(...)`. Nagemeten met een nep-server die `[1, 2]` terugstuurt:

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

`assert False` faalt altijd, en toch is de test groen. De fout van `lees()` springt meteen het blok uit, want een `raise` verlaat het blok ([deel C, sectie 2](code/rondleiding__llm_client-c.md#2-zelf-een-fout-gooien-raise-nieuwe-constructie)). De regel eronder komt dus nooit aan de beurt. Controles horen ná het blok. Hoe je daar nog bij de gevangen fout komt, zie je in [les 02i](02i-de-gevangen-fout-en-zijn-oorzaak.md).

## 7. Zelf proberen

```bash
uv run pytest notes/code/voorbeelden/test_fout_verwacht_voorbeeld.py -v
```

Je hoort 7 keer `PASSED` te zien, van `test_met_try` tot en met `test_assert_na_de_fout`, en onderaan `7 passed` (echt gedraaid). De functies die met `controleer_` beginnen, staan er niet tussen. En onthoud: twee van die groene tests zijn groen om de verkeerde reden (sectie 6).

**Speelopdrachten** (optioneel):
1. Hernoem `controleer_geen_fout` naar `test_geen_fout` en draai opnieuw. Let op de regel die met `Failed:` begint.
2. Verander in `test_te_breed` het woord `Exception` in `TypeError`. Let op de uitslag, en vergelijk met `controleer_andere_fout` uit stap 1.
3. Hernoem `controleer_melding_letterlijk` en draai. Lees de laatste regel van de melding, en maak de test op twee manieren groen.

## 8. Analogie

Een verwachte fout is eigenlijk een overbereiktest. Bij sommige keuringen zet je bewust een waarde boven het bereik op een instrument en kijk je of het display `OL` toont, en geen getal. De test slaagt juist áls de foutindicatie komt. Staat er toch een getal, dan keur je af. Dat is *DID NOT RAISE*.

De rest past er ook in. `match` is kijken wélke indicatie er staat: `OL` is goed, `Err 21: reference unstable` is ook een foutmelding, maar niet die van deze test. En `pytest.raises(Exception)` is elke foutmelding goedkeuren: dan keur je een instrument met een kapotte referentie goed op een overbereiktest.

Waar de vergelijking ophoudt: een overbereiktest belast het instrument, en de reactie heeft een tijd en een niveau, met een tolerantie. `pytest.raises` kost niets en kent maar twee uitkomsten: de fout kwam, of hij kwam niet.

## 9. Samenvatting

**Kern:** een test die een fout verwacht, is groen als de soort fout komt die je noemt, en rood als er geen fout komt of een fout van een andere soort. `pytest.raises(Soort)` zet een vangnet om de aanroep, en met `match` controleer je de melding. `match` is een zoekpatroon, dus `( )`, `?` en `.` doen daar iets anders dan je verwacht.

**Begrippen:**
- **Verwachte fout** (`pytest.raises`): een test die groen is als in het blok de genoemde soort fout komt (of een kind ervan), en rood bij geen fout (`DID NOT RAISE`) of een fout van een andere soort (die gaat gewoon naar boven).
- **Zoekpatroon** (`match`, *regex*): pytest zoekt het patroon ergens in de melding. Een paar tekens hebben een eigen betekenis; `re.escape` maakt alles letterlijk.

**Knoppen:** de soort zo nauw als kan · een stuk van de melding of `re.escape` · alleen de aanroep in het blok.

**Foutmodi:** `DID NOT RAISE` (de fout bleef uit) · een andere soort dan verwacht · speciale tekens in `match` · te breed met `Exception` · een `assert` in het blok die nooit draait.

## 10. Wat we hiermee gaan bouwen

Je kunt nu vastleggen dát er een fout komt, en welke melding hij heeft. Eén ding blijft nog liggen: wat er ín die gevangen fout zit, en of de oorzaak goed bewaard is. Een melding kan namelijk kloppen terwijl er iets heel anders misging.

Dat is les [02i](02i-de-gevangen-fout-en-zijn-oorzaak.md). Daar zie je ook hoe de nep-server bij schakel 1 en 2 het transport laat falen, en wat `chat()` daarvan maakt. Daarna komt bouwstap 2b, waarin elke schakel een eigen test krijgt met `pytest.raises(LLMError, match=...)`.
