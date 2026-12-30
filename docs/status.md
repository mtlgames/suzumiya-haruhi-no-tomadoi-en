# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build: not started. No build yet.
- **Done:**
  - phase 0 (2026-12-30): template, hooks, `rom.sha1`, pinned emulators and tools, one-command check, smoke test.
  - phase 1 (2026-12-30): full research and recon in `docs/re/` (`prior-work.md`, `disc-and-archives.md`, `memory-and-elf.md`, `text-and-fonts.md`, `graphics.md`) and official names/terms in `glossary.md`. Verified DFI (`MELAN.IDX`/`MELAN.IMG`, 20,589 files, no hardcoded LBAs), `Packed\0\0` zlib level-9 (50/50 byte-exact roundtrip), `BIN` containers, dual 16-bit custom charsets (`cs2` 2,262 glyphs + `cs1` 1,340 glyphs from `worktbl/wtfont.bin` + `font/font.bin`), all text renderers (`EventMsg_Draw 0x001717B0`, `FontObj`/`InnerFont 0x001A5F70..1ADFB0`, `WTFont 0x001A7590..1A7FA0`), all text containers including 123 embedded u16 ELF strings and pre-baked `workwin2.bin` UVs, ELF memory map/free space plan (`PH[1]` at `0x0033A900` + bump `SetupHeap` at `0x001001D0`), multi-CLUT TIM2 graphics-text survey, and bonus CD (`SLPM-68020`: gallery + 2 PSS movies, no dialogue text, stays deferred post-main per D7).
  - phase 2 (2026-12-30): full debug tool in `tools/debug/` (`warp.lua`, `viewer.lua`, `mc.py`, `save.py`, `scenes.tsv`, `regen.py`), unit tests (`tests/test_save_editor.py`), and verified notes (`docs/re/debug.md`). `python -X utf8 tools/debug/regen.py --resume` passes 49/49 (`47` cold-boot scenes covering boot/title/options/unlocked gallery+submenus/save/load/eyecatch/progress/panel/status/worktable/weekly_result/all 6 minigames Good+Bad/story events/climax/staffroll/allclear/movies + `2` edited stress saves `stress_w4_max.ps2` and `stress_30slots.ps2` verified via cold-boot Load -> `GameState->week == 3`) plus `viewer.lua` rendering arbitrary string IDs in the live EventMsg box (`5` shots + `TEXT` logs).
- **Next:** phase 3: identity build (`tools/build.py --identity` + `tests/test_build.py`) — unpack and repack `MELAN.IDX`/`MELAN.IMG` + `SLPS_258.22` + DVD ISO (`tools/mkps2iso/`) with no edits and prove byte-identical output against `rom.sha1`.
- **Useful:** finished PS2 siblings with notes and tools to borrow: `../school-days-lxh-en/`, `../tenshou-gakuen-gekkouroku-en/`, `../tenshou-gakuen-gensouroku-en/`.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Not blocking: D7, bonus disc has only viewer menu graphics + 53 art gallery pages + 2 promo/ED videos (zero dialogue); stays deferred as a separate post-main patch unless the owner overrules.
