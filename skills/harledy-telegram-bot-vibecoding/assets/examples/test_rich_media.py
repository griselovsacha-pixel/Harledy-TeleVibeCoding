import unittest
from unittest.mock import AsyncMock
from aiogram.types import Message, Sticker, FSInputFile
from aiogram.methods import SendRichMessage
from aiogram import Bot
from rich_media import inspect_message, codepoints, resolve, tag, media_card, collector

def message(**data):
    return Message.model_validate(dict(message_id=7,date=1,chat=dict(id=9,type="private"),**data))

def sticker():
    return Sticker(file_id="demo",file_unique_id="u",type="custom_emoji",width=100,height=100,
                   is_animated=True,is_video=False,custom_emoji_id="42",emoji="⭐")

class Media(unittest.IsolatedAsyncioTestCase):
    def test_unicode(self):
        self.assertEqual(codepoints("👩‍💻"),"U+1F469 U+200D U+1F4BB")
        self.assertEqual(inspect_message(message(text="❤️"))[1],[])
        self.assertTrue(collector(9))

    def test_entities(self):
        e=dict(type="custom_emoji",offset=3,length=1,custom_emoji_id="42")
        for data in [dict(text="🚀 ⭐",entities=[e]),dict(caption="🚀 ⭐",caption_entities=[e])]:
            lines,ids=inspect_message(message(**data))
            self.assertEqual(ids,["42"])
            self.assertTrue(lines[0].startswith("⭐"))
        self.assertEqual(inspect_message(message(sticker=sticker()))[1],["42"])

    def test_nested(self):
        rich=dict(blocks=[dict(type="paragraph",text=["A",dict(type="custom_emoji",
                  custom_emoji_id="42",alternative_text="⭐")])])
        self.assertEqual(inspect_message(message(rich_message=rich))[1],["42"])
        self.assertIn('emoji-id="42"',tag(sticker()))
        with self.assertRaises(ValueError):
            tag(None)

    async def test_batches(self):
        bot=AsyncMock()
        bot.get_custom_emoji_stickers.return_value=[sticker()]
        result=await resolve(bot,[str(i) for i in range(201)]+["42"])
        self.assertEqual(list(result),["42"])
        self.assertEqual(bot.get_custom_emoji_stickers.await_count,2)

    async def test_multipart(self):
        card=media_card(FSInputFile("a.jpg"),FSInputFile("b.gif"),sticker())
        request=SendRichMessage(chat_id=9,rich_message=card)
        self.assertEqual([b.type for b in card.blocks],["paragraph","photo","paragraph","animation","paragraph"])
        async with Bot("123:offline") as bot:
            files={}
            raw=bot.session.prepare_value(request.rich_message,bot=bot,files=files)
            self.assertEqual(len(files),2)
            self.assertEqual(raw.count("attach://"),2)
