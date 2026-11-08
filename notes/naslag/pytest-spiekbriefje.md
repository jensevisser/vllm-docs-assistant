# pytest — spiekbriefje

Tests schrijven en draaien. De uitleg staat in [`../code/tests-llm_client-a.md`](../code/tests-llm_client-a.md).

**Inhoud**
- [Namen: wat pytest vindt](#namen-wat-pytest-vindt)
- [Draaien](#draaien)
- [Controleren met assert](#controleren-met-assert)
- [Een nep-server voor httpx](#een-nep-server-voor-httpx)
- [src niet gevonden](#src-niet-gevonden)

## Namen: wat pytest vindt

| pytest zoekt | Regel |
|---|---|
| mappen | standaard de hele projectmap; wij zetten tests in `tests/` |
| bestanden | naam begint met `test_` (of eindigt op `_test.py`) |
| functies | naam begint met `test_` |

Een functie zonder `test_` wordt niet gedraaid: handig voor hulpfuncties.

## Draaien

```bash
uv run pytest                 # alles
uv run pytest -v              # met de naam van elke test
uv run pytest -x              # stop bij de eerste fout
uv run pytest -k chatresult   # alleen tests met dit stuk in de naam
uv run pytest tests/test_llm_client.py::test_geldig_antwoord_wordt_chatresult   # precies één
uv run pytest -q              # korte uitvoer
```

Uitslag per test: `.` = passed, `F` = failed, `E` = fout buiten de test zelf (bijv. bij het inlezen).

## Controleren met assert

```python
assert 2 + 2 == 4       # waar: niets gebeurt
assert 2 + 2 == 5       # AssertionError → test faalt
```

`assert` is gewoon Python; pytest toont erbij welke waarden het waren:

```
E       AssertionError: assert 'hallo' == 'hallo wereld'
E         - hallo wereld        ← verwacht
E         + hallo               ← werkelijk
```

Eén controle per regel, niet alles in één `assert ... and ...`: dan zie je meteen welke faalt.
Leg alleen vast wat vastligt. Een duur is niet vast: `assert result.seconds >= 0.0`, geen vaste waarde.

## Een nep-server voor httpx

```python
def nep_ollama(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json=ANTWOORD_OK)      # ook: 404, kapotte body, ...

client = httpx.Client(
    transport=httpx.MockTransport(nep_ollama),        # functie doorgeven, niet aanroepen
    base_url="http://nep-ollama",                     # nodig: chat() post naar "/api/chat"
)
```

Geen netwerk, geen Ollama, geen GPU; een test draait in honderdsten van seconden.
In de nep-server is het verzoek te lezen: `request.method`, `request.url`, `request.content` (bytes).
Gebruik een **echt gemeten** antwoord als nep-antwoord; verzin er geen.
*Zie: `tests/test_llm_client.py`.*

## src niet gevonden

```
E   ModuleNotFoundError: No module named 'src'
```

pytest laadt het testbestand vanuit `tests/`, dus de projectmap zit niet in de zoeklijst van Python. Oplossing in `pyproject.toml`:

```toml
[tool.pytest.ini_options]
pythonpath = ["."]
```

Bij een script in `src/` is de oplossing anders: `uv run python -m src.run_baseline`, niet `python src/run_baseline.py`.
