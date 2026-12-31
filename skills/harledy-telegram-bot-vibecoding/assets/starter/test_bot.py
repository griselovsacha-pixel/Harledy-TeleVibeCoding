"""No credentials, database or network. Run with python -m unittest -v."""
import json
import unittest
from unittest.mock import AsyncMock
from aiogram import Bot, Dispatcher
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import Update, Sticker
from bot import router, resolve_icon, referral, snapshot, DOC
from zlib import compress

USER = {"id":21,"is_bot":False,"first_name":"<Ann&>"}
CHAT = {"id":21,"type":"private"}
MSG = {"message_id":4,"date":1700000000,"chat":CHAT,
       "from":{"id":123,"is_bot":True,"first_name":"Class"}}
ROW = dict(uid=21,code="a"*16,points=6,qualified=1,joined=3,indirect=1)


class Offline(unittest.IsolatedAsyncioTestCase):
    async def test_dispatch(self):
        calls = []
        class LocalBot(Bot):
            async def __call__(self, method, request_timeout=None):
                calls.append(method)
                if method.__api_method__ == "sendWidget" and self.failure:
                    raise TelegramBadRequest(method=method, message=self.failure)
                return True
        dp = Dispatcher()
        dp.include_router(router)
        pool = AsyncMock()
        pool.fetchrow.return_value = ROW
        pool.fetchval.return_value = True
        async with LocalBot("123:offline") as bot:
            async def send(**update):
                calls.clear()
                event=Update.model_validate(dict(update_id=1,**update), context={"bot":bot})
                await dp.feed_update(bot,event,pool=pool,icon="",eid=None)
                return [m.__api_method__ for m in calls]

            async def press(key,message=MSG):
                return await send(callback_query={"id":"c","from":USER,
                    "chat_instance":"abc","data":key,"message":message})
            async def command(text):
                return await send(message={**MSG,"from":USER,"text":text})

            self.assertEqual(await command("/start r_"+"b"*16),["sendMessage"])
            self.assertIn("&lt;Ann&amp;&gt;",calls[-1].text)
            self.assertEqual(pool.fetchval.await_args.args[-1],"b"*16)
            self.assertEqual(await command("/rich"),["sendRichMessage"])
            self.assertIn("tg-button",calls[0].rich_message.html)
            self.assertEqual(await press("lesson"),["answerCallbackQuery","sendMessage"])
            self.assertEqual(await press("url"),["answerCallbackQuery"])
            self.assertTrue(calls[0].show_alert)
            self.assertEqual(await press("callback"),["answerCallbackQuery","sendMessage"])
            self.assertEqual(pool.fetchval.await_args.args[-1],21)
            self.assertEqual(await press("stats"),["answerCallbackQuery","sendRichMessage"])
            self.assertIn("refresh_stats", calls[-1].rich_message.html)
            self.assertEqual(await press("refresh_stats"),["answerCallbackQuery","editMessageText"])
            self.assertEqual(calls[-1].message_id,4)
            bot.failure="INPUT_MEDIA_WIDGET_NOT_ALLOWED"
            self.assertEqual(await command("/widget"),["sendWidget","sendMessage","sendRichMessage"])
            bot.failure="INPUT_MEDIA_WIDGET_HTML_INVALID"
            with self.assertRaises(TelegramBadRequest):
                await command("/widget")
            bot.failure=None
            self.assertEqual(await command("/widget"),["sendWidget"])
            self.assertTrue(calls[-1].allow_queries)
            self.assertEqual(json.loads(calls[-1].chat_data)["p"],6)
            self.assertEqual(await press("obsolete"),["answerCallbackQuery"])
            foreign={**MSG,"chat":{"id":22,"type":"private"}}
            self.assertEqual(await press("callback",foreign),["answerCallbackQuery"])
            self.assertEqual(pool.fetchval.await_count,2)
            widget={"id":"w","from":USER,"chat_instance":"abc","chat":CHAT,
                    "message_id":4,"type":{"type":"data"},"data":"v1:stats"}
            self.assertEqual(await send(widget_query=widget),
                             ["answerWidgetQuery","editMessageWidgetData"])
            self.assertEqual(calls[0].data,snapshot(ROW))
            self.assertEqual(await send(widget_query={**widget,"data":"other"}),["answerWidgetQuery"])
            self.assertIsNone(calls[0].data)

    async def test_icon(self):
        bot = AsyncMock()
        bot.get_custom_emoji_stickers.return_value=[]
        with self.assertRaises(ValueError):
            await resolve_icon(bot,"42")
        bot.get_custom_emoji_stickers.return_value=[Sticker(file_id="test",file_unique_id="test",
            type="custom_emoji",width=100,height=100,is_animated=False,is_video=False,
            custom_emoji_id="42",emoji="⭐")]
        self.assertIn('emoji-id="42"',await resolve_icon(bot,"42"))

    def test_limits(self):
        self.assertIsNone(referral("r_"+"я"*16))
        self.assertIsNone(referral("r_"+"x"*17))
        self.assertLessEqual(len(DOC.encode()),32768)
        self.assertLessEqual(len(compress(DOC.encode(),9)),4096)
        self.assertLessEqual(len(snapshot(ROW).encode()),1024)
