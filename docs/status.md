# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool: not started. No build yet.
- **Done:**
  - phase 0 (2026-12-30): template, hooks, `rom.sha1`, pinned emulators and tools, one-command check, smoke test.
  - phase 1 (2026-12-30): full research and recon in `docs/re/` (`prior-work.md`, `disc-and-archives.md`, `memory-and-elf.md`, `text-and-fonts.md`, `graphics.md`) and official names/terms in `glossary.md`. Verified DFI (`MELAN.IDX`/`MELAN.IMG`, 20,589 files, no hardcoded LBAs), `Packed\0\0` zlib level-9 (50/50 byte-exact roundtrip), `BIN` containers, dual 16-bit custom charsets (`cs2` 2,262 glyphs + `cs1` 1,340 glyphs from `worktbl/wtfont.bin` + `font/font.bin`), all text renderers (`EventMsg_Draw 0x001717B0`, `FontObj`/`InnerFont 0x001A5F70..1ADFB0`, `WTFont 0x001A7590..1A7FA0`), all text containers including 123 embedded u16 ELF strings and pre-baked `workwin2.bin` UVs, ELF memory map/free space plan (`PH[1]` at `0x0033A900` + bump `SetupHeap` at `0x001001D0`), multi-CLUT TIM2 graphics-text survey, and bonus CD (`SLPM-68020`: gallery + 2 PSS movies, no dialogue text, stays deferred post-main per D7).
- **Next:** phase 2: build the debug tool (`tools/debug/scenes.tsv` + warp/string-viewer Lua hooks using the named mode table at `0x002E4B10..0x002E4CF0`, `eventDebugMode` at `0x001596C0`, and event loader at `0x0025FE04`) so `scene_states.py regen` reaches every scene, menu, minigame, and ending from cold boot and displays any string id in the game's box.
- **Useful:** finished PS2 siblings with notes and tools to borrow: `../school-days-lxh-en/`, `../tenshou-gakuen-gekkouroku-en/`, `../tenshou-gakuen-gensouroku-en/`.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Not blocking: D7, bonus disc has only viewer menu graphics + 53 art gallery pages + 2 promo/ED videos (zero dialogue); stays deferred as a separate post-main patch unless the owner overrules.
