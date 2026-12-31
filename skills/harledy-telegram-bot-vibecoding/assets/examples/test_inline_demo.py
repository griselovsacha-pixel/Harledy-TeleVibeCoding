import unittest
from unittest.mock import AsyncMock

from aiogram import Bot, Dispatcher
from aiogram.types import Update, User

import inline_demo as demo


class InlineTests(unittest.IsolatedAsyncioTestCase):
    def test_pages(self):
        first, cursor = demo.page("", "", "demo_bot")
        self.assertEqual(cursor, "2")
        rest, end = demo.page("", cursor, "demo_bot")
        self.assertEqual(end, "")
        self.assertEqual([x.id for x in first + rest], list(demo.LESSONS))
        for bad in ("-2", "abc", "9" * 64, "300"):
            self.assertEqual(demo.page("", bad, "demo_bot"), ([], ""))

    def test_link(self):
        results, _ = demo.page(" ФОТО ", "", "demo_bot")
        url = results[0].reply_markup.inline_keyboard[0][0].url
        self.assertEqual(url, "https://t.me/demo_bot?start=lesson_photo")
        self.assertIn("send_photo", demo.screen(url.split("=")[1]))
        self.assertIn("недоступен", demo.screen("lesson_deleted"))

    async def test_dispatch(self):
        dp = Dispatcher()
        dp.include_router(demo.router)
        bot = Bot("123456:fake")
        bot.me = AsyncMock(return_value=User(id=123456, is_bot=True,
                                            first_name="Demo", username="demo_bot"))
        bot.session = AsyncMock()
        user = {"id": 7, "first_name": "A", "is_bot": False}
        async def send(kind, data):
            update = Update.model_validate({"update_id": 1, kind: {"from": user, **data}})
            await dp.feed_update(bot, update)
            return bot.session.await_args.args[1]
        result = await send("inline_query", dict(id="a", query="xyz", offset=""))
        self.assertEqual(result.results, [])
        self.assertEqual(result.button.start_parameter, "catalog")
        result = await send("inline_query", dict(id="b", query="фото", offset=""))
        self.assertEqual(result.results[0].id, "photo")
        alert = await send("callback_query", dict(id="q", chat_instance="c",
                           inline_message_id="i", data="hint:photo"))
        self.assertIn("send_photo", alert.text)
        reply = await send("message", dict(message_id=1, date=1, chat={"id": 7, "type": "private"},
                           text="/start lesson_photo"))
        self.assertIn("send_photo", reply.text)
        self.assertEqual(len(reply.reply_markup.inline_keyboard), 3)
