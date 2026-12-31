"""Export one authorized custom emoji during build. Never expose token URLs."""
import argparse
import asyncio
import gzip
import io
import json
import os
from pathlib import Path
import re


def decode(st, raw):
    if not raw or len(raw) > 2_000_000:
        raise ValueError("file size")
    if st.is_animated:
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
            data = stream.read(4_000_001)
        if len(data) > 4_000_000:
            raise ValueError("TGS exceeds local limit")
        doc = json.loads(data)
        if not isinstance(doc, dict) or not doc.get("layers") or doc.get("fonts"):
            raise ValueError("unsupported TGS")
        if any(a.get("p") or a.get("u") for a in doc.get("assets", [])):
            raise ValueError("external assets")
        return "json", data
    if st.is_video and raw.startswith(bytes.fromhex("1a45dfa3")):
        return "webm", raw
    if not st.is_video and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "webp", raw
    if not st.is_video and raw.startswith(bytes.fromhex("89504e470d0a1a0a")):
        return "png", raw
    raise ValueError("unsupported format")


async def export(bot, eid, folder):
    if not re.fullmatch("[0-9]{1,20}", eid):
        raise ValueError("invalid ID")
    items = await bot.get_custom_emoji_stickers(custom_emoji_ids=[eid])
    st = next((x for x in items if x.custom_emoji_id == eid), None)
    if not st or (st.file_size or 0) > 2_000_000:
        raise ValueError("unavailable or oversized")
    data = io.BytesIO()
    await bot.download(st.file_id, destination=data, timeout=15)
    ext, raw = decode(st, data.getvalue())
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{eid}.{ext}"
    with path.open("xb") as out:
        out.write(raw)
    print(path, "needs_repainting=", bool(st.needs_repainting))


async def main():
    from aiogram import Bot
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("id")
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    async with Bot(os.environ["BOT_TOKEN"]) as bot:
        await export(bot, args.id, args.folder)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as exc:
        raise SystemExit(f"Export failed ({type(exc).__name__}). Check ID, token, format and output path.") from None
