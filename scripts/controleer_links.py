"""Controleer de verwijzingen in de studiestof: kapotte links en kale verwijzingen.

Een verwijzing naar een andere les, een deel van de rondleiding, een bestand,
een foutmodus of CLAUDE.md hoort een klikbare link te zijn (CLAUDE.md §3).
Dit script zoekt twee soorten fouten:

- kapot: een link naar een bestand of sectie die niet bestaat;
- kaal:  een verwijzing zonder link, zoals "les 02c, stap 4" of `raise_demo.py`.

Niet als kaal geteld: een verwijzing naar het bestand zelf, naar een les die nog
niet bestaat, in een kop, of een herhaling in dezelfde alinea (of hetzelfde
lijstpunt, dezelfde tabelrij) van iets dat daar al gelinkt is.

Draaien (alleen de standaardbibliotheek):

    uv run --no-project python scripts/controleer_links.py

Exitcode 1 als er iets gevonden is, anders 0.
"""

import re
import sys
from pathlib import Path

WORTEL = Path(__file__).resolve().parent.parent
LINK = re.compile(r"\[([^\]]*)\]\(([^)\s]*)\)")
CODEBLOK = re.compile(r"^\s*```")
NIEUW_STUK = re.compile(r"^\s*(\||[-*] |\d+\. )")  # tabelrij of lijstpunt
VERWIJZING = {
    "les": re.compile(r"\b[Ll]es(?:sen)? (0\d[a-z]?)\b"),
    "deel": re.compile(r"\bdeel ([A-D])\b"),
    "bestand": re.compile(r"`([^`\s]+\.(?:md|py))(?::\d+)?`"),
    "foutmodus": re.compile(r"\b(FM-\d{3})\b"),
    "claude": re.compile(r"\b(CLAUDE\.md) §"),
}


def studiestof() -> list[Path]:
    notes = sorted(WORTEL.glob("notes/**/*.md"))
    return notes + [WORTEL / "FAILURE_MODES.md", WORTEL / "README.md"]


def regels_buiten_code(pad: Path) -> list[tuple[int, str]]:
    uit, in_code = [], False
    for nr, regel in enumerate(pad.read_text(encoding="utf-8").splitlines(), 1):
        if CODEBLOK.match(regel):
            in_code = not in_code
        elif not in_code:
            uit.append((nr, regel))
    return uit


def slug(kop: str) -> str:
    """Het anker dat GitHub en VSCodium bij een kop maken."""
    tekst = LINK.sub(r"\1", kop.lstrip("#").strip()).lower()
    return re.sub(r"[^\w\- ]", "", tekst).replace(" ", "-")


def koppen(pad: Path) -> list[tuple[str, str]]:
    """(kop, anker) voor elke kop in een Markdown-bestand."""
    return [(r, slug(r)) for _, r in regels_buiten_code(pad) if r.startswith("#")]


def doel_van(soort: str, waarde: str, bron: Path) -> Path | None:
    """Het bestand waar een kale verwijzing naar wijst; None als het niet bestaat."""
    if soort == "les":
        treffers = sorted(WORTEL.glob(f"notes/{waarde}-*.md"))
        return treffers[0] if treffers else None
    if soort == "deel":
        return WORTEL / f"notes/code/rondleiding__llm_client-{waarde.lower()}.md"
    if soort == "foutmodus":
        return WORTEL / "FAILURE_MODES.md"
    if soort == "claude":
        return WORTEL / "CLAUDE.md"
    for basis in (bron.parent, WORTEL, WORTEL / "notes/code/voorbeelden"):
        if (basis / waarde).is_file():
            return (basis / waarde).resolve()
    return None


def controleer(pad: Path) -> tuple[list[str], list[str]]:
    kapot: list[str] = []
    kaal: list[str] = []
    gelinkt: set[Path] = set()
    for nr, regel in regels_buiten_code(pad):
        if not regel.strip() or NIEUW_STUK.match(regel):
            gelinkt = set()
        plek = f"{pad.relative_to(WORTEL)}:{nr}"
        for _, href in LINK.findall(regel):
            if href.startswith(("http://", "https://", "mailto:")):
                continue
            bestand, _, anker = href.partition("#")
            doel = (pad.parent / bestand).resolve() if bestand else pad.resolve()
            if not doel.exists():
                kapot.append(f"{plek}  bestand bestaat niet: {href}")
            elif (
                anker
                and doel.suffix == ".md"
                and anker not in {a for _, a in koppen(doel)}
            ):
                kapot.append(f"{plek}  sectie bestaat niet: {href}")
            gelinkt.add(doel)
        if regel.startswith("#"):
            continue
        rest = LINK.sub("", regel)
        for soort, patroon in VERWIJZING.items():
            for m in patroon.finditer(rest):
                doel = doel_van(soort, m.group(1), pad)
                if doel is None:
                    continue
                doel = doel.resolve()
                if doel != pad.resolve() and doel not in gelinkt:
                    kaal.append(f"{plek}  {m.group(0)}")
    return kapot, kaal


def main() -> int:
    kapot: list[str] = []
    kaal: list[str] = []
    for pad in studiestof():
        k, b = controleer(pad)
        kapot += k
        kaal += b
    for titel, lijst in (("Kapotte links", kapot), ("Kale verwijzingen", kaal)):
        print(f"{titel}: {len(lijst)}")
        for regel in lijst:
            print(f"  {regel}")
    return 1 if kapot or kaal else 0


if __name__ == "__main__":
    sys.exit(main())
