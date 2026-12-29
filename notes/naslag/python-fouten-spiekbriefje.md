# Python fouten — spiekbriefje

Fouten opvangen, gooien en vertalen. De rest van Python staat op [python-spiekbriefje.md](python-spiekbriefje.md).

**Inhoud**
- [Een fout opvangen met try, except en finally](#een-fout-opvangen-met-try-except-en-finally)
- [Waar een fout naartoe gaat (naar boven)](#waar-een-fout-naartoe-gaat-naar-boven)
- [Zelf een fout gooien met raise](#zelf-een-fout-gooien-met-raise)
- [Een eigen soort fout maken](#een-eigen-soort-fout-maken)
- [De stamboom van fouten en waarom nooit een kale except](#de-stamboom-van-fouten-en-waarom-nooit-een-kale-except)
- [De soorten die je tegenkomt](#de-soorten-die-je-tegenkomt)
- [Een fout vertalen met raise from](#een-fout-vertalen-met-raise-from)

## Een fout opvangen met try, except en finally

```python
try:
    uitkomst = a / b              # probeer dit
except ZeroDivisionError as e:    # alleen DEZE soort fout; e = de fout
    uitkomst = None
finally:
    opruimen()                    # draait altijd, ook na een fout
```

Meerdere `except`-regels: Python kijkt ze van boven naar beneden langs; de eerste die past, wint. Dus: specifiek boven, het vangnet (een brede soort, zoals `httpx.RequestError`) onderaan. Andersom komen de specifieke nooit aan de beurt, zonder waarschuwing.
Houd het `try`-blok smal: alleen de regels waar die fout vandaan mag komen. Anders krijgt een andere fout dezelfde melding.
*Zie: `chat()`, regels 52–68 · rondleiding [deel B](../code/rondleiding__llm_client-b.md) · bouwstap [2b, deel 4](../code/bouwstap__2b-4-vangnet.md) · [`../code/voorbeelden/welke_except_vangt.py`](../code/voorbeelden/welke_except_vangt.py).*

## Waar een fout naartoe gaat (naar boven)

```
  script            ← bovenste laag
    └─ niveau1()    ← riep niveau2 aan
         └─ niveau2()
              └─ niveau3()   ← hier gaat het mis
```

Een fout zonder passende `except` gaat terug naar de aanroeper, laag voor laag, tot een passende `except`. Elke laag zonder `except` stopt meteen. Nergens gevonden → het programma stopt met een traceback: bovenste laag eerst, waar het misging onderaan. Lees een traceback dus van onderen.
*Zie: rondleiding [deel B](../code/rondleiding__llm_client-b.md) · [`../code/voorbeelden/naar_boven.py`](../code/voorbeelden/naar_boven.py).*

## Zelf een fout gooien met raise

```python
if waarde > 1000:
    raise ValueError(f"Waarde {waarde} V buiten bereik")   # maak een fout-object en gooi het
```

| | `return waarde` | `raise Fout(...)` |
|---|---|---|
| betekenis | klaar, hier is het resultaat | het lukt niet, iemand moet dit afhandelen |
| gaat naar | de aanroeper, als gewone waarde | naar boven, op zoek naar een `except` |

De functie stopt direct op de regel met `raise`.

Elke keer dat die regel draait, ontstaat een nieuw fout-object, ook bij precies dezelfde tekst. Op de regel zelf heeft het geen naam. Wie hem vangt, geeft hem er een: `except Fout as e` (alleen binnen dat blok) of `pytest.raises(Fout) as excinfo` (`excinfo.value`, ook na het blok).
*Zie: rondleiding [deel C](../code/rondleiding__llm_client-c.md) · `../code/voorbeelden/raise_demo.py bereik` · [`../code/voorbeelden/fout_is_een_object.py`](../code/voorbeelden/fout_is_een_object.py).*

## Een eigen soort fout maken

```python
class LLMError(Exception):              # erft alles wat een fout kan
    """Fout bij het aanroepen van het LLM."""

class LLMTimeoutError(LLMError): ...    # familie: except LLMError vangt deze ook
class X(LLMError, TimeoutError): ...    # twee ouders: beide except-regels vangen hem (spaarzaam)
```

**De ouder bepaalt wie hem opvangt:** een `except` is een `isinstance`-vraag, dus hij vangt de soort die erachter staat én alles wat daarvan erft. Eén richting: de ouder vangt het kind, het kind niet de ouder. Kies dus een ouder die past bij wat de fout ís, en waarvan je wilt dat bestaande `except`-regels je fout meepakken.
*Zie: `LLMError`, regel 14 · rondleiding [deel C](../code/rondleiding__llm_client-c.md) · [`../code/voorbeelden/erven.py`](../code/voorbeelden/erven.py).*

## De stamboom van fouten en waarom nooit een kale except

```
BaseException             ← stamvader: een fout moet hiervan afstammen, anders TypeError
 ├─ Exception             ← alle gewone fouten: ValueError, KeyError, OSError (→ TimeoutError, ConnectionError), ...
 ├─ KeyboardInterrupt     ← Ctrl+C
 ├─ SystemExit            ← sys.exit()
 ├─ GeneratorExit         ← intern signaal
 └─ BaseExceptionGroup    ← meerdere fouten tegelijk (async)
```

Alles naast `Exception` zijn stopsignalen, geen fouten. **Nooit** een kale `except:` of `except BaseException:`: die vangt ook Ctrl+C en `sys.exit()`, en dan stopt je programma niet meer. Alle gewone fouten opvangen = `except Exception:`.

## De soorten die je tegenkomt

**De naam van de fout zegt wat voor soort probleem het is, de tekst erachter zegt welk geval.** Dit is de tak onder `Exception`, ingekort tot wat in dit project langskomt.

```
Exception
 ├─ ValueError                   juiste type, onbruikbare waarde: float("OVLD")
 │   ├─ JSONDecodeError              geen geldige JSON: json.loads("zomaar")
 │   └─ UnicodeError                 bytes zijn geen leesbare tekst
 ├─ TypeError                    verkeerd type: None["content"]
 ├─ LookupError
 │   ├─ KeyError                     sleutel zit niet in de dict: {}["message"]
 │   └─ IndexError                   plek bestaat niet in de list: [][0]
 ├─ OSError                      het besturingssysteem zegt nee, met een errno
 │   ├─ FileNotFoundError            bestand bestaat niet (errno 2)
 │   ├─ PermissionError              mag niet (errno 13)
 │   ├─ TimeoutError                 duurde te lang
 │   └─ ConnectionError
 │       ├─ ConnectionRefusedError   er luistert niemand (errno 111)
 │       └─ ConnectionResetError     lijn hard verbroken (errno 104)
 ├─ AssertionError               een assert klopt niet: een rode test
 ├─ httpx.HTTPError              alles van httpx, met een eigen stamboom
 └─ LLMError                     onze eigen soort
```

De fouten van httpx zijn géén `OSError`, ook al staat `[Errno 111]` in de tekst. `except ConnectionError` vangt dus geen `httpx.ConnectError`.
*Zie: de tak van httpx op het [httpx-spiekbriefje](httpx-spiekbriefje.md#de-stamboom-van-httpx-fouten) · officieel en compleet: [Python, *Exception hierarchy*](https://docs.python.org/3.12/library/exceptions.html#exception-hierarchy).*

## Een fout vertalen met raise from

```python
try:
    float("OVLD")
except ValueError as e:
    raise MeetFout("Instrument gaf geen getal terug") from e   # "komt door e"
```

Een `raise` ín een `except` verlaat het hele `try/except`-blok: de andere `except`-regels van dat blok vangen hem niet; `finally` draait nog wel. De fout gaat naar de aanroeper.

| In een `except` | Traceback zegt | Gebruik |
|---|---|---|
| `raise X(...) from e` | "...was the direct cause of..." | **standaard**: bewuste vertaling |
| `raise X(...)` | "During handling ... another exception occurred" | vermijden: lijkt op een tweede, los probleem |
| `raise X(...) from None` | alleen de nieuwe fout | zelden: als de oorzaak niets toevoegt |

*Zie: `chat()`, regels 56–65 · rondleiding [deel C](../code/rondleiding__llm_client-c.md) · [`../code/voorbeelden/raise_demo.py`](../code/voorbeelden/raise_demo.py) en [`raise_in_except.py`](../code/voorbeelden/raise_in_except.py).*
