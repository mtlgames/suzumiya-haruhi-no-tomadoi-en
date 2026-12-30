# Disc layout and archive formats

All formats below are **verified** directly against our dump (`rom.sha1`) and bonus CD (`SLPM-68020`).

## Main DVD (`SLPS-25822`)

2048-byte DVD-5 ISO (`2,991,357,952` bytes, ISO9660 + UDF 1.02). Verified with `iso9660.py list`:

| File | LBA | Bytes | Purpose |
|---|---:|---:|---|
| `SYSTEM.CNF` | 272 | 57 | `BOOT2 = cdrom0:\SLPS_258.22;1` |
| `SLPS_258.22` | 273 | 1,986,352 | Main EE R5900 ELF (unpacked) |
| `IOPRP310.IMG` | 1,243 | 278,353 | Sony IOP replacement image |
| `MELAN.MRX` | 1,379 | 237,008 | Bundle of 13 IOP `.irx` modules |
| `MELAN.IDX` | 1,495 | 685,216 | DFI virtual filesystem index for `MELAN.IMG` |
| `MELAN.IMG` | 1,830 | 2,966,616,064 | Sector-aligned data archive (20,589 files) |

- **No hardcoded disc LBAs in `SLPS_258.22` (verified):** 0 occurrences of any file's LBA as u32 in the ELF. `SLPS_258.22` opens `cdrom0:\MELAN.MRX;1` and `MELAN.IDX`/`MELAN.IMG` by filename (`0x00144170`).
- **Rebuild tool:** `tools/mkps2iso/` (v1.1.1) for DVD-5 with ISO9660 + UDF 1.02. `dumps2iso -o disc -x dvd.xml` reads the UDF names (lowercase `melan.idx` and `melan.img`). The generated XML preserves mastering dates, file order and 10,240 trailing dummy sectors. A direct rebuild with `mkps2iso` reproduces the original SHA-1 without any sector fixes.
- **Phase 3 test** — `python -X utf8 -m pytest -q tests/test_build.py` extracts a fresh disc, rebuilds DFI and its nested BIN/Packed members, remasters the DVD with the loose files (including `SLPS_258.22`) untouched, then checks the size and SHA-1. Only a verified image replaces `build/haruhi_identity.iso`.

## `MELAN.IDX` / `MELAN.IMG` (DFI v0x100) — verified

- **Header (16 bytes):**
  - `+0x00`: `b"DFI\x00"`
  - `+0x04`: `uint32 version` (`0x00000100`)
  - `+0x08..0x0F`: `0` (8 bytes)
- **Entry array (starts at `0x10`, 16 bytes each):**
  - `+0x00`: `uint16 type` (`0` = file, `1` = directory)
  - `+0x02`: `uint16 next_sibling_delta` (relative index to next sibling entry; `0` = last sibling in parent directory)
  - `+0x04`: `uint32 name_rel_off` (byte offset from *this entry's start* to its NUL-terminated ASCII name in the string pool)
  - `+0x08`: `uint32 sector` (2048-byte sector offset inside `MELAN.IMG`)
  - `+0x0C`: `uint32 size` (exact byte length of file; `0` for directories)
- **Verification:**
  - Main disc: 22,984 entries (2,395 directories, 20,589 files). All 22,984 entries walked cleanly; max sector end = `2,966,616,064` bytes == exact size of `MELAN.IMG`.
  - The first entry is `/`. Names follow the table in record order with no gaps. Zero-fill the end of the IDX to 16 bytes. IMG payloads follow the same order, zero-filled to 2048 bytes each. A directory points to the current sector and consumes none. The lone zero-byte file `sound/vc/012000` also consumes none (sector 530341).
  - Top-level directories in main `MELAN.IMG`: `2dbg/` (75), `bst/` (209), `effect/` (63), `ev_data/` (5), `event/` (2,580), `evg/` (312), `eyecatch/` (1), `font/` (3), `memorycard/` (3), `minigame/` (336), `panel/` (8), `qualify/` (2), `result/` (15), `sound/` (16,682: `.vag`, `.ads`, `.shb`, `.ses`), `sprite/` (96), `staffroll/` (15), `system/` (1), `title/` (14), `tutorial/` (140), `worktbl/` (25), `zz_movie/` (4 `.pss`).

## `MELAN.MRX` — verified

- `+0x00`: `uint32 count` (`13` on main disc)
- `+0x04`: `count` records of `(uint32 data_off, uint32 size, uint32 name_off)` (12 bytes each).
- Contains the 13 Sony/game IOP IRX modules (`adpcm_ads.irx`, `dbcman.irx`, `ds2u_s1.irx`, `libsd.irx`, `modhsyn.irx`, `modsesq.irx`, `sdrdrv.irx`, `sio2d.irx`, `sio2man.irx`, `skhsynth.irx`, `sksesq.irx`, `sksound.irx`, `mc2_s1.irx`). Unchanged by translation.

## Compression: `Packed\0\0`

- **Header (16 bytes):**
  - `+0x00`: `b"Packed\x00\x00"`
  - `+0x08`: `uint32 compressed_size` (exact length of zlib payload starting at `+0x10`)
  - `+0x0C`: `uint32 uncompressed_size`
  - `+0x10`: Standard zlib stream. All 614 top-level streams start with `78 DA`.
- The main DVD contains another 821 streams nested inside BINs. Use `zlib.compress(raw, 9)` except for the outer stream of `worktbl/wtmain.bin`, which requires **level 8** (1,043,998 compressed bytes). Level 9 produces 1,038,420 bytes with the same leading `78 DA`.

## `BIN` sub-archive container — verified

Used universally across `.bin`, `.dat`, `.ebg`, `.sgs`, `.msg`, `.btl`, `.fnt`, `.zlb` (after optional `Packed` decompression):
- `+0x00`: `uint32 num_entries`
- `+0x04`: `num_entries` pairs of `(uint32 offset, uint32 length)` (8 bytes each)
- The 7,384 recognized containers use a zero-padded header (`align16(4 + 8 * num_entries)`) and zero padding to 16-byte alignment after each subfile, including the last.
- Can be nested up to 3–4 levels deep (e.g., `event/ev*.bin` is `BIN(2)` where `[1]` is `BIN(2)` holding `(text_blob, u32_offset_table)`).

## Bonus CD (`SLPM-68020`, D7 assessment) — verified

PS2 CD-ROM (`MODE2/2352`, unpacked with `dumpsxiso`, `tools/mkpsxiso/` v2.30). Uses the exact same `DFI` / `Packed` / `BIN` / `TIM2` / `PSS` formats:
- `SLPM_680.20` (404,272 B): viewer executable; **no font and no dialogue engine**.
- `MELAN.IDX` (512 B): 18 entries (7 dirs, 11 files):
  - `odisk/sys.bin` (`Packed` -> `BIN(3)`): `sys[0]` = `896×1024` 8bpp menu atlas (3 menu choices: Hare Hare Yukai full-CG ED video, Promo Video, Digital Concept Art Gallery + `Press Start Button` + `次のページへ ○ / 終了 START`), `sys[1]` = 400 B layout table, `sys[2]` = `640×448` Banpresto logo.
  - `odisk/lib.bin` (`BIN(53)`): 53 `Packed` `640×448` TIM2 concept-art pages & section title cards (e.g. `lib[0]` = `ゲームイラストラフ集`).
  - `zz_movie/SH_Final_30fps_00_warui.pss` (41.03 MiB) and `zz_movie/pv.pss` (179.77 MiB): two promotional/ED videos.
  - `sound/` (2 BGMs, 3 SE banks, 1 `.ses`) and `system/debugfonts16.tm2`.
- **D7 conclusion:** Contains **zero scripted dialogue** — only 1 menu atlas (`odisk/sys.bin[0]`), ~5 section title cards in `odisk/lib.bin`, and 2 movies. Per D7, main game (`SLPS-25822`) is the sole focus of phases 2–9; the bonus CD is a clean, small optional second patch afterwards.
