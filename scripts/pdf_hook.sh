#!/usr/bin/env bash
# PostToolUse-hook: werkt na elke Write/Edit op studiestof het gebundelde
# studieboek bij (pdf/studieboek.pdf). Dat is het enige bestand dat je meeneemt:
# daarin zijn de verwijzingen tussen lessen interne sprongen, in losse PDF's
# niet. Eén los bestand maken kan met de hand: scripts/md_naar_pdf.py <bestand>.
#
# Leest de hook-JSON op stdin. Zwijgt bij succes; fouten gaan naar pdf/.hook.log
# EN naar pdf/VEROUDERD.txt, zodat je ze ziet in de map waaruit je leest
# (pdf/ staat in .gitignore, dus een log alleen is te stil).
# Aangeroepen vanuit .claude/settings.local.json (hooks.PostToolUse).
set -u

wortel="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
uv="$(command -v uv || echo "$HOME/.local/bin/uv")"
omzetten=("$uv" run --no-project --with markdown-it-py --with pygments)

cd "$wortel" || exit 0
mkdir -p pdf
log="pdf/.hook.log"
vlag="pdf/VEROUDERD.txt"

melden() {
  local regel
  regel="$(date -Is)  $1"
  echo "$regel" >>"$log"
  echo "$regel" >>"$vlag"
}

if ! command -v jq >/dev/null 2>&1; then
  melden "jq ontbreekt, dus het bestandspad is niet te lezen; het studieboek wordt niet meer bijgewerkt"
  exit 0
fi

pad="$(jq -r '.tool_response.filePath // .tool_input.file_path // empty')"
[ -n "$pad" ] || exit 0
case "$pad" in /*) ;; *) pad="$wortel/$pad" ;; esac

# Alleen binnen deze repo, en nooit de uitvoermap zelf.
case "$pad" in "$wortel"/*) ;; *) exit 0 ;; esac
case "$pad" in "$wortel"/pdf/*) exit 0 ;; esac

# Alleen wat in het studieboek staat: alle Markdown, plus de code uit Deel 5.
case "$pad" in
  *.md) ;;
  "$wortel"/src/*.py | "$wortel"/tests/*.py | "$wortel"/notes/code/voorbeelden/*.py) ;;
  *) exit 0 ;;
esac
[ -f "$pad" ] || exit 0

# Eén bouw per reeks wijzigingen. Wie de lock niet krijgt, laat alleen de vlag
# .studieboek.vuil staan en stopt; de bouw die loopt pakt hem daarna op. Schrijf
# je vijf bestanden achter elkaar, dan zijn dat twee bouwen in plaats van vijf.
goed=1
touch pdf/.studieboek.vuil
exec 9>pdf/.studieboek.lock
if flock -n 9; then
  while [ -f pdf/.studieboek.vuil ]; do
    rm -f pdf/.studieboek.vuil
    if ! "${omzetten[@]}" scripts/studieboek.py >>"$log" 2>&1; then
      melden "studieboek bouwen mislukt"
      goed=0
      break
    fi
  done
  flock -u 9
fi

# Alles gelukt: de waarschuwing mag weg. Mislukte er iets, dan blijft hij staan.
[ "$goed" = 1 ] && rm -f "$vlag"

exit 0
