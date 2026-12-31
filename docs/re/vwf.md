# Proportional English in the event boxes

`tools/vwf.py` (glyphs, widths, encoding) + `tools/asm/vwf.asm` (armips patch of `SLPS_258.22`) + `tools/layout.py` (box limits, wrapping).
`python -X utf8 tools/english.py --probe` builds `build/haruhi_probe.iso`, every box filled to its limit with sample English;
`python -X utf8 tools/debug/proof.py build/haruhi_probe.iso work/qa/probe dialogue bubble rpg field strategy` shoots it.

- Verified (probe DVD, cold boot, shots read): bottom box, speech bubble, choices, RPG box, credits roll. Text stays inside every frame
  at the limits in `layout.VWF`.
- Glyph codes 88..182 (ASCII 0x20..0x7E) in all four 18x22 sheets are one letter per cell, drawn at the left. The renderers add
  the width from a 95-byte table. All other codes keep 18 px, so Japanese and two-letter tiles still draw as before.
- New code and table live in the unused `0x8004` branch of `EventMsg_Draw` (0x1718E0..0x171A4F); a jump skips it. No control code 0x8004
  occurs in any event file.
- Patched places: `EventMsg_Draw` 0x171B64, choice renderer 0x171E30, string renderer 0x172160, `FontObj` 0x1A6358, typewriter step
  0x17178C (two letters a tick), lip-sync check 0x173708 (a line that opens with `(` moves no lips, as `（` did).
- Font: Liberation Sans Bold, 15 px. Space is 5 px (the font's 4 px ran words together).
- Everything else is encoded by `latin.Atlas`, in the first way that fits (`layout.letters`, `layout.strip`, `layout.text`):
  1. `layout.LETTERS` groups (board, tutorial, strategy RPG menus, love sim lists, RPG battle lines, ...) go through `FontObj` too, so
     single letters work there (verified with a DVD that used them everywhere). Entries in fixed slots join just enough letter pairs into
     one 18 px tile to stay inside the slot.
  2. Two-letter tiles, 2 characters per 16 or 18 px cell: worktable and results (sprites with prebaked positions), and text the code
     centers by counting 18 px per glyph (memory card messages, credits, the strategy RPG's scrolling prologue).
  3. A line too long for tiles is drawn in a condensed font across its cells, one tile per different slice.
- Love sim lists, prompts and the profile are centred by counting glyphs at 0x2839B0 and 0x2BD3D0. `width_in_glyphs` gives those places the
  real width instead, so single letters center too.
- Text tables (loader 0x1D5680, entries of 12 bytes: text, length, ?) take the length from 0x1D5640, whose one caller is the loader. The
  strategy RPG centers names, moves, accuracy and commands of the battle forecast with it (centre - length * 9: 0x1C1204, 0x1C13D4,
  0x1C1658, command windows), Good and Bad. It returns `width_in_glyphs` now, so x is within 5 px of centered. The scrolling prologues
  and the credits read it too, but hold 18 px tiles only: same number as before.
- Tile budget: 308 glyphs in the retro RPG's sheet, 1288 for `cs1` and prebaked rows, 2576 elsewhere. `english.py --count` stops when one is full.
  The big sheet has 4 tiles left: a new line in strips (`layout.strip`) costs about 25, a line in two-letter tiles few or none.
- Strategy RPG, single kanji that are words now (`layout.squeezed`): the six emotion marks of the unit card (0x1E5794, 0x1E57CC) and the
  emotion window (0x1F2390..0x1F2444), 30 px apart instead of 22, and the four terrains of a move in both Move Stats (0x1F4EB0..0x1F4EC8)
  and Select Move (0x204F40..0x204F58), 32 px in front of their grades instead of 18. Drawn at .72 of the condensed font's width.
- The strategy RPG's number strings (0x1CCD20..0x1CCDDC) draw ― ＋ ／ from native cells 278, 282, 1781: `vwf.CODE_DRAWN` keeps tiles off them.
  A scan of the ELF for glyph constants found no others above 87, apart from the love sim's date.
- Strategy RPG battle captions are copied (0x28C460) into a ring of three slots inside an object whose vtable sits at +0x16C. The slots held
  60 codes: a longer English line in the third one overwrote the vtable, and the game crashed on leaving a battle that was not skipped. The
  patch moves the ring behind the object, 128 codes a slot. `layout.CAPTION` guards the length. Replay: run `b_long` (`tools/debug/retake.py`).
- The other copy loop, RPG battle messages (0x1F0740), has room for 66 codes; the longest English line is 31 plus a name.
- The code writes digits at fixed glyph positions: card game lines (`layout.numbered` keeps those cells), the strategy RPG's end-turn count at
  position 14 ("Still to act: 0"). The love sim's birth date had 月 and 日 as constants (0x2BCF60, 0x2BCF68), now native full-height `／` (1781) and a blank.
- Save/load date and time components (`clock`) use native fullwidth digits (`0x1A..0x23`) and `ー` (`0x0A`) so two glyphs fill the exact 28 px slot between `/` and `:`; `mc_screen` day labels (`Week N <day>`) render as centered condensed strips (`latin.Atlas.encode_strip(..., center=True)`).
- Patched data: love sim meeting places moved to 0x2C0320 with 16-byte slots, memory card title copied from `save_title` (two lines of at most 16 fullwidth Shift-JIS chars, concatenated with `TITLE_BREAK = 2 * len(line1)` for PS2 OSDSYS).
- Memory card `icon.sys` checks (0x23F750, 0x240EE0, 0x243B90, 0x2462B0, 0x247940) compare from offset 0x104 onward (skipping `TITLE_BREAK` and the 68-byte title field) so both original Japanese saves and English saves load cleanly without a false corruption warning.
- One tile per letter makes strategy scripts longer than 0xC000, so `insert.SRPG_CAPACITY` is 0x20000 in the English build (`lui` instead of `ori`).
