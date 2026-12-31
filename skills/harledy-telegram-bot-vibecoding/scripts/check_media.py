"""Check common TGS and WebM sticker constraints locally. Use trusted local files."""
import gzip
import json
from pathlib import Path
import subprocess
from fractions import Fraction


def check(path, emoji=False):
    size = path.stat().st_size
    if path.suffix.lower() == ".tgs":
        if size > 64*1024:
            raise ValueError("TGS > 64 KiB")
        with gzip.open(path) as src:
            data = src.read(4_000_001)
        if len(data)>4_000_000:
            raise ValueError("local unpack limit")
        doc = json.loads(data)
        if (doc["w"],doc["h"]) != (512,512) or doc["fr"] != 60 or not 0 < doc["op"]-doc["ip"] <= 180:
            raise ValueError("TGS canvas, frame rate or duration")
    elif path.suffix.lower() == ".webm":
        if size > 256*1024:
            raise ValueError("WebM > 256 KiB")
        raw = subprocess.check_output(["ffprobe","-v","error","-protocol_whitelist","file",
            "-f","matroska","-show_streams","-show_format","-of","json",str(path.resolve())], timeout=8)
        meta = json.loads(raw)
        streams = meta["streams"]
        if len(streams)!=1 or streams[0]["codec_name"]!="vp9":
            raise ValueError("expected one VP9 stream")
        video = streams[0]
        dim = video["width"], video["height"]
        if (dim != (100,100) if emoji else max(dim)!=512):
            raise ValueError("WebM dimensions")
        if not 0 < Fraction(video["avg_frame_rate"]) <= 30 or not 0 < float(meta["format"]["duration"]) <= 3:
            raise ValueError("WebM frame rate or duration")
    else:
        raise ValueError("choose .webm or .tgs")


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("path",type=Path)
    p.add_argument("--emoji",action="store_true")
    args = p.parse_args()
    try:
        check(args.path,args.emoji)
    except (OSError, EOFError, ValueError, TypeError, KeyError, ArithmeticError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"Check failed: {exc}")
    print("Basic checks passed. Preview the loop and validate with Telegram.")
