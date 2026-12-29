# Les 02e — Testen zonder dat Ollama draait

**Kernregel: een nep-server op de plaats van Ollama test je eigen leidingwerk met een vaste invoer, niet hoe de echte server zich gedraagt.**

## 1. Inleiding

**Waar we zijn:** je weet nu wat een test is en hoe je hem draait. Eén ding ontbreekt nog: een invoer die vastligt.

```
  02c  wat er mis kan gaan (vijf schakels)
  02d  een test: assert, pytest, eerst rood dan groen
  02e  waar de invoer vandaan komt: de nep-server      ← deze les
  02f  httpx van dichtbij: waar de nep-server inhaakt
        │
        └──▶ bouwstap 2a: onze eerste test (staat er al), en zelf een spion schrijven
             daarna les 02h en 02i (testen dát er een fout komt) en bouwstap 2b

  zijpad:  02g  httpx.post of een eigen Client
```

**Wat je al weet:**
- hoe een test werkt en wat `assert` doet: les [02d](02d-tests-en-pytest.md);
- de vijf schakels die tussen `chat()` en een bruikbaar antwoord kunnen falen, met de melding die bij elke schakel hoort: les [02c](02c-wat-er-mis-kan-gaan.md);
- dat `chat()` een parameter `client` heeft die we nog nooit gebruikt hebben: rondleiding [deel A](code/rondleiding__llm_client-a.md).

**Waarom deze les nu:** onze tests moeten alle vijf schakels kunnen nabootsen, ook de twee die de echte Ollama nooit laat zien. Daarvoor moet je de server kunnen vervangen door iets dat jij bestuurt.

**Na deze les kun je:**
- uitleggen waarom we niet tegen de echte Ollama testen;
- aanwijzen op welke plek in `chat()` je een nep-server kunt aankoppelen, en waarom die plek er moet zijn;
- het verschil uitleggen tussen een nep-server die alleen antwoordt en een die ook meekijkt;
- zeggen wat een test met een nep-server níet bewijst, en hoe we dat opvangen.

**Nieuwe begrippen (4):** de nep-server · de koppelplaats · stub tegenover spion · de grens van een nep-server.

## 2. Het probleem

We willen voor elk van de vijf schakels uit [les 02c](02c-wat-er-mis-kan-gaan.md) een test. Probeer dat eens met de echte Ollama.

**Schakel 4 en 5 kun je niet maken.** Schakel 4 is "de body is geen geldig JSON", schakel 5 is "het veld `message.content` ontbreekt". Ollama stuurt altijd keurig JSON met een `message` erin. Juist het gedrag van `chat()` bij een kapot antwoord wil je vastleggen. En dat kapotte antwoord levert de echte server niet.

Hetzelfde geldt voor het gat uit [deel C, sectie 6](code/rondleiding__llm_client-c.md#6-wat-chat-nog-níet-opvangt). Om een `ReadError` te zien, zou Ollama midden in een antwoord moeten crashen.

**De inhoud ligt niet vast.** Gemeten in dit project: hetzelfde model, dezelfde prompt en dezelfde seed gaven op 25 oktober 53 tokens, en op 1 november 43. Er zaten drie Ollama-updates tussen. Een test die `content == "hallo"` eist, is dus op een dag rood zonder dat er iets stuk is.

Een instrument dat uit zichzelf een andere waarde aanwijst, kun je niet gebruiken om iets anders te keuren.

**Het is traag, en het is niet overal.** Een koude start kost seconden ([les 02b](02b-streaming-en-timeouts.md)) en 5,6 GB VRAM bij `num_ctx` 4096. Tests draai je tientallen keren per uur. Straks draaien ze ook automatisch op GitHub, bij elke push (vakterm: CI). Daar staat geen Ollama en geen videokaart.

## 3. Het idee in het kort

We zetten een **nep-server** op de plaats van Ollama. Dat is een paar regels Python die zich voordoen als de server. Ze geven precies terug wat wij opschrijven: een geldig antwoord, een `404`, of een body die geen JSON is.

Daarmee ligt de invoer vast, draait de test in honderdsten van seconden, en hoeft er geen model in je videokaart te staan. Wat je dan test, is niet Ollama, maar je eigen leidingwerk.

## 4. Hoe het werkt, stap voor stap

### Stap 1 — Wat een nep-server is

```
   normaal:    chat()  ──HTTP──▶  Ollama  ──▶  model op de GPU
   in een test:    chat()  ──────▶  nep-server (een paar regels Python)
```

De nep-server is code die doet alsof hij de server is. Hij neemt het verzoek aan en geeft een antwoord terug dat jij hebt opgeschreven. Geen netwerk, geen model, geen wachten. De vakterm is *mock*. In het Nederlands past "dubbel" er goed bij: een proefstuk dat de plaats inneemt van het echte werk.

Het belangrijkste gevolg: de uitkomst van je test hangt nu alleen nog af van **jouw** code. Wordt een test rood, dan is er iets in `chat()` veranderd — niet in het model, niet in het netwerk, niet in Ollama.

### Stap 2 — De koppelplaats: waar je de nep ertussen zet

Een nep-server werkt alleen als je code een plek heeft waar iets anders ingeschoven kan worden. Die plek noemen we hier de **koppelplaats**.

Kijk nog eens naar de ingang van `chat()` (rondleiding [deel A](code/rondleiding__llm_client-a.md)):

```python
def chat(
    model: str,
    messages: list[dict[str, str]],
    options: dict | None = None,
    *,
    timeout: float = 120.0,
    base_url: str = OLLAMA_URL,
    client: httpx.Client | None = None,     # ← de koppelplaats
) -> ChatResult:
```

En even verder:

```python
    http = client or httpx.Client(base_url=base_url, timeout=timeout)
```

Lees die regel nog eens met [les 02d](02d-tests-en-pytest.md) in je hoofd: *geef je een client mee, dan gebruikt `chat()` die. Geef je er geen, dan maakt hij zelf een echte.* Dat is de hele truc. In productie laat je `client` leeg, en gaat alles het netwerk op. In een test geef je een client mee die nergens naartoe gaat.

Zonder die parameter zou `chat()` altijd zijn eigen echte verbinding maken. Dan was hij **niet te testen** zonder Ollama.

Dat is een ontwerpkeuze die je vooraf moet maken. Je ziet hem terug in bijna elk testbaar programma: wat van buiten komt, geef je mee in plaats van het binnenin te maken. Denk aan een verbinding, een klok, een bestand of een willekeurig getal.

Een stelregel die je hierna overal tegenkomt: **je kunt alleen vervangen wat je erin laat.**

### Stap 3 — Wat je erin zet: een gemeten antwoord

Nu het antwoord dat de nep-server teruggeeft. Hier zit een valkuil die een test waardeloos maakt zonder dat je het ziet.

Verzin je zelf een JSON-structuur die lijkt op wat Ollama stuurt, dan test je je eigen verzinsel. Noem je het veld `tokens_in` terwijl Ollama `prompt_eval_count` stuurt, dan is je test groen en werkt `chat()` in het echt niet. De test bewijst dan alleen dat je code overeenkomt met je eigen aanname.

Daarom geldt: **het nep-antwoord is een echt gemeten antwoord.** In onze test staat letterlijk het antwoord dat de echte server ons gaf in [les 02a, sectie 4](02a-vraag-en-antwoord-over-http.md#4-hoe-het-werkt-stap-voor-stap), met de datum erbij in de repo.

Voor de faalgevallen geldt hetzelfde. De `404`-tekst in onze test is de tekst die Ollama echt stuurt als een model niet bestaat ([les 02c, stap 3](02c-wat-er-mis-kan-gaan.md#stap-3--eén-eigen-soort-fout-llmerror)).

### Stap 4 — Stub of spion: antwoorden of ook meekijken

Tussen `chat()` en de server gaat het verkeer twee kanten op. Daar draait deze hele stap om, dus eerst het plaatje:

```
            heenweg:  het verzoek    {"model": ..., "messages": ..., "stream": false, ...}
   chat()  ─────────────────────────────────────────────────────────▶  nep-server
           ◀─────────────────────────────────────────────────────────
            terugweg: het antwoord   {"message": {...}, "done_reason": "stop", ...}
```

Wat er op de heenweg gaat, bepaalt `chat()`. Wat er op de terugweg komt, bepaal jij, want jij schrijft de nep-server. Met die twee richtingen kan een nep-server twee dingen doen.

**Een stub bepaalt de terugweg.** Hij geeft een vast antwoord terug en doet verder niets met wat er binnenkomt. Daarmee test je wat `chat()` doet met wat er terugkomt. Staat elk veld op de goede plek in `ChatResult`? Geeft elke faalschakel de juiste `LLMError`?

Onze test uit bouwstap 2a is een stub. `nep_ollama` krijgt het verzoek wel binnen (de parameter `request`), maar kijkt er niet naar.

**Een stub is blind voor de heenweg.** Kijk wat de test uit bouwstap 2a controleert: alleen `result`. En `result` is helemaal gemaakt uit het antwoord. Niets van wat `chat()` verstuurde, komt in `ChatResult` terecht. Wat `chat()` ook verstuurt: de stub geeft hetzelfde antwoord terug, en de test blijft groen.

Dat is geen theorie, je kunt het zelf zien. Haal in [`src/llm_client.py`](../src/llm_client.py) regel 46 weg, `"stream": False,`, en draai de tests (echt gedraaid, toen alleen de stub-test bestond):

```
$ uv run pytest -q
.                                                                        [100%]
1 passed in 0.03s
```

Groen. Toch is `chat()` nu stuk. Zonder `"stream": false` stuurt de echte Ollama het antwoord in losse regels ([les 02b, stap 2](02b-streaming-en-timeouts.md#stap-2--hoe-een-gestreamd-antwoord-eruitziet)). Daar loopt `response.json()` op vast, met `Extra data` ([les 02b, stap 3](02b-streaming-en-timeouts.md#stap-3--waarom-responsejson-erop-vastloopt)). Elke aanroep eindigt dan bij schakel 4: *Antwoord is geen geldige JSON (stream per ongeluk aan?)*.

Dat laatste heb ik nagebootst met het gestreamde antwoord uit [les 02b](02b-streaming-en-timeouts.md) als nep-antwoord. Zet de regel daarna terug (Ctrl+Z in VSCodium).

**Een spion kijkt ook naar de heenweg.** Een spion geeft net als een stub een vast antwoord terug. Maar eerst legt hij opzij wat hij binnenkrijgt. Na de aanroep kijkt de test in dat opzijgelegde verzoek: stond `"stream": false` erin? Met een spion was de proef hierboven rood geworden.

Sinds je eigen spion-test (24 november, bouwstap 2a) is dat geen "was" meer. Dezelfde proef geeft nu (echt gedraaid, ingekort):

```
$ uv run pytest -q
.F                                                                       [100%]
...
E       KeyError: 'stream'
...
1 failed, 1 passed in 0.04s
```

De stub blijft groen (de `.`), de spion wordt rood (de `F`).

**Hetzelfde in het klein, uit jouw vak.** Het voorbeeldbestand [`code/voorbeelden/test_spion_voorbeeld.py`](code/voorbeelden/test_spion_voorbeeld.py) heeft een functie die werkt zoals `chat()`: één opdracht heen, één antwoord terug. Hij stuurt een SCPI-opdracht naar een multimeter en maakt van het antwoord een getal. De multimeter geef je mee als argument. Dat is de koppelplaats uit stap 2, en de techniek ken je uit [`functie_als_argument.py`](code/voorbeelden/functie_als_argument.py).

```python
def meet_spanning(bereik: int, multimeter) -> float:
    opdracht = f"MEAS:VOLT:DC? {bereik}"     # heenweg: wat we versturen
    antwoord = multimeter(opdracht)          # terugweg: wat er terugkomt
    return float(antwoord)
```

Daaronder staan twee tests. Hun nep-multimeters schelen precies één regel:

```python
def test_stub_antwoord_wordt_getal() -> None:
    def nep_multimeter(opdracht: str) -> str:
        return "+1.00003E+01"

    assert meet_spanning(10, nep_multimeter) == pytest.approx(10.0003)


def test_spion_juiste_opdracht() -> None:
    ontvangen: list[str] = []

    def nep_multimeter(opdracht: str) -> str:
        ontvangen.append(opdracht)       # meekijken: bewaar wat er binnenkomt
        return "+1.00003E+01"

    meet_spanning(10, nep_multimeter)
    assert ontvangen == ["MEAS:VOLT:DC? 10"]
```

De stub-test controleert alleen de terugweg: komt er uit `"+1.00003E+01"` het getal 10,0003? De spion-test leest zo:

- `ontvangen` is een lege lijst, gemaakt vóór de aanroep. Daar komen de aantekeningen van de spion in.
- In de nep-multimeter zet `ontvangen.append(opdracht)` elke binnenkomende opdracht in die lijst, en pas daarna geeft hij zijn vaste antwoord. Een functie binnen een functie mag een lijst van buiten aanvullen, net zoals `nep_ollama` het `ANTWOORD_OK` van buiten kan lezen.
- Na de aanroep vergelijkt de laatste regel wat er binnenkwam met wat er verstuurd had moeten worden. Het is een lijst omdat een functie de multimeter ook vaker kan aanroepen; zo ligt meteen vast dat er precies één opdracht ging.

Draai het voorbeeld:

```bash
uv run pytest notes/code/voorbeelden/test_spion_voorbeeld.py -v
```

Verwacht: `2 passed`. Verander dan in `meet_spanning` `DC` in `AC`, zodat de multimeter op wisselspanning staat, en draai opnieuw (echt gedraaid, ingekort):

```
notes/code/voorbeelden/test_spion_voorbeeld.py::test_stub_antwoord_wordt_getal PASSED [ 50%]
notes/code/voorbeelden/test_spion_voorbeeld.py::test_spion_juiste_opdracht FAILED [100%]
...
E       AssertionError: assert ['MEAS:VOLT:AC? 10'] == ['MEAS:VOLT:DC? 10']
E         
E         At index 0 diff: 'MEAS:VOLT:AC? 10' != 'MEAS:VOLT:DC? 10'
...
========================= 1 failed, 1 passed in 0.02s ==========================
```

Dit is de blinde vlek van een stub. De nep-multimeter antwoordt 10,0003, wat je ook vraagt: hij luistert niet naar de opdracht. Daarom merkt de stub-test niets. Alleen de spion ziet dat er om wisselspanning werd gevraagd. Zet het daarna terug op `DC`.

**Wanneer welke?** Dat kies je niet per project, maar per vraag die een test stelt:

| De vraag van de test | Richting | Nep-server |
|---|---|---|
| Wat doet `chat()` met dit antwoord? | terugweg | stub |
| Stuurt `chat()` het juiste verzoek? | heenweg | spion |

In bouwstap 2b gebruiken we ze allebei. Stubs voor de vijf faalschakels van stap 5, en een spion die vastlegt dat `"truncate": false` echt wordt meegestuurd. Waarom dat ertoe doet, staat in het uitgewerkte voorbeeld van sectie 6.

Je eigen test uit [bouwstap 2a, sectie 6](code/bouwstap__2a-eerste-test.md#6-zelf-schrijven-optioneel), op `"stream": false` en `"think": false`, is zo'n spion. Het is precies de test die de proef met regel 46 rood maakt. Hoe je in httpx bij het verzoek komt, staat daar en in les [02f](02f-httpx-van-dichtbij.md), stap 2.

### Stap 5 — De vijf schakels zijn het testplan

De tabel uit [les 02c, stap 2](02c-wat-er-mis-kan-gaan.md#stap-2--de-foutketen-vijf-schakels) is precies de lijst die we afwerken. Elke schakel krijgt zijn eigen nep-antwoord:

| Schakel | Wat de nep-server doet | Verwacht |
|---|---|---|
| 1 verbinding | een `ConnectError` opwerpen in plaats van antwoorden | `LLMError` over "draait de server?" |
| 2 wachten | een timeout opwerpen | `LLMError` met "Timeout na ..." |
| 3 statuscode | `404` met de tekst van Ollama | `LLMError` met "HTTP 404: ..." |
| 4 JSON | een body die geen JSON is | `LLMError` over geldige JSON |
| 5 inhoud | geldig JSON zonder `message` | `LLMError` over `message.content` |

Bouwstap 2a deed schakel 5 van de góede kant: een geldig antwoord komt goed in `ChatResult` terecht. Bouwstap 2b doet deze tabel, plus de reparaties die eruit volgen.

### Stap 6 — Wat een nep-server níet bewijst

Dit is de belangrijkste stap van de les, want hier zit de grens van het gereedschap.

Een groene test met een nep-server zegt: *mijn code doet wat ik bedacht had, gegeven dit antwoord.* Hij zegt niets over de werkelijkheid buiten mijn aanname. Drie dingen blijven dus onzichtbaar:

1. **Ollama kan veranderen.** Zou `done_reason` in een volgende versie `finish_reason` heten, dan blijven al onze tests groen en werkt de pijplijn niet meer.
2. **Het stille gedrag van de echte server.** Een te lange prompt wordt stil ingekort, met een nette `200 OK` ([FM-001](../FAILURE_MODES.md#fm-001-ollama-kort-een-te-lange-prompt-stil-in)). Geen enkele nep-test had dat ooit gevonden. Het is gemeten tegen de echte server, met de hand.
3. **De inhoud van het model.** Of het antwoord ergens over gaat, meet je niet met tests maar met de evaluatieset ([CLAUDE.md §6](../CLAUDE.md#6-omgeving-harde-regels)).

De opvang daarvoor is geen betere nep-server, maar een tweede soort controle ernaast: metingen tegen de echte server, **met een datum erbij**. Die leggen we vast in [`FAILURE_MODES.md`](../FAILURE_MODES.md), en straks in `eval/`. Zo houden we twee gescheiden vangnetten: tests voor het leidingwerk, metingen voor de wereld.

## 5. Knoppen en keuzes

- **Nep of echt?** Allebei, maar gescheiden. De testsuite draait zonder Ollama, altijd, en is dus groen of rood om een reden die bij ons ligt. Een echte aanroep is een aparte, handmatige meting. Zet je ze door elkaar, dan is de suite soms rood door iets buiten je code. En dan ga je rode tests negeren.
- **Hoe echt moet het nep-antwoord zijn?** Zo echt als de velden die je code aanraakt. Je mag velden weglaten die `chat()` niet gebruikt. Maar de velden die hij wél leest, moeten exact zo heten en hetzelfde type hebben als in het gemeten antwoord.
- **Eén nep-server per test of één voor alles?** Per test. Elke test heeft zijn eigen antwoord nodig, zoals een `404` of een kapotte body. Een gedeelde nep-server die alles moet kunnen, wordt al snel een tweede programma dat je zelf ook weer moet testen.
- **Hoeveel schakels test je?** Alle vijf. Ze zijn allemaal al eens voorgekomen ([les 02c](02c-wat-er-mis-kan-gaan.md)), en het is per schakel maar een paar regels.

## 6. Waar het misgaat

| Symptoom | Oorzaak |
|---|---|
| Alle tests groen, maar in het echt werkt het niet | nep-antwoord zelf verzonnen in plaats van gemeten |
| Test valt om zodra je een onbelangrijk veld toevoegt | te veel vastgelegd: het hele antwoord vergeleken waar één veld genoeg was |
| Je kunt een stuk code niet testen zonder de echte server | geen koppelplaats: de verbinding wordt binnenin gemaakt |
| Tests zijn groen, maar een nieuwe Ollama-versie breekt alles | de grens van stap 6; er hoort een gedateerde meting naast |
| Nep-server geeft nooit een fout, dus de foutafhandeling is nooit gedraaid | alleen het goede geval nagebootst |
| Tests groen, maar je code verstuurt het verkeerde verzoek | alleen een stub: aan het antwoord zie je niet wat er heen ging; daar hoort een spion bij (stap 4) |

**Uitgewerkt voorbeeld.** Stel dat we [FM-001](../FAILURE_MODES.md#fm-001-ollama-kort-een-te-lange-prompt-stil-in) nooit gemeten hadden en alleen nep-tests hadden. Onze nep-server geeft op elk verzoek een nette `200 OK` met een `message`. Dus ook bij een prompt van 6968 tokens: groen.

In Sprint 1 bouwen we dan een RAG-prompt met tien passages. Ollama kort die stil in tot 2050 tokens. De instructie bovenaan valt weg, en het model antwoordt uit zijn eigen verouderde kennis. Alle tests groen, de evaluatiescore omlaag, en geen enkele aanwijzing waar het aan ligt.

Daarom kwam `"truncate": false` niet uit een test, maar uit een meting. En daarom legt bouwstap 2b met een spion vast dat het veld ook echt wordt meegestuurd.

## 7. Zelf proberen

Dit is het mooiste bewijs dat de nep-server echt los staat van Ollama. Stop eerst je draaiende model:

```bash
ollama ps
ollama stop qwen3.5:9b
uv run pytest -v
```

Verwacht: `2 passed` (de stub en je spion-test), in honderdsten van seconden. Draait er niets meer op de GPU en gaat de test toch door, dan weet je dat er geen verzoek het netwerk op is gegaan.

Bij stap 4 staan nog twee proeven. Haal `"stream": False` weg: de stub-test blijft groen. En verander in het voorbeeld `DC` in `AC`: alleen de spion wordt rood.

**Speelopdrachten** (optioneel):
1. Open [`tests/test_llm_client.py`](../tests/test_llm_client.py) en zoek de twee regels die de koppelplaats gebruiken: de regel waar de nep-client wordt gemaakt, en de regel waar hij `chat()` in gaat.
2. Verander in `ANTWOORD_OK` de naam `prompt_eval_count` in `tokens_in` en draai de test. Let op welke `assert` klaagt, en vergelijk met de valkuil uit stap 3.

## 8. Analogie

**Een nep-server is een calibrator.** Wil je een multimeter keuren, dan meet je niet "iets in het veld". Je hangt er een bron aan die precies 10,0000 V geeft. Dan weet je dat elk verschil aan het instrument ligt en niet aan het signaal. De nep-server doet hetzelfde voor `chat()`: een bekende invoer, zodat elk verschil aan onze code ligt.

De koppelplaats is in die vergelijking de **ingang van het instrument**. Daar zet je óf het veldsignaal óf de calibrator op. Een instrument met een vastgesoldeerde sensor kun je niet keuren.

**Waar de vergelijking ophoudt:** een calibrator is herleidbaar tot een standaard, en die herleidbaarheid staat los van het instrument dat je keurt. Ons nep-antwoord is maar een kopie van één echte meting, van één dag, met één modelversie.

Het bewijst dat `chat()` doet wat we bedacht hadden; het bewijst niet dat Ollama zich vandaag nog zo gedraagt. Daarom staat er een datum bij onze metingen, en daarom blijven die metingen nodig.

## 9. Samenvatting

**Kern:** een nep-server is een paar regels code die de plaats van Ollama innemen en precies teruggeven wat wij opschrijven, ook een kapot antwoord. Je kunt hem alleen aankoppelen als je code daar een plek voor heeft: bij ons de parameter `client` van `chat()`. Het nep-antwoord moet een echt gemeten antwoord zijn, anders test je je eigen aanname. En een groene test met een nep-server bewijst alleen dat ons leidingwerk klopt. Hoe de echte server zich gedraagt, blijft een aparte meting met een datum.

**Begrippen:**
- **Nep-server** (*mock*): code die zich voordoet als een andere server, met een antwoord dat jij bepaalt.
- **Koppelplaats**: de plek waar je iets van buiten (verbinding, klok, bestand) meegeeft in plaats van het binnenin te maken; zonder zo'n plek is code niet te testen.
- **Stub tegenover spion**: een stub bepaalt wat er terugkomt; een spion legt ook vast wat er heen ging, zodat je kunt controleren wat je code *verstuurt*. Met alleen een stub blijft een test groen als je code het verkeerde verzoek stuurt.
- **De grens van een nep-server**: hij test jouw code, niet de wereld; verandert de echte server, dan blijven je tests groen.

**Knoppen:** nep of echt (en gescheiden houden) · hoe volledig het nep-antwoord is · één nep-server per test · welke schakels je nabootst.

**Foutmodi:** verzonnen nep-antwoord · geen koppelplaats · alleen het goede geval nagebootst · alleen een stub waar het verzoek gecontroleerd moet worden · te veel vastleggen · vertrouwen op groene tests zonder gedateerde meting ernaast.

## 10. Wat we hiermee gaan bouwen

In bouwstap 2a staat de eerste test al. Het gemeten antwoord uit [les 02a](02a-vraag-en-antwoord-over-http.md) gaat door een nep-server heen, en zeven `assert`-regels leggen vast dat elk veld goed in `ChatResult` terechtkomt.

Eerst zie je in les [02f](02f-httpx-van-dichtbij.md) waar zo'n nep-server in httpx precies inhaakt. Daarna lees je de uitleg van bouwstap 2a, [`code/bouwstap__2a-eerste-test.md`](code/bouwstap__2a-eerste-test.md), met de ene nieuwe constructie die daarvoor nodig is. Daar schrijf je ook zelf een spion (sectie 6).

Dan doen we bouwstap 2b: de tabel uit stap 5. Daarvoor komt er één nieuw stuk gereedschap bij: testen dát er een fout komt (les [02h](02h-testen-dat-er-een-fout-komt.md)). Daarna volgen de vijf reparaties aan `chat()`, elk met een test die eerst rood is.
