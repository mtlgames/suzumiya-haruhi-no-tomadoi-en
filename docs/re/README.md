# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| - | none yet: phase 1 writes the first ones | - |

## First look at the discs (phase 0)

Main disc (`iso9660.py list`; LBA, bytes; verified):

| File | LBA | Size |
|---|---|---|
| `SYSTEM.CNF` | 272 | 57 |
| `SLPS_258.22` | 273 | 1,986,352 |
| `IOPRP310.IMG` | 1243 | 278,353 |
| `MELAN.MRX` | 1379 | 237,008 |
| `MELAN.IDX` | 1495 | 685,216 |
| `MELAN.IMG` | 1830 | 2,966,616,064 |

- `MELAN.IDX` starts with `DFI\0` (verified). Guess: the file index of `MELAN.IMG`, 16-byte records; the names seem to
  sit near 0x59C5B-0x59C80 from some base, since the third word of the first records points there.
- `MELAN.IMG` starts with a small offset table, then an uncompressed `TIM2` picture at 0x30 (verified).
- `MELAN.MRX` starts with a count (13) and offset/size/name-offset triples (verified as bytes). Guess: the IRX modules.
- The bonus CD (SLPM-68020) has the same four kinds of file with its own `SLPM_680.20` (verified with `dumpsxiso`):
  a small second sample of the same formats (its `MELAN.IDX` is 512 bytes).
