# Zijpad: `socat`, meten aan een verbinding

**Kernregel: `socat` knoopt twee uiteinden aan elkaar en geeft door wat er langskomt. Daarmee kun je zelf de client spelen, zelf de server spelen, of ertussen gaan zitten en meeluisteren.**

## 1. Inleiding

**Waar dit vandaan komt:** uit [bouwstap 2b, deel 4, sectie 8](bouwstap__2b-4-vangnet.md#8-zelf-proberen). Daar liet je met `socat` een verbinding wegvallen. Hier kijken we wat dat ding nog meer kan. Je hebt dit niet nodig voor de volgende bouwstap.

**Wat je al weet:**
- wat een server, een client en een poortnummer zijn: les [02a, stap 1](../02a-vraag-en-antwoord-over-http.md#stap-1--server-en-client);
- hoe een HTTP-verzoek en een antwoord eruitzien: les [02a, stap 2](../02a-vraag-en-antwoord-over-http.md#stap-2--het-verzoek) en [stap 3](../02a-vraag-en-antwoord-over-http.md#stap-3--het-antwoord);
- de vijf faalschakels van `chat()`: les [02c, stap 2](../02c-wat-er-mis-kan-gaan.md#stap-2--de-foutketen-vijf-schakels);
- wat een nep-server is, en wat hij niet bewijst: les [02e](../02e-de-nep-server.md#stap-6--wat-een-nep-server-níet-bewijst).

**Na dit zijpad kun je:**
- met de hand een HTTP-verzoek naar Ollama sturen, zonder httpx;
- zelf de server spelen en elke faalschakel van `chat()` oproepen;
- meeluisteren tussen `chat()` en de echte Ollama;
- zeggen wie er bij een server kan, door te kijken op welk adres hij luistert.

**Nieuwe begrippen (4):** uiteinde · TCP-verbinding · tap · luisteradres.

## 2. Het probleem

`chat()` geeft een antwoord of een fout. Wat er onderweg over de lijn ging, zie je niet. Je ziet wat httpx ervan maakte.

Meestal is dat genoeg. Maar soms zegt de ene kant "ik heb het goed verstuurd" en de andere "ik kreeg onzin". Dan wil je niet aan een van de twee vragen wie er gelijk heeft. Dan wil je meten, op de lijn zelf.

Onze tests helpen daar niet bij. De nep-server zit ín httpx, op de plek van het transport. Er gaat dan geen byte over een lijn.

## 3. Het idee in het kort

`socat` krijgt altijd twee **uiteinden** mee. Wat er bij het ene binnenkomt, gaat er bij het andere uit, en andersom. Meer doet hij niet.

```
socat   <uiteinde 1>   <uiteinde 2>
```

Een uiteinde kan van alles zijn. Hier gebruiken we er drie:

| Uiteinde | Wat het is |
|---|---|
| `-` | je terminal: wat jij typt gaat erin, wat binnenkomt zie je |
| `TCP:localhost:11434` | zelf bellen naar die poort |
| `TCP-LISTEN:18080` | op die poort wachten tot er iemand belt |

De truc zit in de combinatie. Terminal en bellen: dan ben jij de client. Terminal en wachten: dan ben jij de server. Wachten en bellen: dan zit je ertussen.

## 4. Hoe het werkt, stap voor stap

In elk `TCP-LISTEN` hieronder staan ook `bind=127.0.0.1` en `reuseaddr`. Het eerste komt in stap 5. Het tweede zorgt dat je hem na het stoppen meteen opnieuw kunt starten.

### Stap 1 — Een lijn met twee kanten

Eerst zonder HTTP, zonder Python en zonder Ollama. Twee terminals. Terminal 1 wacht:

```bash
socat - TCP-LISTEN:18080,bind=127.0.0.1,reuseaddr
```

Terminal 2 belt:

```bash
socat - TCP:localhost:18080
```

Typ iets in terminal 2 en druk op Enter: het verschijnt in terminal 1. Typ iets terug, en het staat in terminal 2. Met Ctrl+C in een van de twee is het gesprek voorbij, aan beide kanten.

Dit is een **TCP-verbinding**: een lijn tussen twee programma's waar bytes doorheen gaan, in beide richtingen, in de goede volgorde. De ene kant wachtte, de andere belde. Daarna is er geen verschil meer: beide mogen praten.

De lijn weet niet wát erover gaat. Tekst, JSON, een plaatje: het zijn allemaal bytes.

### Stap 2 — Zelf de client spelen

HTTP is niets anders dan een afspraak over wat je op zo'n lijn zegt. Dus dat kun je ook zelf typen. We vragen de echte Ollama om zijn versie:

```bash
printf 'GET /api/version HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n' | socat - TCP:localhost:11434
```

Dit komt terug (echt gedraaid):

```
HTTP/1.1 200 OK
Content-Type: application/json; charset=utf-8
Date: Sun, 27 Dec 2026 14:07:54 GMT
Content-Length: 21
Connection: close

{"version":"0.40.26"}
```

Geen httpx, geen `curl`. `\r\n` is hoe HTTP een regel afsluit, en de lege regel zegt: dit was het verzoek. `Connection: close` vraagt Ollama om daarna op te hangen.

Ollama kan niet zien dat jij het was. Voor de server is een client alleen een reeks bytes die klopt. Klopt die niet, dan zegt hij dat. Op `hallo?` antwoordt hij `400 Bad Request`.

### Stap 3 — Zelf de server spelen

Nu de andere kant. Terminal 1 wacht, met één antwoord klaar:

```bash
printf 'HTTP/1.1 200 OK\r\n\r\n{"message":{"content":"hallo van mij"}}' | socat - TCP-LISTEN:18080,bind=127.0.0.1,reuseaddr
```

Terminal 2 stelt een vraag, met `chat()`:

```bash
uv run python -c "
from src.llm_client import chat
print(chat('qwen3.5:4b', [{'role': 'user', 'content': 'hoi'}], base_url='http://localhost:18080', timeout=3))
"
```

En `chat()` trapt erin (echt gedraaid):

```
ChatResult(content='hallo van mij', done_reason=None, tokens_in=None, tokens_out=None, seconds=0.002737378999881912, raw={'message': {'content': 'hallo van mij'}})
```

In terminal 1 staat intussen het verzoek dat `chat()` stuurde, met alle headers en de JSON. Een stub en een spion ineen, met de woorden uit [les 02e, stap 4](../02e-de-nep-server.md#stap-4--stub-of-spion-antwoorden-of-ook-meekijken).

Het verschil met de tests: hier is er wél een echte lijn. Het transport van httpx doet gewoon zijn werk.

Verander je het antwoord, dan loop je zo de hele foutketen langs. `socat` stopt na één gesprek, dus start hem per proef opnieuw. Terminal 2 blijft elke keer hetzelfde. Alle uitvoer is echt gedraaid; je ziet de laatste regel:

| Schakel | Terminal 1 | Wat `chat()` ervan maakt |
|---|---|---|
| 1 verbinding | niets starten | `LLMError: Geen verbinding met Ollama op http://localhost:18080; draait de server?` |
| 2 timeout | `socat -u TCP-LISTEN:18080,bind=127.0.0.1,reuseaddr STDOUT` | `LLMError: Timeout na 3 s (koude start? model te groot?)` |
| 3 status | `printf 'HTTP/1.1 500 Internal Server Error\r\n\r\nmodel stuk'` | `LLMError: HTTP 500: model stuk` |
| 4 geen JSON | `printf 'HTTP/1.1 200 OK\r\n\r\nzomaar tekst'` | `LLMError: Antwoord is geen geldige JSON (stream per ongeluk aan?)` |
| 5 inhoud | `printf 'HTTP/1.1 200 OK\r\n\r\n[]'` | `LLMError: Onverwacht antwoord, geen JSON-object: []` |

Achter de drie `printf`-regels hoort hetzelfde als hierboven: `| socat - TCP-LISTEN:18080,bind=127.0.0.1,reuseaddr`.

Bij schakel 2 staat `-u`: het verkeer gaat maar één kant op. `socat` toont het verzoek, maar kan niets terugsturen. Dus wacht `chat()` tot de timeout.

En het vangnet uit deel 4? Beloof 999 bytes, stuur er 10 en hang op:

```bash
printf 'HTTP/1.1 200 OK\r\nContent-Length: 999\r\n\r\n{"message"' | socat - TCP-LISTEN:18080,bind=127.0.0.1,reuseaddr
```

```
src.llm_client.LLMError: Verzoek aan Ollama mislukt (RemoteProtocolError: peer closed connection without sending complete message body (received 10 bytes, expected 999))
```

httpx telt dus na of alles binnen is.

### Stap 4 — Ertussen zitten

Nu twee keer TCP: aan de ene kant wachten, aan de andere kant bellen. Dit is een **tap**: je zit in de lijn en ziet alles langskomen.

```
chat()  ──►  socat op 18080  ──►  Ollama op 11434
        ◄──                  ◄──
```

Terminal 1:

```bash
socat -v TCP-LISTEN:18080,bind=127.0.0.1,reuseaddr,fork TCP:localhost:11434
```

`-v` toont wat er langskomt. `fork` zorgt dat hij na het eerste gesprek blijft wachten op het volgende.

Terminal 2 is hetzelfde als in stap 3, maar zonder `timeout=3`. Nu antwoordt er een echt model, en dat moet misschien eerst laden. In terminal 1 zie je dan (echt gedraaid, headers en antwoord ingekort):

```
> 2026/12/27 15:01:57.867556  length=314 from=0 to=313
POST /api/chat HTTP/1.1\r
...
{"model":"qwen3.5:4b","messages":[{"role":"user","content":"hoi"}],"stream":false,"think":false,"options":{}}
< 2026/12/27 15:02:00.974188  length=483 from=0 to=482
HTTP/1.1 200 OK\r
...
```

`>` is het verzoek, `<` het antwoord. Voor `chat()` is er niets veranderd, behalve het nummer in `base_url`.

Kijk ook eens naar de tijden. Voor deze ene vraag zijn er drie klokken:

| Klok | Tijd |
|---|---|
| Ollama zelf (`total_duration`) | 3,106 s |
| `socat`, tussen `>` en `<` | 3,107 s |
| `chat()` (`seconds`) | 3,111 s |

Ze meten elk een iets groter stuk: eerst alleen Ollama, dan de lijn erbij, dan ook httpx. Daarom loopt het op. Zit er ooit een groot gat tussen twee klokken, dan weet je in welk stuk je moet zoeken.

### Stap 5 — Wie mag er bellen: het luisteradres

Je PC heeft meer dan één adres. `127.0.0.1` is de PC zelf; daar komt niemand van buiten op. Daarnaast heeft hij een adres in je netwerk, waar andere apparaten hem op vinden.

Een server kiest op welk adres hij wacht. Dat is zijn **luisteradres**. Bij `socat` stel je het in met `bind=`. Laat je dat weg, dan luistert hij op allemaal. Dat schrijf je als `0.0.0.0`.

Ik zette er twee naast elkaar, zonder en met `bind`. Zo zie je wat er luistert:

```bash
ss -ltn
```

```
LISTEN 0      5            0.0.0.0:18141      0.0.0.0:*
LISTEN 0      5          127.0.0.1:18142      0.0.0.0:*
```

Daarna belde ik ze allebei op het netwerkadres van de PC:

```
zonder bind:  {"version":"0.40.26"}
met bind:     curl: (7) Failed to connect to <jouw-adres>:18142 after 0 ms: Could not connect to server
```

Dezelfde PC, en toch een geweigerde verbinding. Op dát adres luistert er niemand.

**Bij Ollama kies je dit met `OLLAMA_HOST`.** Staat die op `0.0.0.0`, dan zie je in `ss -ltn` `*:11434`. Dat is ook "alle adressen". Ollama vraagt niet om een wachtwoord, dus wie erbij kan, kan hem gebruiken.

Of andere apparaten er echt bij kunnen, hangt nog af van je firewall. Met `firewalld` kijk je zo: `sudo firewall-cmd --list-all`. Staat 11434 daar niet bij `ports`, dan houdt de firewall hem normaal gesproken tegen.

## 5. Knoppen en keuzes

| Knop | Wat hij doet |
|---|---|
| `-u` | één richting: van uiteinde 1 naar uiteinde 2 |
| `-v` | toon wat er langskomt, als tekst |
| `-x` | hetzelfde, maar als hexadecimale bytes |
| `-d -d` | toon wat `socat` zelf doet: wie belt, wie ophangt |
| `reuseaddr` | na het stoppen meteen opnieuw starten op dezelfde poort |
| `fork` | na een gesprek blijven wachten op het volgende |
| `bind=127.0.0.1` | alleen luisteren op de eigen PC |

**Wanneer pak je wat?** Wil je weten wat `chat()` verstuurt, dan is de spion in de tests het handigst: die draait elke keer mee. `socat` pak je als je twijfelt of wat je dénkt te sturen ook echt over de lijn gaat, of als een programma niet van jou is.

Er bestaat ook zwaarder gereedschap, zoals Wireshark. Dat luistert mee op de netwerkkaart, zonder ertussen te zitten. Voor één gesprek op je eigen PC is dat veel gereedschap.

**Wat een engineer doet:** altijd `bind=127.0.0.1` erbij, tenzij er echt iemand van buiten bij moet.

## 6. Waar het misgaat

| Symptoom | Oorzaak |
|---|---|
| `E bind(...): Address already in use` | er luistert al iets op die poort, vaak je vorige `socat` in een andere terminal |
| De eerste vraag lukt, de tweede geeft `Geen verbinding` | `fork` vergeten: `socat` stopte na het eerste gesprek |
| `chat()` hangt twee minuten | `-u`, dus niemand antwoordt, en de standaard-timeout is 120 s |
| `-v` met `> bestand` geeft een leeg bestand | `-v` schrijft naar het foutkanaal; gebruik `2> bestand` |
| Je ziet alleen onleesbare tekens | het is `https`: de inhoud is versleuteld (niet gedraaid) |

**Uitgewerkt: `fork` vergeten.** Twee keer dezelfde vraag via een tap zonder `fork` (echt gedraaid):

```
{"version":"0.40.26"}
curl: (7) Failed to connect to localhost:18122 after 0 ms: Could not connect to server
```

Het lijkt of Ollama na één vraag omvalt. Maar Ollama draait gewoon door. Je meetgereedschap was weg.

**En let op wat je opvangt.** Een tap ziet alles, ook wachtwoorden en API-sleutels. Bij onze lokale Ollama zijn die er niet. Later misschien wel; plak zo'n opname dan niet zomaar ergens in.

## 7. Zelf proberen

Begin met stap 1, de twee terminals die met elkaar praten. Doe daarna stap 4, de tap, want daar zie je je eigen `chat()` aan het werk.

**Speelopdracht** (optioneel): laat de tap uit stap 4 aan staan en geef `chat()` in terminal 2 een derde argument mee, `{'temperature': 0}`. Let in terminal 1 op het eind van het verzoek.

## 8. Analogie

`socat` past op drie dingen die je van de werkbank kent.

| Rol | Op de werkbank |
|---|---|
| zelf de client spelen (stap 2) | met de hand een commando naar een instrument sturen |
| zelf de server spelen (stap 3) | een simulator die zich als het instrument gedraagt |
| ertussen zitten (stap 4) | een breakout-box in een seriële kabel |

**Waar de vergelijking ophoudt:** een breakout-box laat de kabel heel; je meet mee op dezelfde draad. `socat` neemt het gesprek zelf aan en belt zelf door. Het zijn dus twee verbindingen. Met `-d -d` zie je dat (ingekort):

```
accepting connection from AF=2 127.0.0.1:60042 on AF=2 127.0.0.1:18124
opening connection to 127.0.0.1:11434
```

Dat merk je als Ollama uit staat. Zonder tap krijg je dan `Geen verbinding met Ollama`, schakel 1. Met de tap ertussen lukt het bellen wél, want `socat` neemt op. Pas daarna merkt hij dat er achter hem niemand is, en hangt op (echt gedraaid):

```
src.llm_client.LLMError: Verzoek aan Ollama mislukt (RemoteProtocolError: Server disconnected without sending a response.)
```

Je meetgereedschap heeft dan de fout veranderd die je wilde meten. Vergelijk het met een meter die het circuit belast.

## 9. Samenvatting

**Kern:** `socat` verbindt twee uiteinden en geeft de bytes door. Met de terminal aan één kant speel je zelf client of server. Met twee keer TCP zit je ertussen en luister je mee.

**Begrippen:**
- **uiteinde**: een van de twee kanten van `socat`: je terminal, een poort waar je naartoe belt, of een poort waarop je wacht.
- **TCP-verbinding**: een lijn tussen twee programma's waar bytes in beide richtingen door gaan. HTTP is een afspraak over wat je op die lijn zegt.
- **tap**: een programma in de lijn dat alles doorgeeft en laat zien.
- **luisteradres**: het adres waarop een server wacht. `127.0.0.1` is alleen je eigen PC, `0.0.0.0` is elk adres.

**Knoppen:** `-u` één richting · `-v` meekijken · `fork` blijven wachten · `bind=` wie erbij kan · `reuseaddr` meteen opnieuw.

**Foutmodi:** `fork` vergeten, dus na één vraag weg · poort bezet · `bind` vergeten, dus open voor je netwerk · een tap die de fout verandert die je meet.

## 10. Waar je dit terugziet

In het project bouwen we hier niets mee. Het is gereedschap. Het luisteradres komt wel terug: in Sprint 2 bij vLLM en Docker, en in Project 3 als onze eigen service aanvragen van buiten krijgt.
