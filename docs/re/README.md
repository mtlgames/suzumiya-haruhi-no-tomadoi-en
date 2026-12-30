# Reverse-engineering notes

One file per subsystem. Mark every finding with how far it is proven:
- **verified** — how (decoded known string, byte-exact roundtrip, disassembly, live emulator shot).
- **guess** — why it seems likely; promote to verified before code depends on it.

Addresses are for `SLPS_258.22` from the dump in `rom.sha1` (`Suzumiya Haruhi no Tomadoi (Japan).iso`, 2,991,357,952 bytes) unless noted.

| File | Covers | State |
|---|---|---|
| [prior-work.md](prior-work.md) | Earlier patches & community RE tools | verified |
| [marker.md](marker.md) | Marker rebuild, Latin font, SRPG heap allocation, RPG substitutions, cold routes | verified changes, measurements in progress |
| [disc-and-archives.md](disc-and-archives.md) | Main DVD, bonus CD (D7), DFI (`MELAN.IDX`/`IMG`), `MELAN.MRX`, `Packed` zlib, `BIN` containers | verified |
| [memory-and-elf.md](memory-and-elf.md) | `SLPS_258.22` ELF layout, `$gp`, heap/stack, free space plan, mode table, `eventDebugMode` | verified |
| [text-and-fonts.md](text-and-fonts.md) | Charsets (`cs1`/`cs2` + 40 extra glyphs), fonts, control codes, renderers, all text sources & pointers | verified |
| [extraction.md](extraction.md) | Script format, coverage, pointer and slot checks, exceptions, marker build notes | verified against DVD |
| [graphics.md](graphics.md) | TIM2 formats (incl. multi-CLUT sprites), full Phase 1 graphics-text survey, PSS movies | verified |
| [debug.md](debug.md) | Mode dispatcher, event/worktable/result warps, string viewer, PS2 save format & editor | verified |
