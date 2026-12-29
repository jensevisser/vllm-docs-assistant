# Zijpaden

**Kernregel: wat nu niet nodig is voor de hoofdroute, komt hier te staan, met één regel per punt. Bij de afronding van een sprint lopen we de lijst langs.**

Afspraak: [CLAUDE.md §0](../CLAUDE.md#0-flow). Een punt dat het lezen echt blokkeert, is geen zijpad; dat pakken we meteen aan.

## Studieboek (PDF)

- Een sectielink springt naar het begin van de les, niet naar de sectie.
- Vijf links wijzen naar iets buiten het boek (de map `scripts/`, de map `voorbeelden/`, het lege [`src/__init__.py`](../src/__init__.py)) en werken daar niet.
- Het boek wordt alleen vanzelf bijgewerkt als Claude een bestand via Write of Edit wijzigt. Niet na een wijziging in VSCodium of via een script; dan met de hand bouwen (commando bovenin [`scripts/studieboek.py`](../scripts/studieboek.py)).
- De inhoudsopgave toont backticks letterlijk (bijv. `` `kop_uit()` ``).
- [FM-002](../FAILURE_MODES.md): waar de eerdere meting (86%) precies op aangreep, is niet teruggevonden.

## Gereedschap

- Is de uitsluiting van `notes/` in ruff ook geldig bij format-on-save in VSCodium? Nog niet gecontroleerd. Controle: open [`formatteren.py`](code/voorbeelden/formatteren.py), druk op Ctrl+S en kijk met `git status` of het bestand veranderd is.

## Code

- Pydantic om het antwoord van de backend in één keer te keuren, in plaats van een `isinstance` per veld. Overwegen bij bouwstap 6, als een tweede route hetzelfde `ChatResult` vult. Aanleiding: [bouwstap 2b, deel 3, sectie 6](code/bouwstap__2b-3-antwoord-keuren.md#6-wat-deze-controle-bewust-niet-doet).

## Stof

- Een eigen spiekbriefje voor regex, pas als we regex zelf gebruiken (waarschijnlijk bij chunken of documentverwerking). Wat de tests nodig hebben, staat op het [pytest-spiekbriefje](naslag/pytest-spiekbriefje.md#testen-dat-er-een-fout-komt-pytestraises).
