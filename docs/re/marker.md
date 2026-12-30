# Phase 5 engine and marker DVD

## Build and verification

From the repo root with Pillow installed, run `python -X utf8 tools/marker.py`.
The build reads the original DVD, the checked-in JSON and the font in `fonts/`.
It writes `build/haruhi_marker.iso`, `work/qa/marker/text.tsv` and a viewer playlist.
The DVD contains synthetic width tests. Do not use it to play the game.

Run `python -X utf8 tools/debug/tour.py --proof` in the background after building.
Then run `python -X utf8 tools/marker.py --check`. This regenerates the
plan, compares the actual DVD banks (including the loose ELF and all changed
fonts) with a fresh insertion, checks the marker save title and the three
viewer captures, runs smoke, checks sprite counts and lines, then runs
`tools/skill.py boxes.py work/qa/marker/text.tsv docs/boxes.tsv`. Missing
measurements or shots older than the DVD must fail. The gate cannot judge screenshot content. Inspect
new shots before recording them, especially numbers written by the game.

## Routes

All proof paths below are relative to `work/qa/marker/`. The ordinary routes
start PCSX2 from cold boot. Scenes are named in `tools/debug/tour.py`.
An emulator job can wait for a shared slot. Run these in the background.

The complete route list and required debug variables are in `tour.py:proof`.
To refresh just the strategy screens, for example, run
`python -X utf8 tools/debug/tour.py --states --interval 300 grid` and then
`python -X utf8 tools/debug/tour.py --branch combat unit yuki menu showdown`.

For an existing state try e.g. `python -X utf8 tools/debug/tour.py try1 --states --interval 60 --custom "@details" 0 "8 r1;130 -;8 circle;100 -"`.
A branch uses the previous route's `end.p2s` and the native emu.py route
syntax. The cold boot form uses warp.lua syntax instead, e.g.
`--custom worktable 2200 "440 circle*2/90 220 right*4/1 120 circle"`.
Never reuse a state from before a rebuild. For loader and renderer call sites
append `--script tools/debug/layout.lua`. SEED unlocks the panel labels
and logs work records, for debug use only.

## Special placements

- `showdown` stops tapping after event 011350. The next loaders read
  btlfacename.bin.gzx and srpg331/301/302.btl. Name 15 and the combat
  subtitles now have separate measurements. In both sysdata menus,
  entries 24 and 25 share a support row, and 45 reserves four sprites
  including two blank cells for the selected skill name (name entries
  33 through 42, x151..187). The same names fit three sprites in the
  selection grid. Use the smaller limit until the brackets are moved.
  Check `showdown/f000240.png`
  and `yuki/final.png`. The worktable footer with the effect icon
  (`tasklist/f002200.png`) has only seven sprites. Apply the per-record
  limits in `marker.sprite_budget` as well as the group widths.
- `measure.lua` exercises real renderers with controlled inputs. For the
  love sim it substitutes command F3 (profile) or F4 (meeting place)
  at 0x262f34. The zodiac is centered at x520 in a much smaller field.
  The four place slots only hold three sprites each even though the
  choice bars are wide. To grow them, account for the 32-byte stack copy
  at 0x25e608 and eight-byte stride at 0x25e6bc. For `roll`, skip from
  the title to state 7 after loading staffroll.bin (packed cap 0x800
  at 0x2668fc). Retest the actual English packed size.
- `catalog` selects schedule record 2 and switches the worktable from
  state 25 to 22. `memo` supplies the rewritten task during state 23,
  selecting the two-line warning. `summary` supplies one result at
  +0x11215, with task ID 15. The latter uses result_workname2.dat.
- The six voice-only lines in events 10 and 140 have a balloon anchor
  at (-500,-500). Moving it into view with Lua exposed a narrow balloon
  that cut off the text. Changing the speaker alone left it offscreen.
  `insert.narration` replaces the anchor with a one-frame wait and
  routes the lines through the lower box. It retains 5D mode 3, the voice
  commands, the existing timed holds and all subsequent instruction offsets.
  Check the automatic transitions again with the actual English.
- `tools/debug/browser.py` builds a temporary 256-byte EE program to
  launch the BIOS Browser using LoadExecPS2. It uses the headless fork
  directly for a standalone ELF boot with an isolated copy of the
  game's card. Inspect `cardtitle/f001100.png` and `cardtitle/f001400.png`.
  Nothing from this launcher is part of the DVD.

## Encoding and fit

- Use `marker.in_scope` on the lossless extraction. Of 41,019 candidates,
  39,690 are displayed text in 51 groups. In addition to 3,007 extraction
  data records, leave 46 exact board reserves (予備), 1,253 internal
  work event titles and 30 unused profile stat strings untouched.
  The worklist[10] getter 0x1aba50 feeds category/index builders, the
  event list and results. The only text fields drawn are +0x20 and +0x60
  (0x198624/0x198720, 0x198a70/0x198ad0, 0x198b9c, 0x1ff218/0x1ff4a4).
  The internal +8 titles have no draw call. The profile renderer at
  0x2839e0 reads +0 and +0xc0 through +0x140 in 32-byte steps. Replacing
  every field left the date, height, weight and blood type unchanged.
  Keep the Japanese originals in JSON in case later QA reveals another use.
- Numbers in brackets are zero-based within each display group, assigned
  by sorted script path then original record order. Short slots use unbracketed
  numbers. Two-letter tags above 99 use a letter for the tens digit.
  The strategy menu's bracket template retains its spacing so the
  separate name marker can be read inside it.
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
  fits. The retro sheet has only 220 free slots. The 529 retro rows use
  77 nonblank pairs in the marker report, including expanded target tests.
  As a vocabulary stress test, pairing individual ASCII words from glossary.md
  already uses 461 pairs. Count distinct pairs per font on actual translations
  before insertion. If the retro sheet fills up, enlarge it or change the
  renderer before asking for wording cuts. Check odd name joins in particular.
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

### Original lengths

The JP column in text.tsv is retained in full. Comparing the longest stored
line in each record with the conservative English budgets gives the following
outliers. These are reasons to fit the English explicitly, including every
variable, and to check alternate placements in the translated build.

- Dialogue (28), bubbles (40), retro story (14), RPG story (2), strategy
  story (6), love sim (9) and strategy attacks (2) extend one or two sprites
  into space reserved for the cursor, punctuation or a name. The single retro
  experience award extends one sprite beyond the marker. Four RPG attacks
  exceed the limit when charged the full target name. Test all target substitutions.
- MC dialogs (16), panel text (4), work details (229) and tutorial rows
  (28) use up to three more sprites than the conservative inset. The tutorial
  includes inline spaces for icons. Preserve the icons when rearranging text.
- The two credit layouts have 157 and 484 longer entries including padding
  and headings. Use the measured staff columns and the centered roll separately.
- The strategy menu (46) and names (21) use different layouts for objective
  prose, ranks and unit names. The narrow menu samples are safe initial limits.
  Measure wider placements for any line that needs more room. Do the same
  for the 18 raising sim, 24 board and 9 planning outliers, some of which
  exceed a whole row by more than a factor of two. Do not silently depend on
  the original wrapping or assume an extra stored break is supported.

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
