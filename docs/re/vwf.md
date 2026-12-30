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
- Groups outside `layout.VWF` (work menus, board, card, credits, memory card, ...) use two-letter tiles from `latin.Atlas`, 2 characters
  per 16 or 18 px cell.
- One tile per letter makes strategy scripts longer than 0xC000, so `insert.SRPG_CAPACITY` is 0x20000 in the English build (`lui` instead of `ori`).
