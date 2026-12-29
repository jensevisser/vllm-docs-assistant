# Zijpad: `with` van binnen

**Kernregel: bij `with` roept Python zelf twee methodes van het object aan, `__enter__` bij het ingaan en `__exit__` bij het verlaten. Wat `__exit__` teruggeeft, beslist of een fout naar boven gaat.**

## 1. Inleiding

**Waar dit vandaan komt:** uit [bouwstap 2b, deel 1](bouwstap__2b-1-geen-verbinding.md), sectie 4. Daar las je wat `with` doet: werk vooraf, het blok, en werk achteraf dat altijd gebeurt. Hier kijken we hoe Python dat regelt, en bouwen we een eigen mini-`pytest.raises`. Je hebt dit niet nodig voor de volgende bouwstap.

**Wat je al weet:**
- wat `with` doet, in het kort: bouwstap 2b, deel 1, sectie 4;
- de drie uitkomsten van `pytest.raises` (groen, `DID NOT RAISE`, een andere soort): les [02h, stap 1](../02h-testen-dat-er-een-fout-komt.md#stap-1--een-verwachte-fout-pytestraises);
- een class met `__init__` en `self`, en `issubclass`: [Python-spiekbriefje, *Overerving*](../naslag/python-spiekbriefje.md#overerving-een-class-bouwen-op-een-andere-class);
- een fout gaat naar boven tot iemand hem opvangt: rondleiding [deel B, sectie 3](rondleiding__llm_client-b.md#3-waar-een-fout-naartoe-gaat-naar-boven).

**Na dit zijpad kun je:**
- zeggen welke twee methodes Python aanroept bij `with`, en wanneer;
- uitleggen hoe `__exit__` beslist of een fout naar boven gaat;
- uitleggen waarom `excinfo` pas na het blok gevuld is.

**Nieuwe begrippen (3):** `__enter__` · `__exit__` en wat hij teruggeeft · context manager.

## 2. Het probleem

In 02h en 02i nam je twee dingen gewoon aan.

Het eerste: `pytest.raises` vangt een fout op. Maar in je test staat nergens een `except`. Waar gebeurt dat opvangen dan?

Het tweede: `excinfo` krijgt zijn naam al op de `with`-regel, maar is pas na het blok gevuld. Gebruik je hem ín het blok, dan krijg je dit (echt gedraaid):

```
AssertionError: .value can only be used after the context manager exits
```

Hoe kan iets al een naam hebben, maar nog leeg zijn? Beide antwoorden zitten in hoe `with` werkt.

## 3. Het idee in het kort

`with iets:` is een afspraak tussen Python en het object `iets`. Dat object heeft twee methodes met vaste namen. Python roept de eerste aan vóór het blok en de tweede erna.

De tweede wordt altijd aangeroepen, ook na een fout, en krijgt die fout dan te zien. Hij beslist: fout afgehandeld, of fout door naar boven. Daar zit het opvangen van `pytest.raises`, en daar wordt `excinfo` gevuld.

## 4. Hoe het werkt, stap voor stap

### Stap 1 — Twee methodes die Python zelf aanroept

```python
with iets as naam:
    blok
```

Python doet dan drie dingen, in deze volgorde:

1. **Ingaan.** Python roept `iets.__enter__()` aan. Wat die teruggeeft, krijgt de naam achter `as`.
2. **Het blok draait.** Stopt het door een fout, dan springt Python meteen naar stap 3. De rest van het blok slaat hij over.
3. **Verlaten.** Python roept `iets.__exit__(soort, fout, traceback)` aan. Altijd: na een gewoon einde én na een fout.

Bij een gewoon einde zijn de drie argumenten van `__exit__` alle drie `None`. Na een fout krijgt hij de soort, de fout zelf en de traceback. Dat laatste zijn de `File ...`-regels; die gebruiken we niet.

Dan volgt nog één beslissing, en daar draait alles om. Geeft `__exit__` `True` terug, dan is de fout afgehandeld. Python gaat dan verder na het blok, alsof er niets gebeurde. Geeft hij `False` terug, of niets, dan gaat de fout gewoon naar boven.

De twee lage streepjes ken je al van `__name__` en `__cause__`: namen van Python zelf. Hier betekenen ze: Python roept deze methodes zelf aan. Jij schrijft alleen `with`.

### Stap 2 — Een eigen vangnet

Met die drie stappen kun je zelf een mini-`pytest.raises` bouwen. Het voorbeeld staat in [`voorbeelden/with_van_binnen.py`](voorbeelden/with_van_binnen.py). Het gebruikt de multimeter uit [les 02h](../02h-testen-dat-er-een-fout-komt.md): `lees()` en `MeetFout`.

```python
class Vangnet:
    """Een mini-pytest.raises: in het blok moet een fout van `soort` vallen."""

    def __init__(self, soort):
        self.soort = soort
        self.gevangen = None

    def __enter__(self):
        print("  [enter] net opgehangen")
        return self  # dit krijgt de naam achter `as`

    def __exit__(self, soort_fout, fout, traceback):
        print(f"  [exit]  blok klaar, fout: {fout!r}")
        if soort_fout is None:
            raise AssertionError(f"DID NOT RAISE {self.soort.__name__}")
        if issubclass(soort_fout, self.soort):
            self.gevangen = fout
            return True  # True: fout afgehandeld, niet doorgeven
        return False  # False: fout gaat gewoon naar boven
```

Het is een gewone class met drie methodes. `__init__` onthoudt welke soort fout we verwachten. `__enter__` geeft het vangnet zelf terug. Al het keuren gebeurt in `__exit__`:

- **geen fout** (`soort_fout is None`): dan klopt er iets niet, en gooit het vangnet zelf een `AssertionError`;
- **de verwachte soort, of een kind ervan**: dat controleert `issubclass`, langs de stamboom uit [deel C](rondleiding__llm_client-c.md#de-ouder-bepaalt-wie-hem-opvangt). Het vangnet bewaart de fout en geeft `True`: afgehandeld;
- **een andere soort**: `False`, en de fout gaat door.

De `!r` in de f-string ken je uit het zijpad [`sys.argv`](zijpad__sys-argv.md#stap-1--de-lijst-bekijken): je krijgt de weergave van `repr()`, met de soort erbij. `self.soort.__name__` is de naam van de class als tekst, hier `MeetFout`.

Het script probeert de drie gevallen uit [les 02h, stap 1](../02h-testen-dat-er-een-fout-komt.md#stap-1--een-verwachte-fout-pytestraises) (echt gedraaid):

```
1. De verwachte fout
  [enter] net opgehangen
  [blok]  lees('OVLD')
  [exit]  blok klaar, fout: MeetFout("Geen getal: 'OVLD'")
  na het blok: MeetFout("Geen getal: 'OVLD'")
  oorzaak    : ValueError("could not convert string to float: 'OVLD'")

2. Geen fout in het blok
  [enter] net opgehangen
  [blok]  lees('10.0003')
  [exit]  blok klaar, fout: None
  daarna: AssertionError('DID NOT RAISE MeetFout')

3. Een andere soort fout
  [enter] net opgehangen
  [blok]  lees(None)
  [exit]  blok klaar, fout: TypeError("float() argument must be a string or a real number, not 'NoneType'")
  daarna: TypeError("float() argument must be a string or a real number, not 'NoneType'")
```

Kijk naar de volgorde in geval 1: `[enter]`, `[blok]`, `[exit]`. De regel "deze regel draait niet" uit het blok verschijnt inderdaad niet. Na de fout sprong Python meteen naar `__exit__`. Die gaf `True`, dus het script loopt door na het blok, met de fout in `net.gevangen`. Ook de oorzaak hangt er nog aan.

Geval 2 en 3 zijn de andere twee rijen uit de tabel van 02h. In geval 2 krijgt `__exit__` als fout `None`, en gooit het vangnet zelf een fout. In geval 3 gaat de `TypeError` door het net heen.

Om het script daar niet te laten stoppen, vang ik die twee op met een gewone `try / except` om het blok.

### Stap 3 — Zo doet `pytest.raises` het ook

Het echte `pytest.raises` werkt net zo. Ik heb de broncode van pytest 9.1.1 erbij gepakt (`_pytest/raises.py`). Zijn `__exit__` doet in dezelfde volgorde:

1. Geen fout? Dan `fail("DID NOT RAISE ...")`: de melding uit geval 2 hierboven.
2. Past de fout niet? Bij een andere soort: `return False`, en de fout gaat door. Bij een melding die niet bij `match` past: een `AssertionError` met `Regex pattern did not match`.
3. Past hij wel? Dan stopt hij de fout in `excinfo`, en geeft `True`.

Daarmee zijn de twee vragen uit sectie 2 beantwoord.

Het opvangen zit in `__exit__`. Die `return True` is de `except` die je in je test niet ziet.

En `excinfo`? Het `__enter__` van pytest maakt een lege `excinfo` en geeft die terug. Daarom heeft hij al een naam op de `with`-regel. Pas `__exit__` vult hem, als de fout binnen is. Daarom horen controles op `excinfo` na het blok.

### Stap 4 — Opruimen, en de vakterm

De meeste `with`-regels die je buiten tests tegenkomt, gaan over opruimen. Een `httpx.Client` is zo'n object: zijn `__exit__` sluit de client. Dat zag je in [`voorbeelden/with_opruimen.py`](voorbeelden/with_opruimen.py), ook na een fout in het blok.

Dat is precies wat `try / finally` doet ([deel B, sectie 2](rondleiding__llm_client-b.md#2-een-fout-opvangen-try--except--finally-nieuwe-constructie)), zoals het `finally`-blok in `chat()` de client sluit. Het verschil: met `with` schrijft de maker van het object dat opruimen één keer, in `__exit__`. Jij hoeft het daarna nergens meer op te schrijven.

Het `__exit__` van `httpx.Client` geeft niets terug (nagekeken in de broncode van httpx 0.28.1). Een fout in het blok gaat dus gewoon naar boven, nadat de client gesloten is. Dat is ook wat je wilt: opruimen, maar de fout niet verstoppen.

Een object met `__enter__` en `__exit__` heet een **context manager**. `pytest.raises(...)` geeft er een, een `httpx.Client` is er een, en een bestand uit `open(...)` ook.

## 5. Knoppen en keuzes

- **`True` of `False` uit `__exit__`.** Een context manager die opruimt, geeft niets terug, zodat de fout gewoon naar boven gaat. Alleen een keurder zoals `pytest.raises` geeft `True`, en dan alleen voor de soort die hij verwacht.
- **Zelf schrijven of gebruiken.** Zelf een context manager schrijven doe je zelden. Meestal gebruik je er een uit een library: httpx, pytest, of `open()` van Python zelf. Het nut van dit zijpad is dat je weet wat er gebeurt als je `with` ziet staan.

## 6. Waar het misgaat

| Symptoom | Oorzaak |
|---|---|
| een fout verdwijnt spoorloos, het script loopt gewoon door | `__exit__` geeft altijd `True` |
| `TypeError: 'type' object does not support the context manager protocol` | haakjes vergeten: `with httpx.Client:` in plaats van `with httpx.Client():`. Je geeft dan de class zelf, niet een object ervan |
| `AssertionError: .value can only be used after the context manager exits` | `excinfo.value` gebruikt ín het blok van `pytest.raises`; `__exit__` heeft hem nog niet gevuld |

Beide meldingen zijn echt gedraaid.

**Uitgewerkt voorbeeld: altijd `True`.** Zet in `Vangnet.__exit__` de laatste regel op `return True`, zodat hij altijd `True` geeft. Geval 3 geeft dan (echt gedraaid):

```
3. Een andere soort fout
  [enter] net opgehangen
  [blok]  lees(None)
  [exit]  blok klaar, fout: TypeError("float() argument must be a string or a real number, not 'NoneType'")
```

En daar houdt het op. Geen `daarna:`-regel, geen foutmelding. De `TypeError` is ingeslikt, terwijl hij helemaal niet verwacht werd.

Was dit een test geweest, dan was hij groen. Het is dezelfde val als `pytest.raises(Exception)` uit [les 02h, sectie 6](../02h-testen-dat-er-een-fout-komt.md#6-waar-het-misgaat): een net dat alles vangt, keurt niets.

## 7. Zelf proberen

```bash
uv run python notes/code/voorbeelden/with_van_binnen.py
```

De uitvoer staat in stap 2.

**Speelopdracht** (optioneel): zet in `__exit__` de regel `return True` op `return False`, en draai het script opnieuw. Let op bij welk geval het script stopt, en of de regel `na het blok:` nog verschijnt.

## 8. Analogie

| Bij `with` | Bij een hoogspanningstest |
|---|---|
| `__enter__`: vooraf | de opstelling aansluiten en de spanning opbouwen |
| het blok | de test zelf |
| `__exit__`: achteraf, altijd | het testobject ontladen, ook als de test halverwege afbreekt door een doorslag |

Waar de vergelijking ophoudt: het ontladen beslist niet of de doorslag "telt". Een `__exit__` kan dat wel, met `True` of `False`. En in het lab hangt "altijd ontladen" af van de procedure en de discipline; bij `with` dwingt Python het af.

## 9. Samenvatting

**Kern:** bij `with iets:` roept Python bij het ingaan `iets.__enter__()` aan en bij het verlaten `iets.__exit__(soort, fout, traceback)`. Dat verlaten gebeurt altijd, ook na een fout. Geeft `__exit__` `True` terug, dan is de fout afgehandeld; anders gaat hij naar boven.

`pytest.raises` keurt de fout in zijn `__exit__`. Daar zit het opvangen, en daar wordt `excinfo` gevuld.

**Begrippen:**
- **`__enter__`**: het ingaan; wat hij teruggeeft, krijgt de naam achter `as`.
- **`__exit__`**: het verlaten, altijd; `True` betekent "fout afgehandeld", `False` of niets betekent "door naar boven".
- **context manager**: een object met `__enter__` en `__exit__`, zoals `pytest.raises(...)`, een `httpx.Client` of een bestand.

**Knoppen:** `True` of `False` uit `__exit__` · zelf schrijven (zelden) of gebruiken.

**Foutmodi:** een `__exit__` die altijd `True` geeft en zo elke fout inslikt · `with httpx.Client:` zonder haakjes · `excinfo.value` gebruiken ín het blok.

## 10. Wat je hiermee gaat bouwen

Niets nieuws: dit zijpad verklaart wat je al gebruikt. Je herkent het voortaan in `with pytest.raises(...)`, in `with httpx.Client(...)`, en waarschijnlijk in `with open(...)` als de meetlat in bouwstap 4 zijn resultaten wegschrijft.
