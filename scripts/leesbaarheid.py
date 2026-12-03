"""Meet de leesbaarheid van studiestof, en controleer na herschrijven of er niets kwijt is.

Meten: lange zinnen (meer dan 25 woorden) en lange alinea's (meer dan 60 woorden)
in de lopende tekst, met regelnummer. Codeblokken, koppen, tabellen en lijstjes
tellen niet mee voor de alinealengte (CLAUDE.md §2).

    uv run --no-project python scripts/leesbaarheid.py notes/02e-de-nep-server.md

Vergelijken met een eerdere versie uit git: code- en uitvoerblokken moeten gelijk
zijn; links, codestukjes en getallen die verdwenen zijn, worden genoemd zodat je
per stuk kunt nagaan of de informatie nog ergens anders staat.

    uv run --no-project python scripts/leesbaarheid.py --vergelijk HEAD notes/02e-de-nep-server.md
"""

import argparse
import re
import subprocess
from collections import Counter

LINK = re.compile(r"\[([^\]]*)\]\(([^)\s]*)\)")
BLOK = re.compile(r"^\s*```.*?^\s*```", re.DOTALL | re.MULTILINE)
ZIN_EINDE = re.compile(r"(?<=[.!?])\s+(?=[A-Z`*\"'(])")
NAAST_PROZA = ("|", "#", "- ", "* ", ">")
MAX_ZIN, MAX_ALINEA = 25, 60


def proza(tekst: str) -> str:
    """De tekst zonder codeblokken, met links vervangen door hun linktekst."""
    zonder_code = BLOK.sub(lambda m: "\n" * m.group(0).count("\n"), tekst)
    return LINK.sub(r"\1", zonder_code)


def lees(pad: str) -> str:
    with open(pad, encoding="utf-8") as f:
        return f.read()


def meet(pad: str) -> tuple[int, int, int]:
    regels = proza(lees(pad)).split("\n")
    zinnen = lang_z = woorden_in_zinnen = 0
    alinea: list[tuple[int, str]] = []
    for nr, regel in enumerate(regels + [""], 1):
        if regel.strip() and not regel.lstrip().startswith(NAAST_PROZA):
            alinea.append((nr, regel))
            continue
        if alinea:
            tekst = " ".join(r for _, r in alinea)
            woorden = len(tekst.split())
            if woorden > MAX_ALINEA and not re.match(r"\s*\d+\. ", tekst):
                print(f"  {pad}:{alinea[0][0]}  alinea van {woorden} woorden")
            for zin in ZIN_EINDE.split(tekst):
                n = len(zin.split())
                if n > 2:
                    zinnen += 1
                    woorden_in_zinnen += n
                if n > MAX_ZIN:
                    lang_z += 1
                    print(f"  {pad}:{alinea[0][0]}  zin van {n}: {zin[:90]}…")
            alinea = []
        if regel.lstrip().startswith(("- ", "* ")):
            for zin in ZIN_EINDE.split(regel):
                if len(zin.split()) > MAX_ZIN:
                    lang_z += 1
                    print(f"  {pad}:{nr}  zin van {len(zin.split())}: {zin[:90]}…")
    return woorden_in_zinnen, zinnen, lang_z


def vergelijk(ref: str, pad: str) -> bool:
    oud = subprocess.run(
        ["git", "show", f"{ref}:{pad}"], capture_output=True, text=True, check=True
    ).stdout
    nieuw = lees(pad)
    goed = BLOK.findall(oud) == BLOK.findall(nieuw)
    print(f"  code- en uitvoerblokken gelijk: {'ja' if goed else 'NEE'}")
    hrefs = Counter(h.split("#")[0] for _, h in LINK.findall(oud))
    weg = hrefs - Counter(h.split("#")[0] for _, h in LINK.findall(nieuw))
    print(f"  links weg: {dict(weg) or 'geen'}")
    po, pn = proza(oud), proza(nieuw)
    for naam, patroon in (
        ("codestukjes", r"`[^`\n]+`"),
        ("getallen", r"\b\d+(?:[.,]\d+)?\b"),
    ):
        kwijt = Counter(re.findall(patroon, po)) - Counter(re.findall(patroon, pn))
        print(f"  {naam} minder: {dict(kwijt) or 'geen'}")
    print(f"  woorden lopende tekst: {len(po.split())} -> {len(pn.split())}")
    return goed and not weg


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("bestanden", nargs="+")
    p.add_argument(
        "--vergelijk", metavar="REF", help="git-versie om mee te vergelijken"
    )
    args = p.parse_args()
    for pad in args.bestanden:
        print(pad)
        if args.vergelijk:
            vergelijk(args.vergelijk, pad)
        woorden, zinnen, lang_z = meet(pad)
        gem = woorden / max(zinnen, 1)
        print(
            f"  {zinnen} zinnen in alinea's, gemiddeld {gem:.1f} woorden; {lang_z} zinnen boven {MAX_ZIN}"
        )


if __name__ == "__main__":
    main()
