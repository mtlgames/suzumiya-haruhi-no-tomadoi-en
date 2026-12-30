# Prior work and community tools

Surveyed in phase 1 (2026-12-30). All findings below were cross-checked directly against our own dump (`rom.sha1`).

## Open-source format tools
- **`haroohie-club/TomadoiTranslationUtility`** (GitHub, C# library, MIT/open-source):
  - Documents three container formats we independently verified on our dump: `DFI` (`MELAN.IDX`/`MELAN.IMG`, same format documented on `pleonex/Boku-no-Natsuyasumi` wiki), `Packed\0\0` (zlib stream at `+0x10`), and `BIN` (`u32 count` + `(u32 offset, u32 length)` table).
  - Notes the custom 16-bit glyph-index encoding (`CustomEncoding.cs`), though it does not ship the charset CSV itself (we extracted the authoritative charsets directly from `worktbl/wtfont.bin[1]` and `[2]` plus `font/font.bin[1]` on the disc).
- **Legacy Japanese unpackers (AZUCO World `YUKI MELAN.IMG`)**: historical Windows CLI unpacker for `MELAN.IDX`/`MELAN.IMG`; not needed since we have the full spec verified directly.

## Earlier fan translation patch
- **`muriloX61/haruhi-tomadoi-translation`** (GitHub, 1.0 RC1, 2026-12-27):
  - Publicly listed AI-assisted English patcher for SLPS-25822. README notes menus/tutorials/minigames are only partially localized and credits remain Japanese; source code is in separate release assets, not in the git tree.
  - **Our plan:** Build a clean, complete translation independently from the unmodified Japanese dump (`rom.sha1`), covering all dialogue, menus, worktable, minigames, credits (D3), and graphics text (D5).
