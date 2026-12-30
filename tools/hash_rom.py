"""Size, CRC32, MD5 and SHA-1 of files (for the README and patch notes): python -X utf8 tools/hash_rom.py FILE...
Files and digests run in parallel threads (hashlib and zlib release the GIL)."""
import hashlib
import sys
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def hashes(path):
    md5, sha1, crc = hashlib.md5(), hashlib.sha1(), 0
    with open(path, "rb") as f, ThreadPoolExecutor(3) as pool:
        while block := f.read(1 << 25):
            jobs = [pool.submit(md5.update, block), pool.submit(sha1.update, block)]
            crc = pool.submit(zlib.crc32, block, crc).result()
            for job in jobs:
                job.result()
    return f"{path}\n  size  {Path(path).stat().st_size}\n  crc32 {crc:08X}\n  md5   {md5.hexdigest()}\n  sha1  {sha1.hexdigest()}"


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as files:
        print("\n".join(files.map(hashes, sys.argv[1:])))
