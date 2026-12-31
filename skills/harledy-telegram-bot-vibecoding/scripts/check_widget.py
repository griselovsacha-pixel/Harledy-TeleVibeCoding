"""Check documented size limits. This is not a Telegram renderer."""
from pathlib import Path
import argparse
import zlib

def check(raw):
    raw.decode("utf-8")
    compressed = len(zlib.compress(raw,9))
    if not 1 <= len(raw) <= 32768 or compressed > 4096:
        raise ValueError(f"Widget size {len(raw)} / {compressed} exceeds 1..32768 / 4096")
    return len(raw), compressed

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("file",type=Path)
    parser.add_argument("--query",action="append",default=[])
    args=parser.parse_args()
    print("UTF-8, zlib-9",check(args.file.read_bytes()))
    for data in args.query:
        if not 1 <= len(data.encode()) <= 64:
            parser.error("Expected query of 1..64 bytes")
