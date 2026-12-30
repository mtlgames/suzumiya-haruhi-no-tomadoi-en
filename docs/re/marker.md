# Phase 5 engine and marker DVD

## Build and verification

From the repo root with Pillow installed, run `python -X utf8 tools/marker.py`.
The build reads the original DVD, the checked-in JSON and the font in `fonts/`.
It writes `build/haruhi_marker.iso`, `work/qa/marker/text.tsv` and a viewer playlist.
The DVD contains synthetic width tests. Do not use it to play the game.

Run `python -X utf8 tools/marker.py --check` after touring. This regenerates the
plan, compares the actual DVD banks (including the loose ELF and all changed
fonts) with a fresh insertion, checks the marker save title and the three
viewer captures, runs smoke, checks sprite counts and lines, then runs
`tools/skill.py boxes.py work/qa/marker/text.tsv docs/boxes.tsv`. Missing
measurements must fail. The gate cannot judge screenshot content. Inspect
new shots before recording them, especially numbers written by the game.

## Routes

All proof paths below are relative to `work/qa/marker/`. The ordinary routes
start PCSX2 from cold boot. Scenes are named in `tools/debug/tour.py`.
An emulator job can wait for a shared slot. Run these in the background.

```powershell
python -X utf8 tools/debug/tour.py dialogue bubble field introtext options eye savefile credits card help intro board profile task tasklist srpg rpgfight retrofight
python -X utf8 tools/debug/tour.py --script tools/debug/layout.lua --var SEED=1 paneltest
python -X utf8 tools/skill.py emu.py build/haruhi_marker.iso --out work/qa/marker/torture --script tools/debug/viewer.lua --var "PLAYLIST=[[$($PWD.Path)/work/qa/marker/playlist.tsv]]" --frames 1600
python -X utf8 tools/debug/tour.py --states --interval 300 grid schedule details
python -X utf8 tools/debug/tour.py --branch combat unit yuki menu duel
python -X utf8 tools/debug/tour.py --branch cal plan phone week fri talk
```

For an existing state try e.g. `python -X utf8 tools/debug/tour.py try1 --states --interval 60 --custom "@details" 0 "8 r1;130 -;8 circle;100 -"`.
A branch uses the previous route's `end.p2s` and the native emu.py route
syntax. The cold boot form uses warp.lua syntax instead, e.g.
`--custom worktable 2200 "440 circle*2/90 220 right*4/1 120 circle"`.
Never reuse a state from before a rebuild. For loader and renderer call sites
append `--script tools/debug/layout.lua`. SEED unlocks the panel labels
and logs work records, for debug use only.

## Unfinished routes on the 3e8c57c7 build

The grid and schedule branches through duel and fri are current. Older
captures also document unchanged groups. Retake the whole tour when the
budgets are final. Save the current shots elsewhere before overwriting a
route if comparing versions.

- From combat, Cross returns to the cursor. In unit the end-turn command
  fits at x458..548. Try `circle 100 left 60 circle 520 circle*35 150`
  in the tour's buttons syntax from unit to reach turn two. In yuki the
  six skills and costs fit now. The two help lines start at x205 and have
  room for 15 sprites each. The first collides with good menu 155
  (［　　］, a field with numbers drawn inside). Preserve spacing and
  inspect the numeric overlay. In duel/f000300.png the support row has
  three crowded labels (135, 134, 135). Shorten those too. Both builds
  share the menu indices relative to each bank. In menu the cursor can
  select the enemy one tile up. Try a slower confirmation to catch .btl
  and face tags. The 36-letter line at duel/f000600.png matches
  srpg_dialogue marker 427 in ev011350, insufficient evidence for .btl.
- The fri branch reaches Wednesday's phone call. Try talk from there.
  LSLG place names at 0x2cccd0 have a reader at 0x25e5dc calling
  0x263530. Full names at 0x2dfb40 are used at 0x261e3c and 0x261f40.
- Worktable needs a valid unlocked task event for worklist[10] name,
  short and long descriptions. The task route moves the chalk right
  then selects. In tasklist, Triangle without unlocked events leaves
  footer 208 under the 確実 icon (f002200.png). Reserve space. Square
  and R1 in details show pictures. Trace the 0x1a9d70 loop. At
  *(0x2e5080)+0xb50 look for four weeks of 0x3c0 bytes each, 96 records
  of ten bytes. +0x550 holds counters. Try seeding the schedule to reach
  Haruhi's two overwrite warnings and populate weekly_result. Forcing
  s1=1 at 0x1fca54 alone gives an empty result. Names load at 0x2016c4.
- Check backlog or trace opcode 5d:3 for narration. ev_000010 reaches
  0x171650 at frame 739 without visible text. The voice route through
  ev_000140 runs out of inputs on bubble 144. Continue to index 10,
  speaker 0xc, looking for narration marker 5. Check the saved title
  in the PS2 browser separately from the in-game slot and date.

## Encoding and fit

- There are 41,019 phase 4 candidates. Skip 46 exact 予備 (reserve) entries
  in the 80-entry board tables, in addition to the 3,007 data records already
  classified at extraction. The template script remains unchanged. Keep
  real lines that merely contain those characters. The marker TSV contains
  40,973 rows in source order within each font-capacity class.
- Numbers in brackets are zero-based within each display group, assigned
  by sorted script path then original record order. Short slots use unbracketed
  numbers. Two-letter tags above 99 use a letter for the tens digit.
  Look up a tag with the group and TSV English column. Save title MARK0001
  is fullwidth SJIS and has no in-game renderer. Check the actual card written
  by the savefile route, file BISLPS-25822HARUHI/icon.sys at +0xC0, 16 bytes
  followed by a NUL. The slot in the ELF is 18 bytes including padding.
- Atlas slots 0..87 are reserved, including code-built digits. Two spaces
  use slot zero. Pairing restarts at each break or substitution. The second
  half of an odd final pair is a space. The four native TIM2 variants use
  shared indices, including the 18×22, 28×11 retro RPG sheet in bad.bin[4][0].
  Insert the retro strings first, then worktable (page zero for prebaked UVs),
  then normal text. Check capacity before every write. The marker vocabulary
  fits. Real English may need different assignments per font or an additional
  renderer hook. Check odd name joins in particular.
- `docs/boxes.tsv` columns after note give lines per record and native sprite
  advance. A fixed cell row counts half-cells. A px row measures the English
  safe region in pixels, with a whole sprite charged for an odd tail in
  `check_widths`. Retain the full Japanese for comparison. The original can
  run longer, e.g. punctuation in the arrow margin, credits with leading
  padding, and intentionally verbose board instructions. Do not infer English
  limits from those outliers. Inspect the other placements before sign-off.
- Main dialogue and bubbles advance by 18px, including the space sprite.
  The three torture shots exercise ASCII 32..126, double spaces, two full
  lines of MW/Wi and a line with names. The original nameplates and UI
  words in artwork remain for the separate graphics pass.

## Binary details

`insert.patch` rebuilds the sibling u32 offsets and marker trailer, preserving
the two unaligned event banks. It retains fixed-slot strides, zero padding,
workwin2 UVs and the separate glyph counts. `melan.repack` still checks all
members on the identity path. On the edit path it streams untouched members
verbatim, rebuilding sectors and the DFI index. The edited ELF has the same
size as the original. The DVD is remastered with mkps2iso.

The strategy minigame's original 0x8000-byte slot zero cannot load the first
39,040-byte marker sysdata. The Japanese trace reaches 0x1ba300 on frame 535,
while an oversized file stalls after 0x1ba2c0. At 0x1b2880 the immediate
stored to +0x38 feeds both allocation (0x1b2a10) and reader setup (0x1ba290).
Changing this one instruction to `ori v1,zero,0xc000` restored the title
and battle map. The inserter checks both variants against the new limit.

RPG 0x8008 is the target. The loop at 0x1f0740 uses a3's index and copies
the name from 0x2dd1c0 or 0x2dd2d0 into the message at +0x8c. It reads a
u16 length at 0x2dd2b0 or 0x2dd3c0. Both count arrays must track the new
sprite lengths. The first battle showed name 0 immediately before attack
19 (good, f006000) and attack 10 (retro, f006300). The command menu
and lower HP nameplates are separate artwork.
