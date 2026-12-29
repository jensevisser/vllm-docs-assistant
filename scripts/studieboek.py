"""Bundelt alle studiestof tot één PDF met inhoudsopgave en bladwijzers.

Bedoeld om elders te lezen: op een tablet of telefoon is één bestand met een
klikbare inhoudsopgave en een bladwijzer-zijbalk werkbaar, 22 losse PDF's niet.

Draaien:

    uv run --no-project --with markdown-it-py --with pygments scripts/studieboek.py

Resultaat: pdf/studieboek.pdf
"""

import argparse
import html as html_mod
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

from md_naar_pdf import (
    SJABLOON,
    WORTEL,
    bouw_css,
    html_naar_pdf,
    maak_parser,
    markeer_code,
    verklein,
    vind_chrome,
)

TITEL = "vllm-docs-assistant — studieboek"


def delen() -> list[tuple[str, list[Path]]]:
    """De stof in leesvolgorde. Lege of ontbrekende bestanden vallen af."""
    # In notes/code/ begint elke naam met de soort, bijv. bouwstap__2b-4-vangnet.md.
    uitleg = sorted((WORTEL / "notes/code").glob("*.md"))
    rondleidingen = [p for p in uitleg if p.name.startswith("rondleiding__")]
    bouwstappen = [p for p in uitleg if p.name.startswith("bouwstap__")]
    # De rest, dus ook een bestand zonder soort: zo valt er nooit stil iets weg.
    zijpaden = [p for p in uitleg if p not in rondleidingen + bouwstappen]
    rauw = [
        # Voorop, zodat je buiten de deur ziet waar je staat en wat de volgende stap is.
        ("Deel 0 — Waar we staan", [WORTEL / "VOORTGANG.md"]),
        ("Deel 1 — Lessen", sorted((WORTEL / "notes").glob("[0-9]*.md"))),
        ("Deel 2 — Rondleidingen door de code", rondleidingen),
        ("Deel 3 — Bouwstappen", bouwstappen),
        ("Deel 4 — Zijpaden", zijpaden),
        ("Deel 5 — Spiekbriefjes", sorted((WORTEL / "notes/naslag").glob("*.md"))),
        ("Deel 6 — Foutmodi", [WORTEL / "FAILURE_MODES.md"]),
        (
            "Deel 7 — De code zelf",
            [
                *sorted((WORTEL / "src").glob("*.py")),
                *sorted((WORTEL / "tests").glob("*.py")),
                *sorted((WORTEL / "notes/code/voorbeelden").glob("*.py")),
            ],
        ),
        # Achteraan: naslag over de werkwijze, niet om te studeren.
        (
            "Deel 8 — Afspraken en overzicht",
            [WORTEL / "CLAUDE.md", WORTEL / "README.md"],
        ),
    ]
    return [
        (naam, [p for p in paden if p.is_file() and p.stat().st_size > 0])
        for naam, paden in rauw
    ]


def anker(pad: Path) -> str:
    return pad.relative_to(WORTEL).as_posix().replace("/", "-").replace(".", "-")


def kop_uit(pad: Path) -> str:
    """De eerste # -regel van een Markdown-bestand; anders de bestandsnaam."""
    if pad.suffix == ".md":
        for regel in pad.read_text(encoding="utf-8").splitlines():
            if regel.startswith("# "):
                return regel[2:].strip()
    return pad.relative_to(WORTEL).as_posix()


def hoofdstuk(pad: Path, md) -> str:
    bron = pad.relative_to(WORTEL).as_posix()
    if pad.suffix == ".md":
        inhoud = md.render(pad.read_text(encoding="utf-8"), {"bron": pad})
    else:
        gekleurd = markeer_code(pad.read_text(encoding="utf-8"), pad.suffix.lstrip("."))
        inhoud = f"<h1>{html_mod.escape(bron)}</h1>{gekleurd}"
    # Korte voorbeeldbestanden laten doorlopen in plaats van elk een eigen pagina.
    klein = " klein" if pad.suffix == ".py" and pad.stat().st_size < 2000 else ""
    return (
        f'<section class="hoofdstuk{klein}" id="{anker(pad)}">'
        f'<div class="bronregel"><span>{bron}</span></div>{inhoud}</section>'
    )


def omslag_en_inhoud(alles: list[tuple[str, list[Path]]], commit: str) -> str:
    regels = [
        '<section class="omslag">',
        f"<h1>{TITEL}</h1>",
        f'<p class="onder">Lessen, rondleidingen, spiekbriefjes en code uit de repo.<br>'
        f"Samengesteld op {date.today().isoformat()} · commit {commit}</p></section>",
        '<section class="inhoud"><h1>Inhoud</h1>',
    ]
    for naam, paden in alles:
        regels.append(f"<h2>{html_mod.escape(naam)}</h2><ol>")
        for pad in paden:
            regels.append(
                f'<li><a href="#{anker(pad)}">{html_mod.escape(kop_uit(pad))}</a></li>'
            )
        regels.append("</ol>")
    regels.append("</section>")
    return "".join(regels)


def main() -> int:
    p = argparse.ArgumentParser(
        description="Alle studiestof in één PDF met bladwijzers."
    )
    p.add_argument(
        "--uit",
        default="pdf/studieboek.pdf",
        help="pad van de PDF, relatief aan de repo",
    )
    args = p.parse_args()

    chrome = vind_chrome()
    if chrome is None:
        print("Geen Chrome/Chromium gevonden om mee te printen.", file=sys.stderr)
        return 1

    alles = delen()
    bestanden = [pad for _, paden in alles for pad in paden]
    if not bestanden:
        print("Geen studiestof gevonden.", file=sys.stderr)
        return 1

    commit = (
        subprocess.run(
            ["git", "-C", str(WORTEL), "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
        ).stdout.strip()
        or "onbekend"
    )

    # Ankers vooraf, zodat links tussen lessen binnen de PDF blijven springen.
    md = maak_parser(ankers={pad.resolve(): anker(pad) for pad in bestanden})

    stukken = [omslag_en_inhoud(alles, commit)]
    for naam, paden in alles:
        stukken.append(
            f'<section class="deel"><h1>{html_mod.escape(naam)}</h1></section>'
        )
        stukken += [hoofdstuk(pad, md) for pad in paden]

    html = SJABLOON.format(
        basis=f'<base href="{WORTEL.as_uri()}/">',
        titel=TITEL,
        css=bouw_css(),
        inhoud="".join(stukken),
    )

    pdf_pad = WORTEL / args.uit
    with tempfile.TemporaryDirectory(prefix="studieboek-") as map_naam:
        html_naar_pdf(html, pdf_pad, chrome, Path(map_naam), "studieboek", outline=True)

    bespaard = verklein(pdf_pad)
    erbij = f", {bespaard // 1024} kB kleiner door qpdf" if bespaard > 0 else ""
    print(
        f"{len(bestanden)} hoofdstukken in {len(alles)} delen  ->  {args.uit}  "
        f"({pdf_pad.stat().st_size // 1024} kB{erbij})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
