"""Zet de Markdown-bestanden van deze repo om naar losse PDF's in pdf/.

De originelen blijven staan; pdf/ spiegelt de mappenstructuur, dus
notes/code/rondleiding__llm_client-a.md wordt pdf/notes/code/rondleiding__llm_client-a.pdf.

Draaien (haalt markdown-it-py en pygments los van de projectomgeving op):

    uv run --no-project --with markdown-it-py --with pygments scripts/md_naar_pdf.py

Eén of een paar bestanden:

    uv run --no-project --with markdown-it-py --with pygments scripts/md_naar_pdf.py notes/00-het-grote-plaatje.md

Opruimen wat van een verdwenen of hernoemd .md-bestand is overgebleven:

    uv run --no-project --with markdown-it-py --with pygments scripts/md_naar_pdf.py --schoon

Voor één gebundelde PDF om elders te studeren: zie scripts/studieboek.py.
Dit bestand levert ook de gereedschappen die dat script gebruikt.

Let op: de hook (scripts/pdf_hook.sh) bouwt alleen het studieboek. Losse PDF's
maak je met de hand, bijvoorbeeld om één spiekbriefje te printen; in een losse
PDF wijzen verwijzingen naar andere lessen naar buurbestanden, dus los van de
map werken ze niet. Daarom is --schoon er nog: na een handmatige volledige run
kunnen er PDF's achterblijven van bestanden die je hebt hernoemd of verwijderd.
"""

import argparse
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

from markdown_it import MarkdownIt
from pygments import highlight as pyg_highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound

WORTEL = Path(__file__).resolve().parent.parent
NEGEER = {
    ".git",
    ".venv",
    ".pytest_cache",
    "__pycache__",
    ".ruff_cache",
    ".mypy_cache",
    "node_modules",
    "pdf",
}
CHROMES = ("google-chrome-stable", "chromium", "google-chrome", "brave")

SJABLOON = """<!doctype html>
<html lang="nl"><head><meta charset="utf-8">{basis}<title>{titel}</title>
<style>
{css}
</style></head>
<body>
{inhoud}
</body></html>
"""


def markeer_code(code: str, lang: str, attrs: str = "") -> str:
    """Kleurt een codeblok met pygments; lege string = markdown-it doet het zelf."""
    if not lang:
        return ""
    try:
        lexer = get_lexer_by_name(lang)
    except ClassNotFound:
        return ""
    kern = pyg_highlight(code, lexer, HtmlFormatter(nowrap=True))
    # Begint met <pre, dus markdown-it gebruikt dit blok ongewijzigd.
    return f'<pre class="highlight"><code>{kern}</code></pre>'


def maak_parser(ankers: dict[Path, str] | None = None) -> MarkdownIt:
    """ankers = {bronbestand: anker-id}; dan worden links naar .md- en .py-bestanden
    in het boek interne sprongen binnen één gebundelde PDF. Zonder ankers wijzen
    .md-links naar het losse .pdf."""

    def link_open(self, tokens, idx, options, env) -> str:
        href = tokens[idx].attrGet("href") or ""
        if not href.startswith(("http://", "https://", "mailto:", "#")):
            pad, hekje, anker = href.partition("#")
            doel = None
            if ankers is not None and (bron := env.get("bron")):
                doel = ankers.get((Path(bron).parent / pad).resolve())
            if doel:
                tokens[idx].attrSet("href", f"#{doel}")
            elif pad.endswith(".md"):
                tokens[idx].attrSet("href", f"{pad[:-3]}.pdf{hekje}{anker}")
        return self.renderToken(tokens, idx, options, env)

    md = MarkdownIt("commonmark", {"highlight": markeer_code})
    md.enable(["table", "strikethrough"])
    md.add_render_rule("link_open", link_open)
    return md


def bouw_css() -> str:
    return "\n".join(
        [
            HtmlFormatter(style="friendly").get_style_defs("pre.highlight"),
            (Path(__file__).parent / "pdf-stijl.css").read_text(encoding="utf-8"),
        ]
    )


def vind_chrome() -> str | None:
    return next((c for c in CHROMES if shutil.which(c)), None)


def html_naar_pdf(
    html: str, pdf_pad: Path, chrome: str, tmp: Path, naam: str, outline: bool = False
) -> None:
    """Print een HTML-string naar PDF met headless Chrome."""
    tijdelijk = tmp / f"{naam}.html"
    tijdelijk.write_text(html, encoding="utf-8")
    pdf_pad.parent.mkdir(parents=True, exist_ok=True)
    vlaggen = [
        chrome,
        "--headless",
        "--disable-gpu",
        f"--user-data-dir={tmp / 'chrome-profiel'}",
        "--no-pdf-header-footer",
        "--virtual-time-budget=5000",
    ]
    if outline:
        vlaggen.append("--generate-pdf-document-outline")
    vlaggen += [f"--print-to-pdf={pdf_pad}", tijdelijk.as_uri()]
    subprocess.run(vlaggen, check=True, capture_output=True)


def verklein(pdf_pad: Path) -> int:
    """Pakt de PDF opnieuw in met qpdf en geeft terug hoeveel bytes dat scheelde.

    Verliesvrij: alleen de verpakking verandert (objectstromen en flate-niveau 9),
    niet de inhoud. Gemeten op het studieboek: 3,33 MB -> 1,48 MB in 0,5 s, met
    dezelfde tekst, 135 pagina's en 260 bladwijzers. Zonder qpdf: overslaan.
    """
    if shutil.which("qpdf") is None:
        return 0
    voor = pdf_pad.stat().st_size
    tijdelijk = pdf_pad.with_suffix(".qpdf-tmp.pdf")
    klaar = subprocess.run(
        [
            "qpdf",
            "--object-streams=generate",
            "--compress-streams=y",
            "--recompress-flate",
            "--compression-level=9",
            str(pdf_pad),
            str(tijdelijk),
        ],
        capture_output=True,
    )
    # 0 = goed, 3 = goed met waarschuwingen; de rest laat het origineel staan.
    if klaar.returncode not in (0, 3) or not tijdelijk.is_file():
        tijdelijk.unlink(missing_ok=True)
        return 0
    tijdelijk.replace(pdf_pad)
    return voor - pdf_pad.stat().st_size


def zoek_markdown(paden: list[str]) -> list[Path]:
    """Losse paden, of alles in de repo. Buiten de repo kan niet: de uitvoermap
    spiegelt de mappenstructuur, dus elk bestand moet onder WORTEL liggen."""
    if paden:
        binnen = []
        for pad in (Path(p).resolve() for p in paden):
            if pad.is_relative_to(WORTEL):
                binnen.append(pad)
            else:
                print(f"  OVERGESLAGEN  {pad}: ligt buiten {WORTEL}", file=sys.stderr)
        return binnen
    return sorted(
        p for p in WORTEL.rglob("*.md") if not NEGEER & set(p.relative_to(WORTEL).parts)
    )


def ruim_op(uit: Path, bestanden: list[Path]) -> list[Path]:
    """Gooit PDF's weg waarvan het .md-bestand verdwenen of hernoemd is.

    Het studieboek blijft staan: dat heeft geen .md-tegenhanger.
    """
    verwacht = {uit / p.relative_to(WORTEL).with_suffix(".pdf") for p in bestanden}
    verwacht.add(uit / "studieboek.pdf")
    weg = [p for p in sorted(uit.rglob("*.pdf")) if p not in verwacht]
    for pdf in weg:
        pdf.unlink()
    # Mappen die daardoor leeg zijn, gaan mee; de diepste eerst.
    for map_ in sorted(uit.rglob("*"), key=lambda p: len(p.parts), reverse=True):
        if map_.is_dir() and not any(map_.iterdir()):
            map_.rmdir()
    return weg


def naar_pdf(
    md_pad: Path, pdf_pad: Path, md: MarkdownIt, css: str, chrome: str, tmp: Path
) -> None:
    bron = md_pad.relative_to(WORTEL).as_posix()
    kop = f'<div class="bronregel"><span>{bron}</span><span>omgezet {date.today().isoformat()}</span></div>'
    html = SJABLOON.format(
        # <base> zodat relatieve plaatjes vanuit de bronmap blijven werken.
        basis=f'<base href="{md_pad.parent.as_uri()}/">',
        titel=md_pad.stem,
        css=css,
        inhoud=kop + md.render(md_pad.read_text(encoding="utf-8"), {"bron": md_pad}),
    )
    html_naar_pdf(html, pdf_pad, chrome, tmp, md_pad.stem)


def main() -> int:
    p = argparse.ArgumentParser(
        description="Markdown naar losse PDF's, originelen blijven staan."
    )
    p.add_argument(
        "paden", nargs="*", help="losse .md-bestanden (leeg = alles in de repo)"
    )
    p.add_argument(
        "--uit", default="pdf", help="uitvoermap, relatief aan de repo (standaard: pdf)"
    )
    p.add_argument(
        "--schoon",
        action="store_true",
        help="verwijder PDF's zonder .md-bestand (alleen bij een volledige run)",
    )
    args = p.parse_args()

    if args.schoon and args.paden:
        print(
            "--schoon werkt alleen bij een volledige run, dus zonder losse bestanden.",
            file=sys.stderr,
        )
        return 1

    chrome = vind_chrome()
    if chrome is None:
        print(
            f"Geen browser gevonden om mee te printen; gezocht naar: {', '.join(CHROMES)}",
            file=sys.stderr,
        )
        return 1

    bestanden = zoek_markdown(args.paden)
    if not bestanden:
        print("Geen .md-bestanden gevonden.", file=sys.stderr)
        return 1

    css, md, uit = bouw_css(), maak_parser(), WORTEL / args.uit
    mislukt: list[str] = []

    with tempfile.TemporaryDirectory(prefix="md-naar-pdf-") as map_naam:
        tmp = Path(map_naam)
        for md_pad in bestanden:
            relatief = md_pad.relative_to(WORTEL)
            pdf_pad = uit / relatief.with_suffix(".pdf")
            try:
                naar_pdf(md_pad, pdf_pad, md, css, chrome, tmp)
            except (subprocess.CalledProcessError, OSError) as fout:
                mislukt.append(f"{relatief}: {fout}")
                print(f"  MISLUKT  {relatief}", file=sys.stderr)
            else:
                print(
                    f"  {relatief}  ->  {pdf_pad.relative_to(WORTEL)}  ({pdf_pad.stat().st_size // 1024} kB)"
                )

    if args.schoon:
        for pdf in ruim_op(uit, bestanden):
            print(f"  VERWIJDERD  {pdf.relative_to(WORTEL)}")

    print(
        f"\n{len(bestanden) - len(mislukt)} van {len(bestanden)} omgezet naar {uit.relative_to(WORTEL)}/"
    )
    for regel in mislukt:
        print(f"mislukt: {regel}", file=sys.stderr)
    return 1 if mislukt else 0


if __name__ == "__main__":
    sys.exit(main())
