"""Fast code searches on the original ELF (work/disc/SLPS_258.22), without disassembling it again each time.

    codegrep.py calls ADDR ..      jal/j sites and pointer words for each address, with the enclosing function start
    codegrep.py imm VALUE ..       instructions whose low 16 bits are VALUE (ori/addiu/slti ..)
"""
import struct
import sys
from pathlib import Path

ELF = Path(__file__).resolve().parents[2] / "work/disc/SLPS_258.22"
BASE = 0xFFF80
END = 0x2C6000  # end of code


def words():
    data = ELF.read_bytes()
    n = (len(data) - 0x80) // 4
    return struct.unpack_from(f"<{n}I", data, 0x80)


def start(w, i):
    """Function start: the word after the previous `jr ra` and its delay slot, past the nops."""
    j = i
    while j > 2 and w[j-2] != 0x03E00008:
        j -= 1
    while w[j] == 0:
        j += 1
    return 0x100000 + 4*j


def main(kind, *args):
    w = words()
    for arg in args:
        v = int(arg, 16)
        print(f"== {v:X}")
        for i, x in enumerate(w):
            a = 0x100000 + 4*i
            if kind == "calls":
                if x == v:
                    print(f"  ptr {a:06X}")
                elif x >> 26 in (2, 3) and (x & 0x3FFFFFF) << 2 == v:
                    print(f"  {'j  ' if x >> 26 == 2 else 'jal'} {a:06X} in {start(w, i):06X}")
            elif a < END and x & 0xFFFF == v and x >> 26 in (8, 9, 10, 11, 12, 13, 14):
                print(f"  {a:06X} in {start(w, i):06X}")


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("calls", "imm"):
        sys.exit(__doc__)
    main(*sys.argv[1:])
