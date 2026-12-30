# Debug tool, warps, string viewer, and save layout (`SLPS_258.22`)

All addresses and formats below are **verified** by MIPS R5900 disassembly and live `pcsx2-headless` runs against the dump in `rom.sha1`.

## Entry point & one-command verification

```sh
python -X utf8 tools/debug/regen.py [ISO] [--jobs 4] [--resume]
```

Default ISO is the original disc (`rom/Suzumiya Haruhi no Tomadoi (Japan).iso`); pass `build/haruhi_en.iso` after engine, font, or graphics edits to regenerate all savestates in `work/states/` from cold boot, verify every edited stress save loads cleanly (`--sav-cases`), and verify the string viewer.

## Mode dispatcher & warp mechanism (`tools/debug/warp.lua`)

- **`PROC_MANAGER` (`0x001791E0..0x0017956C`):**
  - `*(0x002E5064)` (`-0x778C($gp)`) holds `ProcManager*`; `pm = *(*(0x002E5064))`.
  - `pm + 0x4C`: queued next mode descriptor pointer.
  - `pm + 0x50`: **currently active mode descriptor pointer** (`0x002E4xxx`).
  - `pm + 0x54`: active mode process handle (`proc`); on mode exit (`0x001792F0`), `proc + 0x4C..0x58` are copied to `pm + 0x5C..0x68` (read by `GetModeArg(idx)` at `0x00179540`).
  - **`ChangeMode(desc_ptr)` (`0x001794E0`):** at boot, `mainloop_boot` (`0x002E4898`) -> `mc_boot_check_proc` (`0x002E4B10`) -> `bumper_enter` (`0x002E4BC0`, frame ~441).
  - `warp.lua` intercepts `ChangeMode` when `$a0 == 0x002E4BC0` (`bumper_enter`), replaces `$a0` with any target mode descriptor, writes optional mode args into `proc + 0x4C..0x54` and `pm + 0x5C..0x64`, and optionally updates `GameState` / `SystemData` before the target mode starts.

### Complete mode descriptor table (`.sdata`, `0x002E4898..0x002E4CE0`)

| Descriptor | Function | Name | Notes |
|---|---|---|---|
| `0x002E4BC0` | `0x00266180` | `bumper_enter` | Opening disclaimer card |
| `0x002E4C60` | `0x00294690` | `title_enter` | Title screen & top menu |
| `0x002E4BD8` | `0x0026CB40` | `option_enter` | Options screen |
| `0x002E4C38` | `0x0028B280` | `gallery` | Gallery (Album / Movies / Clear Games) |
| `0x002E4B18` | `0x00242BB0` | `mc_save_proc` | Memory card save screen |
| `0x002E4B20` | `0x00245350` | `mc_ending_save_proc` | Ending save screen |
| `0x002E4B28` | `0x00248580` | `mc_load_proc` | Memory card load screen |
| `0x002E4B40` | `0x0024D950` | `eye_catch_proc` | Interval eyecatch menu |
| `0x002E4CB8` | `0x002B3610` | `eye_catch_progress_proc` | Game progress overview |
| `0x002E4CD8` | `0x002BB490` | `eye_catch_panel_proc` | Completion preview panels |
| `0x002E4CC8` | `0x002B5EE0` | `ev_status` | SOS Brigade member status |
| `0x002E4C50` | `0x0028F6E0` | `staffroll_proc` | Ending staffroll credits |
| `0x002E4CE0` | `0x002BFFB0` | `allclear` | All-clear bonus screen |
| `0x002E4C78` | `0x0029DC30` | `mode_event` | Event scripts + worktable + weekly result |
| `0x002E4C80` | `0x0029E0D0` | `mode_movie` | PSS movies (`arg0`: `0`=OP, `1`=ED) |
| `0x002E4C88` | `0x0029E190` | `mode_minigame` | Dispatcher (`arg0=1..6`, `arg1=1` good / `0` bad, `arg2=sub`) |
| `0x002E4A48` | `0x001E6ED0` | `mg_rpg` | Minigame 1: RPG (`mg_rpg_good` `4A50`, `mg_rpg_bad` `4A58`) |
| `0x002E4AA0` | `0x00206340` | `srpg_proc` | Minigame 2: Super SOS Taisen / Musou |
| `0x002E4AF0` | `0x0021A050` | `pslg_proc` | Minigame 3: Raising sim (`arg2`: `1`=Haruhi, `2`=Mikuru, `3`=Yuki) |
| `0x002E4A20` | `0x001CC160` | `mg_board` | Minigame 4: Board game |
| `0x002E4A28` | `0x001CC880` | `mg_card_good` | Minigame 5: Card battle (good) |
| `0x002E4A30` | `0x001CC920` | `mg_card_bad` | Minigame 5: Card battle (bad) |
| `0x002E4B68` | `0x002531D0` | `mg_lslg` | Minigame 6: Love story sim |

### Event scheduler, Worktable, and Weekly Result (`0x00185440`)

- Inside `mode_event`, the event scheduler `0x00185440` receives the next event ID in `0x38($sp)` at `0x0018548C`:
  - `0..910000`: loads `/Melan/cdimg/melan/event/ev%06d.bin` via `Event_Load` (`0x001544A0`).
  - `999995` (`0x000F423B`): ending sequence (`mode_movie` -> `staffroll_proc` -> `bumper_enter`).
  - `999997` (`0x000F423D`): `eye_catch_proc`.
  - `999998` (`0x000F423E`): **Weekly Result** (`0x00201900`; live object pointer at `0x002E51D8`).
  - `999999` (`0x000F423F`): **Worktable chalkboard** (`0x0018E850`; live object pointer at `0x002E5098`).
  - `1000000` (`0x000F4240`): `mode_minigame`.
  - `1000001` (`0x000F4241`): `mode_movie`.
- `warp.lua` supports `SCENE='ev_<NNNNNN>'`, `SCENE='str_<NNNNNN>_<IDX>'`, `SCENE='mode_<HEX4>'`, and named scenes in `tools/debug/scenes.tsv`.

## String viewer (`tools/debug/viewer.lua`)

- **`EventMsg_SetString` (`0x00171650`):** `a1 = EventTextTable { u32 valid, u32 *offsets, u16 *blob }`, `a2 = msg_box`, `a3 = str_idx`. Writes string pointer into `msg_box + 0x14`.
- **`EventMsg_Draw` (`0x001717B0`):** draws `0..(msg_box->0x1C - 1)` glyphs from `*(msg_box + 0x14)` when `*(msg_box + 0x20) != 0`.
- `tools/debug/viewer.lua` boots cold into `ev110001` (or any `EVENT_ID`), captures `tbl` and `box` on `EventMsg_SetString`, waits for `EventMsg_Draw` to go live, then swaps `box + 0x14` (either from `tbl` by `IDS='0,1,2,...'` or from arbitrary `u16` glyph hex streams in `PLAYLIST` written to `0x01F78000`), sets `box + 0x1C = len` for instant display, logs `TEXT <id>` for `textcover.py`, and shoots each string in the game's real box.

## Save file format & editor (`tools/debug/mc.py`, `tools/debug/save.py`)

Memory card directory: `/BISLPS-25822HARUHI/` (`icon.sys`, `static.ico`, `BISLPS-25822HARUHI`).
No checksum is applied to `BISLPS-25822HARUHI` (`0x37C70` = **228,464 bytes**; verified against `0x0024B230..0x0024B6E0`, `0x00242980`, `0x00248090`, and live cold-boot loading of edited `.ps2` memory cards with Sony Hamming page ECC recomputed by `mc.py`):

| File Offset | Size | RAM Mirror | Contents |
|---|---:|---|---|
| `0x00000` | `0x1E0` | `mc_buf + 0x0` | 30 × 16-byte slot headers (`+0x00..0x07` timestamp, `+0x08` u32 `used`, `+0x0C` u8 `week*7+day`, `+0x0D` in slot 0 = last slot) |
| `0x001E0` | `0x590` | `*(0x002E5370)` (`0x584` B) | System data: `+0x08..0x17` 109-bit CG album unlock mask, `+0x18..0x2F` 6 × 4-byte minigame clear flags, `+0x30` movie mask (`0x01` OP, `0x02` ED), `+0x40` playthrough/clear count |
| `0x00770` | `30 × 0x1D80` | `*(0x002E5080)` (`0x1D7C` B) | 30 game-state slots: `+0x00` cycle, `+0x01` phase, `+0x02` week (`0..3`), `+0x03` day (`0..6`), `+0x04` time-of-day, `+0x08` u32 points (default `2000`), `+0x1B0` 12 × `0x18` B character stats, `+0x2D0` 5 × 32 × `s16` genre/panel progress, `+0x550` 4 × 6 × `0x40` B worktable schedule, `+0xB50` `0xF00` B task/panel slots |
