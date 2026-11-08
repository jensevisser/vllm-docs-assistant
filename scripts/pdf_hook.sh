#!/usr/bin/env bash
# PostToolUse-hook: werkt na elke Write/Edit op een .md-bestand in deze repo
# de bijbehorende PDF bij, en daarna het gebundelde studieboek.
#
# Leest de hook-JSON op stdin. Zwijgt bij succes; fouten gaan naar pdf/.hook.log.
# Aangeroepen vanuit .claude/settings.local.json (hooks.PostToolUse).
set -u

wortel="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
uv="$(command -v uv || echo "$HOME/.local/bin/uv")"
omzetten=("$uv" run --no-project --with markdown-it-py --with pygments)

pad="$(jq -r '.tool_response.filePath // .tool_input.file_path // empty' 2>/dev/null)"
[ -n "$pad" ] || exit 0
case "$pad" in /*) ;; *) pad="$wortel/$pad" ;; esac

# Alleen Markdown, alleen binnen deze repo, en nooit de uitvoermap zelf.
case "$pad" in *.md) ;; *) exit 0 ;; esac
case "$pad" in "$wortel"/*) ;; *) exit 0 ;; esac
case "$pad" in "$wortel"/pdf/*) exit 0 ;; esac
[ -f "$pad" ] || exit 0

cd "$wortel" || exit 0
mkdir -p pdf
log="pdf/.hook.log"

if ! "${omzetten[@]}" scripts/md_naar_pdf.py "$pad" >>"$log" 2>&1; then
  echo "$(date -Is) mislukt: losse PDF van $pad" >>"$log"
fi

# -w 60: wacht als er al een bouw loopt, zodat twee snelle wijzigingen
# niet door elkaar in studieboek.pdf schrijven en de laatste wint.
if ! flock -w 60 pdf/.studieboek.lock "${omzetten[@]}" scripts/studieboek.py >>"$log" 2>&1; then
  echo "$(date -Is) mislukt: studieboek" >>"$log"
fi

exit 0
