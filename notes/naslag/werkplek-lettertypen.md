# Werkplek — lettertypen

Welke lettertypen ik gebruik, waar ze staan ingesteld, en waarom. Gekozen op 22 november 2026, door ze op lettergrootte 16 naast elkaar te zetten en met het oog te vergelijken.

## De keuze

| Waarvoor | Lettertype | Waarom |
|---|---|---|
| leestekst: Markdown-voorvertoning, studieboek | **Inter** | rustig bij lange stukken; ruimer en smaller dan DejaVu Sans; komt het dichtst bij het gevoel van Gemini |
| code: editor, terminal, codeblokken in het studieboek | **JetBrains Mono** | gemaakt voor code; een punt in de `0`, dus geen verwarring met `O`; `1`, `l` en `I` duidelijk verschillend |

**Ligaturen uit:** `=>` en `!=` blijven twee tekens. Zo zie je precies wat je moet typen.

Afgevallen: Noto Sans (leestekst, ook goed, iets ronder), Roboto Mono (code; zijn `0` en `O` verschillen alleen in breedte), DejaVu Sans en Noto Sans Mono (wat er eerst stond).

## Installeren (EndeavourOS / Arch)

```bash
sudo pacman -S inter-font ttf-jetbrains-mono
```

Beide komen uit de officiële repository `extra`. Controleren of ze er zijn: `fc-list : family | grep -E "^(Inter|JetBrains Mono)$"`.

## VSCodium

Openen: **Ctrl+Shift+P** → *Preferences: Open User Settings (JSON)*. In dat bestand mag commentaar met `//`.

```jsonc
"editor.fontSize": 16,
"editor.fontFamily": "'JetBrains Mono', monospace",              // code
"editor.fontLigatures": false,                                    // => blijft twee tekens
"editor.lineHeight": 1.5,                                         // 1,5 × de lettergrootte
"terminal.integrated.fontFamily": "'JetBrains Mono', monospace",
"markdown.preview.fontFamily": "'Inter', 'Noto Sans', sans-serif", // lessen lezen
"markdown.preview.fontSize": 16,
```

Staat een lettertype niet op de computer, dan neemt VSCodium het volgende in de rij. Het Claude-paneel volgt deze instellingen niet; dat laten we zo.

Goed om te weten, ook in dit bestand: `"editor.formatOnSave": true` met Ruff als formatter. Daardoor verdeelt VSCodium een lange regel bij het opslaan soms over meerdere regels.

## Studieboek

Ingesteld in [`scripts/pdf-stijl.css`](../../scripts/pdf-stijl.css): Inter voor tekst, JetBrains Mono voor code, ligaturen uit. De lettertypen zitten ín de PDF, dus lezen op een andere computer werkt zonder installatie. **Bouwen** kan alleen goed op een computer waar ze geïnstalleerd zijn; anders valt het boek terug op DejaVu.

Na een wissel van lettertype controleren op [FM-002](../../FAILURE_MODES.md#fm-002-chrome-verkleint-de-hele-pdf-zonder-melding) (Chrome verkleint stil de hele PDF). Dit telt hoe vaak elke woordhoogte voorkomt; de bovenste is de lopende tekst:

```bash
pdftotext -bbox pdf/studieboek.pdf - | awk -F'"' '/<word/{n[sprintf("%.2f",$8-$4)]++} END{for(h in n) print n[h], h}' | sort -rn | head -1
```

Gemeten op 22 november 2026: `30845 12.70`. Inter op 10,5 pt hoort precies 12,70 pt te geven. Een lager getal betekent dat Chrome het boek heeft verkleind.
