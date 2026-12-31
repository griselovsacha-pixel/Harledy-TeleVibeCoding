import gzip
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock
from export_miniapp_emoji import decode, export


class Export(unittest.IsolatedAsyncioTestCase):
    async def test_tgs(self):
        st = SimpleNamespace(custom_emoji_id="42",file_id="file",file_size=45,
                             is_animated=True,is_video=False,needs_repainting=False)
        bot = AsyncMock()
        bot.get_custom_emoji_stickers.return_value = [st]
        raw = b'{"layers":[{}]}'
        bot.download.side_effect = lambda file_id,destination,timeout: destination.write(gzip.compress(raw))
        with TemporaryDirectory() as path:
            await export(bot,"42",Path(path))
            self.assertEqual((Path(path)/"42.json").read_bytes(),raw)
            with self.assertRaises(FileExistsError):
                await export(bot,"42",Path(path))
            with self.assertRaises(ValueError):
                await export(bot,"43",Path(path))

    def test_formats(self):
        st = SimpleNamespace(is_animated=False,is_video=False)
        self.assertEqual(decode(st,b"RIFF0000WEBP")[0],"webp")
        st.is_video = True
        self.assertEqual(decode(st,bytes.fromhex("1a45dfa3"))[0],"webm")
        with self.assertRaises(ValueError):
            decode(st,b"invalid")

    def test_external(self):
        st = SimpleNamespace(is_animated=True)
        with self.assertRaises(ValueError):
            decode(st,gzip.compress(b'{"layers":[{}],"assets":[{"p":"remote.png"}]}'))
