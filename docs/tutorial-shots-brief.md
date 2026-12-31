# Tutorial screenshots brief

The game's tutorial shows 139 small screenshots of itself (numbers 0238-0376, Japanese in `work/gfx/jp/NNNN.png`, many with
red callout boxes). Take each again from the English build, `build/haruhi_en.iso`. You own the numbers in your dispatch and
one file: `gfx/tutorial/<your letter>.tsv`.

1. Look at your Japanese pictures (crop 142,43 to 502,295 and enlarge; tile several per image). Note the screen, what is
   highlighted or open, and what the callouts point at. The text the tutorial shows with them is in
   `script/tutorial/tutorial.dat.json` (`python -X utf8 tools/batches.py find TEXT 5` finds a line).
2. Reach the same screen in the emulator with `tools/debug/tour.py` (read it first: `ROUTES`, `BRANCHES`, `--custom`,
   `--states`, `--script`, `--var`) and `tools/debug/warp.lua`. Routes and what they show: `docs/re/marker.md`,
   `docs/re/debug.md`, `docs/boxes.tsv`; old marker shots of every route: `work/qa/marker/<route>/`, English ones:
   `work/qa/en/<route>/`. Always `--iso build/haruhi_en.iso --out work/qa/en`, route names starting with your letter and
   `_` for your own ones (`--custom`). Save a state (`--states`) at a hub and branch from it with short key sequences:
   far quicker than a cold boot each time. One route usually yields many of your pictures: take shots at a short interval.
3. Write a line per picture in your TSV: `NNNN<TAB>shot<TAB>callouts<TAB>what it shows`, format in the head of
   `tools/tutorial.py`. Callouts are where the thing is in the ENGLISH shot, in the 640x448 picture's pixels: a point
   (u, v) of the screen, as fractions 0-1, lies at x = 142 + 360u, y = 43 + 252v. Draw every callout the Japanese one has.
4. `python -X utf8 tools/tutorial.py NNNN ...` composes them and writes `work/gfx/pair/NNNN.png` (Japanese left, English
   right). Look at each pair: same screen and same state, callouts around the same things, nothing mid-fade, no Japanese left.

What must match: the kind of screen, the menu entry highlighted, the thing explained and its callout. What may differ: numbers,
day, which character or task, backdrop, the line of dialogue. If a state can't be reached in about 5 tries, use the nearest
screen that still makes the tutorial's sentence true and say so in the note. Good and Bad versions of a minigame look
different: keep to the version of the Japanese picture. A picture without any Japanese text in it still needs a line
(take it too, or write `jp` as the shot to keep the Japanese one).

Emulator: at most 2 jobs at once (`--jobs 2`), in the background, never piped, `EMU_SLOTS` left alone. Never build, never
touch other files, never commit. If you find English that is cut off, overlapping or wrong in a shot, list it in your report
(shot path, what is wrong) instead of fixing it.

Report: numbers done, numbers with a substitute screen and why, faults seen. No prose beyond that.
