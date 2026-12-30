# Graphics brief - Suzumiya Haruhi no Tomadoi (PS2)

You redraw Japanese lettering in the game's pictures (plates, menus, help pages, credits) in English for a fan patch.
Work only on the groups or picture numbers in your dispatch, one at a time, each finished before the next. Do all the drawing yourself: no subagents.

## Read first
1. `tools/gfx.py`, the docstring at the top: the commands and every recipe step. Pictures are made by recipes, never by hand.
2. `gfx/rows.tsv`: your pictures (number, files, size, group, keep). `work/gfx/jp/NNNN.png` is the Japanese picture.
3. `glossary.md` (names and terms exactly as there), `docs/names.tsv` (names of the day's jobs), `docs/fonts.md`. Fonts: only files in `fonts/`.
4. A finished group's recipe, if there is one (`gfx/*.json`): reuse its styles for the same class of label.
5. What a picture is for: `docs/re/graphics.md`. The same words elsewhere in the game: `python -X utf8 tools/batches.py find TEXT 8`.

## You may write only
- `gfx/<group>.json` (recipes), and files under `work/gfx/`. In `gfx/rows.tsv` only the `keep` column of your own rows: a reason why a
  picture stays as it is (no Japanese in it, or only a decorative one the English original art would also keep). Write recipe files whole, in
  one Write: other agents' `make` reads every `gfx/*.json`.
- Don't edit `tools/`, the build, the glossary or other groups; don't run the build or an emulator; don't commit.
  If a recipe step is missing, describe it in your report.

## How
- Look at the picture: `python -X utf8 "$SKILL/scripts/sheet.py" work/gfx/jp/NNNN.png --crop x,y,w,h --zoom 3 --out work/gfx/look/NNNN.png`, then
  Read it (`SKILL` = output of `python -X utf8 tools/skill.py`). Transparent parts can look black: `make` writes `work/gfx/pair/NNNN.png` on a green ground.
- `gfx.py cells NNNN` prints the rectangles the game cuts out: English must stay inside the same rectangle as the Japanese it replaces, or it is
  cut or shows up in the neighbour. No list: treat the space around each Japanese label as its cell.
- `gfx.py ink NNNN x y w h` gives the exact rows and columns of the lettering: measure, don't guess.
- One word in several states (normal, lit, grey) gets the same size and position in each: use one style per state that differs only in colour.
- Then `python -X utf8 tools/gfx.py make NNNN` and Read the pair picture, zoomed in on every changed place.

## Style
- Match the colour, outline, glow, weight and place of the original. Rebuild the ground behind it (`patch`, `stretch`, `inpaint`), no flat blotches.
- Full words, never abbreviations: lower the size, let the style go narrower (`narrow` down to .6), break into two lines, then rephrase. If it
  still doesn't fit, report the shortest wording you'd accept.
- Smallest size 12 px for text the player has to read on a 640x448 TV picture. Title Case for menu labels, sentence case for help text.
- Handwriting and decorative logos: closest bundled font, same slant and colours. Keep English that is already there.

## Check every picture
- No Japanese left, no old strokes beside or under the English, every letter readable, nothing cut at a cell edge.
- `python -X utf8 tools/gfx.py check` lists none of your pictures at the end.

## Report (your final message, under 250 words)
Per group: pictures redrawn, pictures kept and why, new terms (`JP -> EN`), wording you are unsure of, missing recipe steps.
