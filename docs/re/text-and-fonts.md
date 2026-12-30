# Text encoding, fonts, control codes, renderers, and text inventory

All items below are **verified** by decoding real game files, rendering the TIM2 font sheets, and disassembling `SLPS_258.22`.

## Custom 16-bit glyph-index encoding

Nearly all in-game text uses **little-endian `uint16` glyph indices** into two Shift-JIS-derived character tables shipped directly inside `worktbl/wtfont.bin` (`Packed` -> `BIN(3)`):

1. **`cs2` (Main font — `font/font.bin`, `font/mgfont01b.fnt`, `font/mgfont01g.fnt`):**
   - `worktbl/wtfont.bin[2]` is a CP932 text file (`80` lines × `28` chars, last line `10` chars = **2,222** base characters, indices `0x0000..0x08AD`).
   - `font/font.bin[1]` contains **40 additional glyphs** (`0x08AE..0x08D5`, indices `2222..2261`), verified by visually reading `font/font.bin[1]` and cross-checking against `event/ev000009.bin` (a developer font-test script), `event/ev200612.bin` (`2222` = `禄`), `event/ev404305.bin` (`2257` = `紆`), and `staffroll/staffroll.msg` (36 staff kanji, e.g., `2225` = `＜` in `＜角川スニーカー文庫・刊＞`):
     - `2222..2261`: `禄池京＜刊鷹朋會垣仁薫蟻靖紘橘嶋耕爾貞佑轟隆灘俊宏佳肇桐澤塚怜菱茂杖停紆浜稲也琢`
   - Total `cs2` glyphs: **2,262** (`0..2261`).
   - Indices `0x0000..0x0057` already include punctuation, fullwidth digits `０-９` (`0x1A..0x23`), fullwidth `Ａ-Ｚ` (`0x24..0x3D`), and fullwidth `ａ-ｚ` (`0x3E..0x57`). Space is `0x0000` (`　`).
2. **`cs1` (Worktable small font — `worktbl/wtfont.bin[0]`):**
   - `worktbl/wtfont.bin[1]` is a CP932 text file (`42` lines × `32` chars, last line `28` chars = **1,340** characters, indices `0x0000..0x053B`).
   - **Verified:** `cs1` and `cs2` are **identical for indices `0..276`** (all punctuation, `0-9`, `A-Z`, `a-z`, hiragana, katakana) and diverge at index `277` (`cs1[277]='戸'`, `cs2[277]='，'`).
   - Used by `result/result_workname2.dat`, `worktbl/workwin2.bin[0..17]`, and the first two string fields of each `worktbl/worklist.bin[10]` record.
3. **Shift-JIS (one live string):**
   - `SLPS_258.22` at `0x002DF3A0` (`file 0x1DF420`): `涼宮ハルヒの戸惑` (PS2 Memory Card `icon.sys` save title, referenced from `0x0024AFF0`).

## Control codes (`>= 0x8000`) — verified

Scanned across all 2,579 `event/ev*.bin` files and all non-event text containers:
- `0x8000`: **String terminator** (0 args).
- `0x8001`: **Newline** (0 args).
- `0x8004`: **4-digit / variable insertion** (verified in `EventMsg_Draw` at `0x001718E0`; draws 4 glyph codes from `$a0` parameter buffer).
- No other `>= 0x8000` codes exist in any of the 2,579 `event/ev*.bin` files (`0x8000`: 28,840; `0x8001`: 26,316).

## Font assets (all TIM2, verified)

| File | Layout | Cell (W×H) | Grid / Page | Palette | Used by |
|---|---|---:|---|---|---|
| `font/font.bin` | `BIN(2)` × `512×1024` 4bpp | `18×22` | `28×46 = 1288`/page (2 pages) | 16-col RGBA32 | Main dialogue, menus, staffroll, memory card, options, results, minigames |
| `font/mgfont01b.fnt` | `BIN(2)` × `512×1024` 4bpp | `18×22` | `28×46 = 1288`/page (2 pages) | 16-col RGBA32 | Minigames ("bad"/retro style variant; same `cs2` grid) |
| `font/mgfont01g.fnt` | `BIN(2)` × `512×1024` 4bpp | `18×22` | `28×46 = 1288`/page (2 pages) | 16-col RGBA32 | Minigames ("good" style variant; same `cs2` grid) |
| `worktbl/wtfont.bin[0]` | `512×1024` 4bpp (inside `Packed`) | `16×20` | `32×51` (1 page, 42 rows used) | 16-col RGBA32 | Worktable task list (`workwin2`, `worklist[10]`, `result_workname2`) |
| `minigame/rpg/bad.bin[4][0]` | `512×256` 4bpp | `16×16` (guess) | 1 page (`0..276` kana/ASCII) | 16-col RGBA32 | Retro ("bad") RPG minigame |
| `system/debugfonts16.tm2` | `256×128` 4bpp | `16×16` | ASCII debug font | 16-col RGBA32 | `DebugPrint` (`0x0013C750`) |

## Text renderers in `SLPS_258.22` — verified

All renderers emit 20-byte `SpriteDesc` structs (`{tex_ptr, u0, v0, u1, v1, draw_w, draw_h, pad}`) to the shared GS quad submitter `0x00134C00`:
- **`EventMsg_Draw` (`0x001717B0`)** + **`EventMsg_Step` (`0x00171700`)**: Event dialogue typewriter & drawing. Advances X by `FontObj->glyph_w (0x3A) + spacing (4($s0))` (`18 + spacing`), Y by `FontObj->glyph_h (0x3C) + line_spacing (6($s0))`. Clean hook point for proportional VWF!
- **Other `EventMsg` / UI box renderers (`0x00171C80`, `0x00171EC0`, `0x001734F0`, `0x00173820`, `0x001541C0`):** Backlog, choice/overlay, and line-measurement routines using the same `0x8000`/`0x8001` loop.
- **`FontObj` / `InnerFont` (`0x001A5F70..0x001A74A8`, `0x001AD690..0x001ADFB0`):** Shared font object (`FontObj_InitDefault 0x001A7370` -> 9 callers; `FontObj_InitFromBuf 0x001A73F0` -> 4 callers; `FontObj_SetMetrics 0x001A6EA0(w=18, h=22, cols=28, per_page=1288)`). Used by minigames and UI screens.
- **`WTFont` (`0x001A7590..0x001A7FA0`):** Worktable & UI sprite-array renderer (`WTFont_BuildSprites 0x001A78F0` -> `WTFont_BuildOne 0x001A7B70` -> `WTFont_DrawSprites 0x001A7CB0`). Supports both `flag=0` (`font.bin`, 18×22, 28 cols) and `flag=1` (`wtfont.bin`, 16×20, 32 cols). Note: `WTFont_DrawSprites` computes `x = base_x + col * desc.w`, which will need an accumulator hook for proportional VWF.
- **Additional `0x8000`/`0x8001` loops:** `0x0019DFF0` (worktable/panel) and `0x001D5890` (called from `0x002A0628`).

## Complete text source inventory & pointer formats — verified

| Source | Format & pointer layout | Charset | Approx. strings |
|---|---|---|---:|
| `event/ev*.bin` (2,579 files) | `BIN(2)`: `[0]` self-delimiting bytecode (`u16 op, u16 hw_len`; `op 0x00` = `(u16 spk_flags, u16 str_idx)`, `op 0x35` = floating intro text); `[1]` is `BIN(2)` of `(text_blob, u32_byte_ptrs)` | `cs2` | 35,212 ptrs |
| `worktbl/worklist.bin[10]` | Fixed `224 B` records (`1,322` recs): `+0x08` (`28 B` `cs1`), `+0x24` (`60 B` `cs1`), `+0x60` (`128 B` `cs2`) | `cs1` + `cs2` | 3,966 |
| `worktbl/worklist.bin[23]` | Fixed `128 B` records (`2` recs) | `cs2` | 2 |
| `worktbl/workwin2.bin[0..8]` (dup in `[9..17]`) | `32 B` header + `240 B` records (`212` recs × 2): `+0x14` (`20 B` `cs1` string) + `+0x28` (`10 × 20 B` **pre-baked `SpriteDesc` UVs**!) | `cs1` | 212 (×2) |
| `worktbl/workwin2.bin[18]` | Records with `cs2` strings (`unknown` etc.) + pre-baked `18×22` `SpriteDesc`s | `cs2` | ~209 (verify in Ph.4) |
| `staffroll/staffroll.msg` | `BIN(2)`: `[0]` text, `[1]` `u32` byte offsets (layout in `.pge`/`.rol`) | `cs2` | 306 |
| `memorycard/mc_dialog.bin` | `BIN(4)`: `[2]` text, `[3]` `u32` byte offsets | `cs2` | 133 |
| `memorycard/mc_screen.bin.gzx` | `Packed` -> `BIN(3)`: `[1]` text, `[2]` `u32` byte offsets | `cs2` | 161 |
| `eyecatch/ec_data.bin.gzx` | `Packed` -> `BIN(4)`: `[2]` text, `[3]` `u32` byte offsets | `cs2` | 7 |
| `title/optiontxt2.dat` | Fixed `64 B` records (`12` recs) | `cs2` | 12 |
| `result/paneltxt2.dat` | Fixed `64 B` records (`80` recs) | `cs2` | 80 |
| `result/result_workname2.dat` | Fixed `32 B` records (`162` recs) | `cs1` | 162 |
| `minigame/common/mg_roll_all.bin`, `pslg.bin`, `srpg.bin` | `BIN(2N)`: `(text, u32_ptrs)` pairs (minigame staffrolls: 20 + 6 + 2 pairs) | `cs2` | ~3,500 |
| `minigame/lslg/staffroll.bin`, `card/staffroll.bin`, `rpg/good\|bad.bin[1]`, `board/board_result[_b].dat` | Minigame staffroll `(text, u32_ptrs)` pairs (many duplicate `mg_roll_all.bin`) | `cs2` | (shared/dedupe) |
| `minigame/board/board_cs[_b].dat`, `board_place[_b].dat` | `BIN`: `(u32_ptrs, text)` pairs (even=ptrs, odd=text: `[28]/[29]`, `[30]/[31]`, `[32]/[33]`, `[34]/[35]`, etc.) | `cs2` | ~320 (×dups) |
| `minigame/card/battle_reg_good\|bad.zlb` | `Packed` -> `BIN(20)`: `[9]` text, `[10]` `u32` byte offsets | `cs2` | 15 (×2) |
| `minigame/lslg/lslg.bin` | `Packed` -> `BIN(10)`: `[1][2][0..1]` & `[2][2][0..5]` fixed-stride tables | `cs2` | ~50 |
| `minigame/srpg/good\|bad/srpg_sysdata.bin` | `BIN(8)`: `[0]/[1]`, `[2]/[3]`, `[4]/[5]` `(u32_ptrs, text)` + `[7]` `BIN(24)` dialogue scripts (`BIN(2)` like `event/`) | `cs2` | ~450 (×2) |
| `minigame/srpg/good\|bad/srpg_opening.bin.gzx` | `Packed` -> `BIN(3)`: `[0]` text, `[1]` `u32` byte offsets | `cs2` | 86 (×2) |
| `minigame/srpg/good\|bad/btlfacename.bin[.gzx]` | `BIN(3)`: `[1]` text, `[2]` `u32` byte offsets | `cs2` | 6 (×4) |
| `minigame/srpg/efv/srpg*.btl` (224 files) | `Packed` -> `BIN(6)`: `[3]` text, `[4]` `u32` byte offsets | `cs2` | 537 ptrs |
| `SLPS_258.22` (embedded ELF u16) | `0x002CCCD0..CF0` (4 places), `0x002DC0E0..CA48` (56 RPG battle lines, good+bad), `0x002DD1C0..D3B8` (16 RPG names, good+bad), `0x002DFA40..FBC8` / `0x002E01D0..0260` / `0x002E2A70..2B58` (LSLG names, blood types, profile confirm) | `cs2` | ~120 |
| `SLPS_258.22` (embedded SJIS) | `0x002DF3A0`: `涼宮ハルヒの戸惑` (Memory Card save title) | SJIS | 1 |

### Event speaker IDs (`event/ev*.bin` `op 0x00`, low byte) — verified
`0x00` Kyon, `0x01` Haruhi, `0x02` Mikuru, `0x03` Nagato, `0x04` Koizumi, `0x05` Tsuruya-san, `0x06` Taniguchi, `0x07` Kunikida, `0x08` CRS President / King, `0x09` Kyon's Sister, `0x0A` Demon Lord, `0x0B` Asakura, `0x0C` Narration, `0x0D` System/RPG Narration, `0x47..0x50` LSLG characters, `0x5A` Kyon (RPG), `0xFB/0xFD/0xFE` NPCs. High byte (`0x10`, `0x14`) carries display/box flags.
