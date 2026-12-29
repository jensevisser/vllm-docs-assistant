# Bouwstap 2b, deel 3 — Schakel 5 strenger

**Kernregel: een type hint is een etiket, geen keuring. Wat van buiten binnenkomt, controleer je zelf, op de plek waar het binnenkomt.**

## 1. Inleiding

**Waar we zijn:** bouwstap 2b, deelstap 3 van 7.

```
  bouwstap 2b
    1  schakel 1: geen verbinding                         (af)
    2  schakel 2–5: dezelfde vorm                         (af, jij schreef ze)
    3  schakel 5 strenger: list als antwoord, content: null  ← dit bestand
    4  elke except op zijn eigen schakel
    5  de melding noemt de echte client
    6  "truncate": false in de payload
    7  de waarschuwing bij done_reason=length
```

Tot nu toe testten we gedrag dat al goed was. Om zo'n test rood te zien, zetten we even iets in `chat()` uit. Nu gaat het voor het eerst andersom: `chat()` doet iets echt fout.

Dus eerst de test, die rood is omdat de fout er nog in zit. Dan de reparatie, en dan wordt hij groen. Dat is de eerste variant uit [les 02d, stap 6](../02d-tests-en-pytest.md#stap-6--eerst-rood-dan-groen).

**Wat je al weet:**
- de vijf schakels: [les 02c, stap 2](../02c-wat-er-mis-kan-gaan.md#stap-2--de-foutketen-vijf-schakels);
- de controle van schakel 5, met `.get`, `isinstance` en kortsluiting: [rondleiding deel D, sectie 3](rondleiding__llm_client-d.md#3-schakel-5-de-inhoud-controleren-regels-7173);
- welk JSON welk Python-type wordt: [les 02a, stap 4](../02a-vraag-en-antwoord-over-http.md#stap-4--json-de-taal-van-de-inhoud);
- de twee soorten rood bij `pytest.raises`: [les 02h, stap 1](../02h-testen-dat-er-een-fout-komt.md#stap-1--een-verwachte-fout-pytestraises);
- de vorm van een fouttest: [deel 1](bouwstap__2b-1-geen-verbinding.md).

**Na dit deel kun je:**
- uitleggen waarom Python een verkeerd type niet tegenhoudt;
- een test lezen voor een fout die nog in de code zit, en zien dat hij om de goede reden rood is;
- zelf de tweede reparatie maken: `content: null`.

**Nieuwe begrippen (2):** de type hint als etiket, en controleren aan de grens. Geen nieuwe Python-constructie.

Open [`tests/test_llm_client.py`](../../tests/test_llm_client.py) en [`src/llm_client.py`](../../src/llm_client.py) ernaast. De nieuwe test staat op regel 163–177, de reparatie op regel 71–72.

## 2. Het probleem: twee gaten in schakel 5

Schakel 5 vraagt nu: is `message` een dict, en staat er een `content` in? Dat lijkt genoeg. Ik heb de nep-server een paar vreemde antwoorden laten geven. Zo reageerde `chat()` vóór deze deelstap (echt gedraaid):

| De server stuurt | `chat()` deed |
|---|---|
| `[{...}]`, een array (in Python een `list`) | kale `AttributeError: 'list' object has no attribute 'get'` |
| `"hallo"`, een losse tekst | kale `AttributeError: 'str' object has no attribute 'get'` |
| `null` | kale `AttributeError: 'NoneType' object has no attribute 'get'` |
| `{"message": {"content": null}}` | geen fout: een `ChatResult` met `content=None` |
| `{"message": {"content": 42}}` | geen fout: een `ChatResult` met `content=42` |

Dat zijn twee verschillende gaten.

**Gat 1: een kale fout.** De bovenste drie zijn allemaal geldige JSON. Schakel 4 laat ze dus door. Maar het is geen JSON-object, en dan loopt `data.get(...)` vast. Er komt een `AttributeError` uit `chat()`, geen `LLMError`.

> **JSON of JSON-object?** JSON is de taal. Een JSON-object is één vorm in die taal: die met `{ }`. Een array `[ ]`, een losse tekst, een getal, `true`, `false` en `null` zijn óók geldige JSON ([les 02a, stap 4](../02a-vraag-en-antwoord-over-http.md#stap-4--json-de-taal-van-de-inhoud)).
>
> Ollama stuurde tot nu toe steeds een object. Daardoor lijken de twee woorden hetzelfde. Zo zijn er drie soorten fout antwoord:
>
> | Het antwoord | Wie keurt het af |
> |---|---|
> | geen geldige JSON, zoals `dit is geen json` | schakel 4 |
> | geldige JSON, maar geen object, zoals `[1, 2, 3]` | schakel 5, de nieuwe controle (regel 71) |
> | een object, maar zonder `message.content` | schakel 5, de controle die er al was (regel 75) |
>
> `chat()` wil een object, want alleen een object heeft velden met een naam, zoals `message`. Een `list` heeft alleen plaatsen: `[0]`, `[1]`. Alle zeven gevallen op een rij staan in [`voorbeelden/json_vormen.py`](voorbeelden/json_vormen.py).

De meetlat vangt straks alleen `LLMError` op. Die `AttributeError` glipt daar langs, en de hele run stopt. Dat is hetzelfde probleem als de `ReadError` uit [deel C, sectie 6](rondleiding__llm_client-c.md#6-wat-chat-nog-níet-opvangt).

**Gat 2: stil falen.** De onderste twee komen er gewoon doorheen. `chat()` geeft een `ChatResult` terug met `None` of `42` als tekst. Pas later gaat het mis, ergens anders. Bijvoorbeeld als de meetlat in de tekst wil zoeken. Dat is precies het stille falen uit [les 02c, stap 5](../02c-wat-er-mis-kan-gaan.md#stap-5--luid-falen-nooit-stil): de fout komt ver van de plek waar hij ontstond.

Stuurt Ollama zoiets dan? Een gezonde Ollama niet. Schakel 5 is er voor de rest: een ander programma op die poort, een proxy ertussen, of later een andere backend.

## 3. Waarom Python dit niet tegenhoudt

Kijk naar `ChatResult`. Daar staat `content: str`. Toch ging `None` erin zonder klacht. Hoe kan dat?

Een type hint is een **etiket**. Python leest het en bewaart het, maar het keurt niets. Wat er werkelijk in een variabele zit, bepaalt de code die hem vult. Het etiket zegt alleen wat de schrijver bedoelde.

Het voorbeeld [`voorbeelden/type_hint_is_een_etiket.py`](voorbeelden/type_hint_is_een_etiket.py) laat het in vier stukjes zien:

```python
@dataclass(frozen=True)
class Meting:
    waarde: float
    eenheid: str


def dubbel(x: float) -> float:
    return x * 2
```

De uitvoer (echt gedraaid):

```
1. Het etiket zegt float, maar er gaat tekst in
   dubbel(5.0) = 10.0
   dubbel('5') = '55'
2. Een dataclass keurt ook niets
   Meting(waarde=None, eenheid=['V'])
3. De fout komt pas waar je de waarde gebruikt
   TypeError: unsupported operand type(s) for *: 'NoneType' and 'int'
4. JSON van buiten: de vorm bepaalt de afzender, niet jouw code
   type: <class 'list'>
   AttributeError: 'list' object has no attribute 'get'
```

Stuk 1 is het venijnigst. Tekst keer twee is in Python gewoon de tekst twee keer. Er komt dus geen fout, maar een fout antwoord: `'55'` in plaats van `10.0`.

Stuk 2 is de `Meting` uit [rondleiding deel D, sectie 4](rondleiding__llm_client-d.md#4-een-eigen-resultaat-dataclass-nieuwe-constructie). Een dataclass maakt het object, met wat je erin stopt. De typen naast de velden zijn ook daar alleen etiketten.

Stuk 3 laat zien waar de fout dan wél komt: pas als iemand de waarde gebruikt. Niet bij het maken van de `Meting`, maar een paar regels verder, in `dubbel`.

Stuk 4 is ons gat 1, los nagebouwd. `type(data)` laat zien wat er werkelijk in `data` zit: een `list`. En een `list` kent geen `.get`.

**Wie leest het etiket dan wel?** Jij, als je de code leest. En een *type checker*, zoals mypy of pyright: een programma dat de etiketten vóór het draaien naloopt. Die zit niet in ons project.

Maar ook een type checker helpt hier niet. Het etiket van `response.json()` in httpx is `Any`: "kan alles zijn" (nagekeken in de broncode van httpx). Logisch, want httpx kan niet weten wat de server gaat sturen. Niemand kan dat beloven. Alleen een controle tijdens het draaien kan het vaststellen.

## 4. De test, eerst rood

```python
def test_schakel_5_antwoord_is_een_lijst() -> None:                              # regel 163
    """Schakel 5: geldige JSON, maar een lijst in plaats van een object, wordt een LLMError."""

    def nep_ollama(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=[ANTWOORD_OK])                           # regel 167

    client = httpx.Client(
        transport=httpx.MockTransport(nep_ollama),
        base_url="http://nep-ollama",
    )
    with pytest.raises(LLMError, match="geen JSON-object") as excinfo:           # regel 173
        chat("qwen3.5:9b", [{"role": "user", "content": "zeg hallo"}], client=client)
    client.close()

    assert excinfo.value.__cause__ is None                                       # regel 177
```

Het patroon ken je uit [deel 1](bouwstap__2b-1-geen-verbinding.md#2-de-test). Drie dingen zijn nieuw.

**De nep-server (regel 167)** geeft `[ANTWOORD_OK]`. Dat is het goede antwoord, maar verpakt in een array: `[ ... ]`. De statuscode is 200 en de JSON is geldig, dus schakel 3 en 4 laten het door. Het komt precies bij schakel 5 aan.

**De melding (regel 173).** `geen JSON-object` staat nog nergens in `chat()`. Die melding gaat de reparatie maken. "JSON-object" is de vorm `{...}` uit [les 02a, stap 4](../02a-vraag-en-antwoord-over-http.md#stap-4--json-de-taal-van-de-inhoud).

**Géén oorzaak (regel 177).** `chat()` gooit deze fout zelf, niet vanuit een `except`. Er is dus geen `from e`, en `__cause__` hoort `None` te zijn ([les 02i](../02i-de-gevangen-fout-en-zijn-oorzaak.md)).

Waarom dat vastleggen? Stel dat iemand later de hele functie in één brede `except Exception as e` zet, met `raise LLMError(...) from e`. Dan vangt die de `AttributeError` op, en de test zou zonder regel 177 gewoon groen blijven.

Met regel 177 wordt hij rood, want de oorzaak is dan een `AttributeError`. Zo ligt vast dat de controle het werk doet, en niet een vangnet.

Vóór de reparatie gaf `uv run pytest` dit (echt gedraaid, ingekort):

```
tests/test_llm_client.py .......F                                        [100%]
...
        with pytest.raises(LLMError, match="geen JSON-object") as excinfo:
>           chat("qwen3.5:9b", [{"role": "user", "content": "zeg hallo"}], client=client)
...
>       message = data.get("message")
                  ^^^^^^^^
E       AttributeError: 'list' object has no attribute 'get'

src/llm_client.py:71: AttributeError
...
FAILED tests/test_llm_client.py::test_schakel_5_antwoord_is_een_lijst - Attri...
========================= 1 failed, 7 passed in 0.06s ==========================
```

Dit is de derde rij uit de tabel in [les 02h, stap 1](../02h-testen-dat-er-een-fout-komt.md#stap-1--een-verwachte-fout-pytestraises): er kwam een fout van een andere soort. pytest noemt de `LLMError` die je verwachtte niet. Je ziet het aan de onderste `E`-regel: daar staat `AttributeError`.

En het is rood om de goede reden. Het is precies gat 1 uit sectie 2, op de regel waar we het verwachtten. Deze keer heb ik niets uitgezet: de fout zat er echt in.

## 5. De reparatie

```python
    seconds = time.perf_counter() - start                                        # regel 69

    if not isinstance(data, dict):                                               # regel 71
        raise LLMError(f"Onverwacht antwoord, geen JSON-object: {data}")

    message = data.get("message")                                                # regel 74
    if not isinstance(message, dict) or "content" not in message:
        raise LLMError(f"Onverwacht antwoord, geen message.content: {data}")
```

Twee regels erbij: 71 en 72. Ze hebben dezelfde vorm als de controle eronder ([deel D, sectie 3](rondleiding__llm_client-d.md#3-schakel-5-de-inhoud-controleren-regels-7173)). Klopt het type niet, dan een `LLMError`, met het hele antwoord in de melding. Zo zie je wat er wél kwam.

**Waarom een eigen controle?** Met kortsluiting kon het ook in de regel eronder. Maar twee meldingen zeggen meer dan één. "Geen JSON-object" en "geen message.content" wijzen naar een ander probleem.

**Waarom hier?** Regel 71 staat direct na het `try`-blok, vóór het eerste gebruik van `data`. Dat is **de grens**: de plek waar gegevens van buiten onze gegevens worden.

Vóór de grens kan `data` alles zijn. Na de grens is het een dict, en elke regel eronder mag daarop rekenen. Ook het etiket `raw: dict` van `ChatResult` klopt nu echt.

Het is niet in het `try`-blok gezet, om dezelfde reden als in [deel D, sectie 3](rondleiding__llm_client-d.md#3-schakel-5-de-inhoud-controleren-regels-7173): dit is geen fout van httpx die vertaald moet worden. Het is onze eigen controle.

Na de reparatie (echt gedraaid):

```
tests/test_llm_client.py::test_geldig_antwoord_wordt_chatresult PASSED   [ 12%]
tests/test_llm_client.py::test_chat_verstuurt_juiste_verzoek PASSED      [ 25%]
tests/test_llm_client.py::test_schakel_1_geen_verbinding PASSED          [ 37%]
tests/test_llm_client.py::test_schakel_2_Het_duurt_te_lang_voor_er_antwoord_komt PASSED [ 50%]
tests/test_llm_client.py::test_schakel_3_model_bestaat_niet PASSED       [ 62%]
tests/test_llm_client.py::test_schakel_4_body_geen_geldige_json PASSED   [ 75%]
tests/test_llm_client.py::test_schakel_5_Geldige_json_zonder_veld_message_punt_content PASSED [ 87%]
tests/test_llm_client.py::test_schakel_5_antwoord_is_een_lijst PASSED    [100%]

============================== 8 passed in 0.03s ===============================
```

Ik heb de tabel uit sectie 2 daarna opnieuw gemeten. De array, de losse tekst en `null` geven nu een `LLMError`. Bijvoorbeeld: `Onverwacht antwoord, geen JSON-object: hallo`. Gat 1 is dicht.

`content: null` en `content: 42` komen er nog steeds doorheen. Dat is gat 2, en dat is voor jou (sectie 9).

## 6. Wat deze controle bewust niet doet

**Lege tekst mag.** `""` is tekst. Of een leeg antwoord slecht is, beslist de meetlat: die geeft het een score. Schakel 5 controleert de vorm, niet de kwaliteit.

**De andere velden controleren we niet.** `done_reason` en de tokentellingen hebben het etiket `| None`. Ze mogen ontbreken, en we loggen en bewaren ze alleen.

Worden het er meer, dan wordt dit handwerk. Bijvoorbeeld als in bouwstap 6 een tweede route hetzelfde `ChatResult` vult. Het gereedschap daarvoor is Pydantic ([CLAUDE.md §6](../../CLAUDE.md#6-omgeving-harde-regels)): dat keurt alle velden tegen hun etiket in één keer. Voor één veld is het nu meer code dan controle. Het staat in de [zijpaden](../zijpaden.md#code).

## 7. Analogie

Een referentiestandaard komt binnen met een etiket: "10 V". In het lab vertrouw je dat etiket niet blind. Er is een ingangscontrole, één keer, bij de deur. Daarna gaat hij de kast in, en vanaf dan mag iedereen erop rekenen.

Regel 71 is die ingangscontrole. `data` komt binnen, wordt één keer gekeurd, en de rest van `chat()` rekent erop.

Waar de vergelijking ophoudt: in het lab komt een etiket uit een gecalibreerd proces. Een type hint schrijft de programmeur er zelf op, en het draaiende programma kijkt er nooit naar. En onze ingangscontrole keurt alleen de vorm. Ze kijkt of er een referentie in de doos zit en geen schroevendraaier, maar ze calibreert hem niet.

## 8. Zelf proberen

```bash
uv run pytest -v
```

Verwacht: `8 passed`, zoals in sectie 5. Heb je sectie 9 al gedaan, dan `9 passed`.

```bash
uv run python notes/code/voorbeelden/type_hint_is_een_etiket.py
```

De uitvoer staat in sectie 3. Ollama hoeft voor geen van beide te draaien.

**Speelopdracht** (optioneel): verander in de nieuwe test op regel 167 `json=[ANTWOORD_OK]` in `json=None`. Draai `uv run pytest`. Let op welke melding er komt, en bij welke schakel uit [les 02c](../02c-wat-er-mis-kan-gaan.md#stap-2--de-foutketen-vijf-schakels) die hoort. Zet het daarna terug.

## 9. Zelf schrijven: gat 2, `content: null`

Het mechanisme heb je nu één keer gezien: eerst de test, rood om de goede reden, dan de reparatie. Gat 2 is voor jou.

| Wat | Invullen |
|---|---|
| plek | onder de lijst-test |
| nep-server | `httpx.Response(200, json={"message": {"role": "assistant", "content": None}})` |
| `match` | een stuk van de bestaande melding van schakel 5 |
| oorzaak | geen, net als regel 177 |

`42` hoeft geen eigen test. Het is dezelfde vraag: is het tekst?

**Eerst rood.** Draai de test vóór je `chat()` aanraakt. Hij hoort rood te zijn, maar anders dan de lijst-test in sectie 4. Let op de regel die met `Failed:` of `E` begint, en zoek hem op in de tabel van [les 02h, stap 1](../02h-testen-dat-er-een-fout-komt.md#stap-1--een-verwachte-fout-pytestraises).

**Dan de reparatie, op regel 75.** De controle vraagt nu: staat `content` erin? Hij moet vragen: is `content` tekst? Een hint: `message.get("content")` geeft `None` als het veld ontbreekt, en `None` is geen tekst. Eén vraag kan dus `"content" not in message` helemaal vervangen. Let op de volgorde van de kortsluiting ([deel D, sectie 3](rondleiding__llm_client-d.md#3-schakel-5-de-inhoud-controleren-regels-7173)).

De melding mag blijven zoals hij is. Het hele antwoord staat erin, dus je ziet zelf of het veld ontbrak of `None` was.

**Neem één ding mee.** Je eerdere test voor schakel 5 (regel 145–160) controleert nog niet dat er géén oorzaak is. Zet daar dezelfde regel onder als regel 177.

Verwacht na afloop: `9 passed`. Controleer met `git status` dat alleen het testbestand en [`src/llm_client.py`](../../src/llm_client.py) gewijzigd zijn.

Schrijf je het zelf, zeg dan "review". Wil je dat ik het voordoe, zeg dan "door".

### Zo is het geworden

Jij hebt gat 2 zelf dichtgemaakt, met een andere oplossing dan de hint. In plaats van één vraag voor alles staat er nu een eigen controle onder:

```python
    message = data.get("message")                                                # regel 74
    if not isinstance(message, dict) or "content" not in message:
        raise LLMError(f"Onverwacht antwoord, geen message.content: {data}")

    if not isinstance(message["content"], str):                                  # regel 78
        raise LLMError(
            f"Onverwacht antwoord, de waarde van de message.content is geen string: {data}"
        )
```

Dat kost een paar regels meer, maar de melding zegt nu wat er mis is: het veld ontbreekt, of er staat geen tekst in.

Vóór de reparatie was de test (regel 180–198) rood met `Failed: DID NOT RAISE LLMError`. Dat is het andere soort rood dan in sectie 4: er kwam helemaal geen fout. Daarna: `9 passed`.

**De volgorde telt.** De drie controles bouwen op elkaar: is het een dict, zit `content` erin, is het tekst? Zet je de laatste vóór de tweede, dan geeft `{"message": {}}` een kale `KeyError: 'content'` (echt gedraaid).

**Groen om de verkeerde reden.** Een tussenversie keurde `data.values`. Dat is een methode van elke dict, geen waarde uit het antwoord, en dus nooit een `str`. `chat()` keurde daardoor élk antwoord af. De fouttest vindt dat prima: er komt immers een `LLMError`. Alleen de tests met een goed antwoord werden rood. Daarom heb je allebei nodig.

## 10. Samenvatting

**Kern:** een type hint is een etiket, geen keuring. Python leest hem, maar houdt een verkeerd type niet tegen; de fout komt pas waar de waarde gebruikt wordt, vaak ver van de plek waar hij binnenkwam. Daarom controleer je gegevens van buiten zelf, één keer, op de grens. In `chat()` is dat direct na het `try`-blok.

Een test voor een fout die nog in de code zit, is rood zonder dat je iets uitzet. Kijk dan of hij rood is om de goede reden: de juiste fout, op de juiste regel.

**Begrippen:**
- **type hint (etiket)**: wat de schrijver bedoelde, zoals `content: str`. Python controleert het niet tijdens het draaien.
- **de grens**: de plek waar gegevens van buiten jouw gegevens worden. Daar controleer je de vorm; daarna mag de code erop rekenen.

**Foutmodi:**
- op een etiket vertrouwen bij gegevens van buiten: `response.json()` kan elke vorm geven;
- een kale fout die langs de meetlat glipt, omdat het geen `LLMError` is;
- stil een `None` doorgeven: de fout komt later, ergens anders;
- een fout antwoord zonder fout, zoals `'55'` in plaats van `10.0`;
- een fouttest die groen is omdat de code álles afkeurt: alleen een test met een goed antwoord laat dat zien.

## 11. Wat nu

Na sectie 9 (gat 2) komt deelstap 4: elke `except` op zijn eigen schakel, met een vangnet voor de rest van de verbindingsfouten.
