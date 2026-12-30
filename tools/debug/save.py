"""Save editor for Suzumiya Haruhi no Tomadoi (PS2, SLPS-25822).

Operates on a game-written PS2 memory card (.ps2) containing BISLPS-25822HARUHI/BISLPS-25822HARUHI
(size 0x37C70 = 228,464 bytes; layout verified from SLPS_258.22 0x0024B230..0x0024B6E0):
  0x00000..0x001DF  Slot index table (30 slots * 16 B: +0x00..0x07 timestamp, +0x08 u32 used,
                    +0x0C u8 week*7+day, +0x0D u8 last_slot in slot 0)
  0x001E0..0x0076F  System data (0x584 B padded to 0x590 B; RAM *(0x002E5370)):
                    +0x08..0x17 CG unlock bitfield (109 CGs)
                    +0x18..0x2F 6 minigame unlock/clear flags (4 B each)
                    +0x30       Movie unlock bitmask (0x01=OP, 0x02=ED)
                    +0x40       Playthrough/clear count
  0x00770..0x37C6F  30 save slots * 0x1D80 B (0x1D7C B game state + 4 B pad; RAM *(0x002E5080)):
                    +0x00 u8 cycle, +0x01 u8 phase, +0x02 u8 week (0..3), +0x03 u8 day (0..6),
                    +0x04 u8 time_of_day, +0x08 u32 points, +0x1B0 12*0x18 char stats,
                    +0x2D0 5*32*s16 progress/genre, +0x550 4*6*0x40 worktable schedule,
                    +0xB50 0xF00 task/panel slots.

Usage:
    python -X utf8 tools/debug/save.py CARD.ps2 --info
    python -X utf8 tools/debug/save.py BASE.ps2 OUT.ps2 [--slot 0] [--week 3] [--day 5]
                                       [--points 9999] [--unlock-all] [--clears 3]
                                       [--max-progress] [--fill-slots]
"""
import argparse
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mc  # noqa: E402

SAVE_FILE = "BISLPS-25822HARUHI/BISLPS-25822HARUHI"
HDR_OFF = 0x00000
HDR_STRIDE = 0x10
NUM_SLOTS = 30
SYS_OFF = 0x001E0
SYS_SIZE = 0x584
SLOTS_OFF = 0x00770
SLOT_STRIDE = 0x1D80
SLOT_DATA_SIZE = 0x1D7C
EXPECTED_SIZE = SLOTS_OFF + NUM_SLOTS * SLOT_STRIDE  # 0x37C70 = 228,464


def slot_off(slot):
    if not (0 <= slot < NUM_SLOTS):
        raise ValueError(f"slot {slot} out of range 0..{NUM_SLOTS - 1}")
    return SLOTS_OFF + slot * SLOT_STRIDE


def inspect_save(buf):
    if len(buf) != EXPECTED_SIZE:
        raise ValueError(f"unexpected save size {len(buf):#x} (expected {EXPECTED_SIZE:#x})")
    cg_words = struct.unpack_from("<4I", buf, SYS_OFF + 0x08)
    mg_bytes = [buf[SYS_OFF + 0x18 + i * 4] for i in range(6)]
    movies = buf[SYS_OFF + 0x30]
    clears = buf[SYS_OFF + 0x40]
    print(f"Save size: {len(buf)} bytes ({len(buf):#x})")
    print(f"System: clears={clears} movies=0x{movies:02x} cgs={[hex(w) for w in cg_words]} mg={[hex(b) for b in mg_bytes]}")
    used_count = 0
    for s in range(NUM_SLOTS):
        ho = HDR_OFF + s * HDR_STRIDE
        used = struct.unpack_from("<I", buf, ho + 8)[0]
        if used:
            used_count += 1
            day_idx = buf[ho + 0x0C]
            so = slot_off(s)
            cyc, phase, week, day, tod = struct.unpack_from("<5B", buf, so)
            (pts,) = struct.unpack_from("<I", buf, so + 8)
            print(f"  slot {s:2d}: used={used} hdr_day={day_idx} cyc={cyc} phase={phase} week={week} day={day} tod={tod} pts={pts}")
    if not used_count:
        print("  (no occupied save slots)")


def edit_save(buf, args):
    if len(buf) != EXPECTED_SIZE:
        raise ValueError(f"unexpected save size {len(buf):#x} (expected {EXPECTED_SIZE:#x})")
    out = bytearray(buf)

    if args.unlock_all:
        # Unlock all 109 CGs
        struct.pack_into("<4I", out, SYS_OFF + 0x08, 0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF, 0x00001FFF)
        # Unlock all 6 minigames (Good + Bad cleared + sub-bits)
        for i in range(6):
            out[SYS_OFF + 0x18 + i * 4] = 0x7F
            out[SYS_OFF + 0x18 + i * 4 + 1] = 0xFF
        # Unlock OP + ED movies
        out[SYS_OFF + 0x30] = 0x03

    if args.clears is not None:
        out[SYS_OFF + 0x40] = args.clears & 0xFF

    # Find an occupied base slot to clone if target slot is empty or --fill-slots is requested
    src_slot = args.slot
    if struct.unpack_from("<I", out, HDR_OFF + src_slot * HDR_STRIDE + 8)[0] == 0:
        for s in range(NUM_SLOTS):
            if struct.unpack_from("<I", out, HDR_OFF + s * HDR_STRIDE + 8)[0] != 0:
                src_slot = s
                break
        else:
            raise ValueError("base save has no occupied slot; save in-game at least once first")

    base_hdr = bytes(out[HDR_OFF + src_slot * HDR_STRIDE : HDR_OFF + (src_slot + 1) * HDR_STRIDE])
    base_data = bytes(out[slot_off(src_slot) : slot_off(src_slot) + SLOT_STRIDE])

    def apply_slot(s, week_ov=None, day_ov=None):
        ho = HDR_OFF + s * HDR_STRIDE
        so = slot_off(s)
        if struct.unpack_from("<I", out, ho + 8)[0] == 0:
            out[ho : ho + HDR_STRIDE] = base_hdr
            out[so : so + SLOT_STRIDE] = base_data
        week = week_ov if week_ov is not None else (args.week if args.week is not None else out[so + 2])
        day = day_ov if day_ov is not None else (args.day if args.day is not None else out[so + 3])
        out[so + 2] = week & 0xFF
        out[so + 3] = day & 0xFF
        if args.time is not None:
            out[so + 4] = args.time & 0xFF
        if args.points is not None:
            struct.pack_into("<I", out, so + 8, args.points)
        if args.max_progress:
            # Fill genre/progress s16 table (+0x2D0..+0x40F) and character stats (+0x1B0..+0x2CF) safely
            for c in range(1, 12):
                struct.pack_into("<hh", out, so + 0x1B0 + c * 0x18 + 0x14, 100, 100)
            for g in range(5):
                for j in range(10):
                    struct.pack_into("<h", out, so + 0x2D0 + g * 0x40 + j * 2, 100)
        # Update slot header day index (week * 7 + day) and used flag
        struct.pack_into("<I", out, ho + 8, 1)
        out[ho + 0x0C] = (week * 7 + day) & 0xFF

    if args.fill_slots:
        for s in range(NUM_SLOTS):
            apply_slot(s, week_ov=(s // 7) % 4, day_ov=s % 7)
        # Re-apply explicit target slot values if requested
        apply_slot(args.slot)
    else:
        apply_slot(args.slot)

    out[HDR_OFF + 0x0D] = args.slot & 0xFF
    return bytes(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("card", help="input .ps2 memory card image")
    ap.add_argument("out", nargs="?", help="output .ps2 memory card image (omit with --info)")
    ap.add_argument("--info", action="store_true", help="inspect the save file on CARD")
    ap.add_argument("--slot", type=int, default=0, help="target save slot 0..29 (default: 0)")
    ap.add_argument("--week", type=int, help="week index 0..3")
    ap.add_argument("--day", type=int, help="day of week 0..6")
    ap.add_argument("--time", type=int, help="time-of-day byte (+0x04)")
    ap.add_argument("--points", type=int, help="u32 points (+0x08)")
    ap.add_argument("--clears", type=int, help="system playthrough/clear count")
    ap.add_argument("--unlock-all", action="store_true", help="unlock all gallery CGs, movies, and minigames")
    ap.add_argument("--max-progress", action="store_true", help="set high character stats and panel progress")
    ap.add_argument("--fill-slots", action="store_true", help="populate all 30 save slots (stress test)")
    args = ap.parse_args(argv)

    card = mc.Card(args.card)
    if SAVE_FILE not in card.files():
        sys.exit(f"{args.card}: missing {SAVE_FILE} (found: {sorted(card.files())})")
    buf = card.read(SAVE_FILE)
    if args.info:
        inspect_save(buf)
        return 0
    if not args.out:
        ap.error("OUT path required unless --info is given")
    edited = edit_save(buf, args)
    card.write(SAVE_FILE, edited)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    card.save(args.out)
    print(f"wrote {args.out} ({len(edited)} bytes in {SAVE_FILE})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
