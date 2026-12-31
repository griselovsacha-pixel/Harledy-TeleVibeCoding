"""Проверки новых функций через настоящий Dispatcher без сети."""
import asyncio
import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock
from urllib.parse import parse_qs, urlparse
from aiogram import Bot, Dispatcher
from aiogram.types import MessageGenerationStopped, Update
from features import active, catalog, extras, result_menu, sharing, stop, stream

CHAT = dict(id=1234, type="private")


class Features(unittest.IsolatedAsyncioTestCase):
    async def test_interrupt_while_waiting(self):
        bot = AsyncMock()
        emitted, closed = asyncio.Event(), asyncio.Event()
        async def stalled():
            try:
                yield "Начало"
                emitted.set()
                await asyncio.Event().wait()
            finally:
                closed.set()
        async with asyncio.timeout(3):
            job = asyncio.create_task(stream(bot, 1234, None, stalled))
            await emitted.wait()
            self.assertEqual(await stream(bot,1234,None,stalled), "busy")
            draft = bot.send_message_draft.await_args.kwargs["draft_id"]
            await stop(MessageGenerationStopped(chat=CHAT, draft_id=draft+1))
            await stop(MessageGenerationStopped(chat=CHAT, draft_id=draft,message_thread_id=9))
            self.assertFalse(active[(1234,None)][1].is_set())
            await stop(MessageGenerationStopped(chat=CHAT,draft_id=draft))
            self.assertEqual(await job, "stopped")
        self.assertTrue(closed.is_set())
        bot.send_message.assert_not_awaited()
        self.assertFalse(active)

    async def test_complete_and_retry_after_failure(self):
        bot = AsyncMock()
        async def parts():
            yield "1 < 2"
            yield " & 3"
        bot.send_message_draft.side_effect=TimeoutError()
        with self.assertRaises(TimeoutError):
            await stream(bot,1234,7,parts)
        self.assertFalse(active)
        bot.send_message_draft.side_effect=None
        self.assertEqual(await stream(bot,1234,7,parts),"done")
        bot.send_message.assert_awaited_once_with(chat_id=1234,message_thread_id=7,
                                                  parse_mode=None,text="1 < 2 & 3")

    async def test_commands_and_buttons(self):
        calls=[]
        class OfflineBot(Bot):
            async def __call__(self, method, request_timeout=None):
                calls.append(method)
                if method.__api_method__ == "getAvailableGifts":
                    return SimpleNamespace(gifts=[])
                return True
        dp=Dispatcher()
        dp.include_router(extras)
        self.assertIn("stopped_message_generation",dp.resolve_used_update_types())
        async with OfflineBot("123:offline") as bot:
            async def send(text):
                calls.clear()
                msg={"message_id":1,"date":1700000000,"chat":CHAT,"text":text,
                     "from":{"id":1234,"is_bot":False,"first_name":"Test"}}
                await dp.feed_update(bot,Update.model_validate(dict(update_id=2,message=msg)))
            await send("/quiz")
            poll=calls[0]
            self.assertEqual(poll.__api_method__,"sendPoll")
            self.assertEqual([poll.options[i].text for i in poll.correct_option_ids],
                             ["icon_custom_emoji_id"])
            await send("/gifts")
            self.assertEqual([x.__api_method__ for x in calls],["getAvailableGifts","sendMessage"])
            self.assertIn("пока нет",calls[-1].text)
            await send("/help")
            self.assertIn("/demo",calls[0].text)
            packed=bot.session.prepare_value(result_menu(),bot=bot,files={})
            button=json.loads(packed)["inline_keyboard"][0][0]
            self.assertEqual(button["disabled"],{})
            self.assertNotIn("callback_data",button)
            link="https://t.me/example_bot?start=r_0123456789ABCDEF"
            share,copy=sharing(link).inline_keyboard
            self.assertEqual(copy[0].copy_text.text,link)
            self.assertEqual(parse_qs(urlparse(share[0].url).query)["url"],[link])

    def test_stock(self):
        def gift(price, total=None, personal=None):
            return SimpleNamespace(id=str(price),star_count=price,remaining_count=total,
                personal_remaining_count=personal,is_premium=False,sticker=SimpleNamespace(emoji="⭐"))
        text=catalog([gift(85),gift(12,0),gift(11,9,0),gift(14,2,1)])
        self.assertLess(text.index("14 ⭐"),text.index("85 ⭐"))
        self.assertNotIn("12 ⭐",text)
        self.assertNotIn("11 ⭐",text)
