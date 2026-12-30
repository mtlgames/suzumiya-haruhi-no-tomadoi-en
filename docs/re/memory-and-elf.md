# ELF layout, memory map, free space, and debug hooks (`SLPS_258.22`)

All addresses are **verified** by ELF header parsing and MIPS R5900 disassembly (`disasm.py`).

## ELF header and segments (`SLPS_258.22`, 1,986,352 bytes)

- Entry point (`crt0`): `0x00100008`
- `PH[0]` (PT_LOAD, RWX): `p_offset = 0x80`, `p_vaddr = 0x00100000`, `p_filesz = 0x1E4D00` (`0x00100000..0x002E4D00`), `p_memsz = 0x23A900` (`0x00100000..0x0033A900`).
  - Mapping formula: `vaddr = file_off + 0x000FFF80` (`file_off = vaddr - 0x000FFF80`).
- `PH[1]` (PT_LOAD, RW, empty): `p_offset = 0x1E4D80`, `p_vaddr = 0x0033A900`, `p_filesz = 0`, `p_memsz = 0`.
- `crt0` (`0x0010011C..0x00100210`):
  - Zeroes BSS `0x002E4D00..0x0033A900`.
  - Sets `$gp = 0x002EC7F0` (`0x002F0000 - 0x3810`).
  - `SetupThread` (`syscall 0x3C`): stack base `0x01F80000`, stack size `0x00080000` (512 KiB, top at `0x02000000`).
  - `SetupHeap` (`syscall 0x3D`): heap start `0x0033A900` (`lui $a0, 0x34; addiu $a0, $a0, -0x5700`), size `-1` (up to stack).
  - Calls `main` at `0x00143C30`.

## Free space plan — verified

- **NOT free space:** The 6,988-byte zero run inside `PH[0]` at `0x002C695C..0x002C84A8` (`file 0x1C69DC..0x1C8528`) has **23 verified code references** (`0x0011FD88..0x00120B08`) — it is live initialized data and must NOT be touched.
- **Verified clean free space for Phase 5+ code/tables/relocated ELF strings:**
  - Populate the existing empty `PH[1]` at `vaddr = 0x0033A900` (e.g., `64 KiB`: `0x0033A900..0x0034A900`, appended to `SLPS_258.22` before section headers) AND bump the `SetupHeap` start address at `0x001001D0..0x001001D8` from `0x0033A900` to `0x00350000` (leaving safe headroom past the new segment).
  - Real-hardware safe (loaded directly by PS2 OS `LoadExecPS2` / PCSX2 ELF loader before `crt0` runs; BSS zero loop at `0x0010011C..0x00100128` stops at `0x0033A900`, so `PH[1]` at `>= 0x0033A900` is never zeroed!).

## Key subsystems and Phase 2 debug-tool leads

- **Named game-mode process descriptors (`0x002E4B10..0x002E4CF0` in `.sdata`):**
  Pairs of `(func_ptr, name_str_ptr)` covering every major screen/mode:
  - `0x0023FE30` `mc_boot_check_proc`
  - `0x00242BB0` `mc_save_proc`
  - `0x00245350` `mc_ending_save_proc`
  - `0x00248580` `mc_load_proc`
  - `0x0024D950` `eye_catch_proc`
  - `0x002531D0` `mg_lslg`
  - `0x00266180` `bumper_enter`
  - `0x0026CB40` `option_enter`
  - `0x0028B280` `gallery`
  - `0x0028F6E0` `staffroll_proc`
  - `0x00294690` `title_enter`
  - `0x0029DC30` `mode_event`
  - `0x0029E0D0` `mode_movie`
  - `0x0029E190` `mode_minigame`
  - `0x002B3610` `eye_catch_progress_proc`
  - `0x002B5EE0` `ev_status`
  - `0x002BB490` `eye_catch_panel_proc`
  - `0x002BFFB0` `allclear`
- **Leftover `eventDebugMode` (`0x001596C0`, called from `0x00154CA4`):**
  - Renders debug overlays (`MEMORY`, `SCRIPT`, `G_VARIABLE`, `L_VARIABLE`, `BSTCHAR`, `BG`, `CAMERA`, `WINDOW`, `SPRITE`, `EVG`, `PARTICLE`, `SCREEN EFFECT`, `ACTION EVENT`, `GIRL PARAM`, `MODEL`, `VOICE`) using `system/debugfonts16.tm2` (`0x0013C750`). Strong lead for Phase 2 scene/event warping and state inspection.
- **DFI file loader:** `0x00144170` loads `MELAN.IDX`; `0x00138800` / `0x00138510` query file size and read files by virtual path (`/Melan/cdimg/melan/...`).
- **Event loader:** `0x0025FE04` formats `/Melan/cdimg/melan/event/ev...` (also referenced at `0x002DB9C0`, `0x002DE310`, `0x002E18F0`).
