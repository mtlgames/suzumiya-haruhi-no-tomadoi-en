"""Show the marker card in the PS2 BIOS using a tiny standalone EE launcher."""
import argparse
from pathlib import Path
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "work/qa/marker"


def launcher():
    # One ELF PT_LOAD. Ask the kernel to run the onboard Browser, with no disc.
    addr = 0x100000
    header = struct.pack("<16sHHIIIIIHHHHHH", b"\x7fELF\x01\x01\x01", 2, 8, 1, addr,
                         52, 0, 0x20924001, 52, 32, 1, 0, 0, 0)
    program = struct.pack("<8I", 1, 128, addr, addr, 128, 128, 7, 128)
    code = struct.pack("<10I", 0x3c040010, 0x34840040,  # a0 = rom0:OSDSYS
                       0x24050001, 0x3c060010, 0x34c60060,  # argc, argv
                       0x24030006, 0x0000000c,  # LoadExecPS2
                       0x24030004, 0x0000000c, 0)  # Exit on return
    code = code.ljust(64, b"\0") + b"rom0:OSDSYS\0".ljust(16, b"\0")
    code += b"Browser\0".ljust(16, b"\0") + struct.pack("<I", addr+80)
    return (header+program).ljust(128,b"\0") + code.ljust(128,b"\0")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", default="cardtitle")
    parser.add_argument("--buttons", default="900 -;6 circle;300 -;6 circle;500 -")
    args = parser.parse_args()
    out = BASE / args.name
    out.mkdir(parents=True, exist_ok=True)
    elf = out / "browser.elf"
    elf.write_bytes(launcher())
    route = out / "route.txt"
    route.write_text("\n".join(args.buttons.split(";"))+"\n", encoding="ascii")
    subprocess.run([ROOT/"tools/pcsx2-headless/pcsx2-headless.exe", elf, "--out",out,
                    "--bios", ROOT/"tools/bios/ps2-0230j-20080220.bin",
                    "--memcard", BASE/"savefile/memcard1.ps2", "--timeout","900",
                    "--route",route, "--shot-every","100"], check=True)
