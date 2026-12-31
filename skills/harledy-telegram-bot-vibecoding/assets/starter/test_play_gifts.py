import asyncio
import unittest
from unittest.mock import AsyncMock
from types import SimpleNamespace as NS
from aiogram import Bot, Dispatcher
from aiogram.types import Gift, Message, Update, OwnedGiftRegular, OwnedGiftUnique
from games import LIMITS, outcome, slot_codes, games
from presents import (presents, resale, recognize, bear_status, describe_box, slug,
                      send_reserved, snapshot_catalog, compare_catalog)

STICKER = dict(file_id="sample",file_unique_id="unit",type="regular",width=512,
               height=512,is_animated=True,is_video=False,emoji="🧸")
REG = dict(id="demo",sticker=STICKER,star_count=11,upgrade_star_count=7)
RARE = dict(gift_id="demo",name="Sample-42",base_name="Sample",number=42,
    model=dict(name="Ice",sticker=STICKER,rarity_per_mille=10),
    symbol=dict(name="Sky",sticker=STICKER,rarity_per_mille=25),
    backdrop=dict(name="Night",rarity_per_mille=15,
        colors=dict(center_color=0,edge_color=1,symbol_color=2,text_color=3)))
MSG = {"message_id":5,"date":1700000000,"chat":{"id":12,"type":"private"},
       "from":{"id":12,"first_name":"User","is_bot":False}}


class PlayAndGifts(unittest.IsolatedAsyncioTestCase):
    def test_ranges(self):
        self.assertEqual(sum(LIMITS.values()),92)
        for symbol,hi in LIMITS.items():
            for n in range(1,hi+1):
                self.assertTrue(outcome(symbol,n))
            for bad in [0,hi+1,True,1.5]:
                with self.assertRaises(ValueError):
                    outcome(symbol,bad)
        self.assertEqual(len({slot_codes(n) for n in range(1,65)}),64)
        self.assertEqual([i for i in range(1,65) if len(set(slot_codes(i)))==1],[1,22,43,64])
        self.assertEqual(outcome("🎰",64),"Три семёрки")
        self.assertEqual(outcome("⚽️",3),"Гол")
        self.assertEqual(outcome("🏀",3),"Промах")
        self.assertEqual(outcome("🏀",4),"Попадание")
        self.assertEqual(outcome("🎯",6),"В яблочко")
        self.assertEqual(outcome("🎳",6),"Страйк")

    def test_service_events(self):
        event=lambda **kw: recognize(Message.model_validate({**MSG,**kw}))
        self.assertIsNone(event(text="Получен подарок",sticker=STICKER))
        self.assertIn("Обычный",event(gift={"gift":REG,"unique_gift_number":22}))
        self.assertIn("улучшение",event(gift_upgrade_sent={"gift":REG}))
        text=event(unique_gift=dict(gift=RARE,origin="resale",last_resale_currency="TON",
                                     last_resale_amount=1000000001,transfer_star_count=0))
        self.assertIn("1.000000001 TON",text)
        self.assertIn("Передача · 0",text)
        self.assertIn("Sample-42",describe_box(OwnedGiftUnique(gift=RARE,send_date=1)))
        self.assertIn("Возвращён",describe_box(OwnedGiftRegular(gift=REG,send_date=1,was_refunded=True)))
        self.assertEqual(resale("TON", 10000000000),"10 TON")
        self.assertEqual(resale("XTR",12),"12 ⭐")
        self.assertEqual(resale("XTR",None),"нет данных")
        self.assertEqual(slug("https://t.me/nft/ToyBear-267"),"ToyBear-267")
        self.assertIsNone(slug("https://example.org/nft/ToyBear-267"))

    def test_new_bear(self):
        a=Gift(**REG)
        b=a.model_copy(update={"id":"other"})
        self.assertIn("подтверждённый",bear_status(a,{"demo"}))
        self.assertIn("Возможный",bear_status(b,{"demo"}))
        before=snapshot_catalog([a.model_copy(update={"remaining_count":0,"star_count":20})])
        now=snapshot_catalog([a,b])
        self.assertFalse(compare_catalog(None,now)["added"])
        self.assertEqual(compare_catalog(before,now),dict(added={"other"},returned={"demo"},
                                                         changed={"demo"},missing=set()))

    async def test_send_mock(self):
        bot=AsyncMock()
        bot.get_available_gifts.return_value=NS(gifts=[Gift(**REG)])
        with self.assertRaises(ValueError):
            await send_reserved(bot,recipient=3,gift_id="demo",expected_stars=11,upgrade=True)
        with self.assertRaises(ValueError):
            await send_reserved(bot,recipient=3,gift_id="missing",expected_stars=11)
        bot.send_gift.assert_not_awaited()
        bot.send_gift.side_effect=asyncio.TimeoutError
        with self.assertRaises(asyncio.TimeoutError):
            await send_reserved(bot,recipient=3,gift_id="demo",expected_stars=18,upgrade=True)
        bot.send_gift.assert_awaited_once_with(user_id=3,gift_id="demo",pay_for_upgrade=True)

    async def test_game_routing(self):
        calls=[]
        class Fake(Bot):
            async def __call__(self,method,request_timeout=None):
                calls.append(method)
                if method.__api_method__=="sendDice":
                    return NS(dice=NS(emoji=method.emoji,value=3))
                if method.__api_method__=="getAvailableGifts":
                    return NS(gifts=[Gift(**REG)])
                return True
        dp=Dispatcher()
        dp.include_routers(games,presents)
        async with Fake("123:local") as bot:
            async def feed(**data):
                calls.clear()
                await dp.feed_update(bot,Update.model_validate(dict(update_id=9,**data)))
                return [x.__api_method__ for x in calls]
            self.assertEqual(await feed(message={**MSG,"text":"/basket"}),["sendDice","sendMessage"])
            self.assertIn("Промах",calls[-1].text)
            callback={"id":"xyz","from":MSG["from"],"data":"play:football",
                      "message":MSG,"chat_instance":"abc"}
            self.assertEqual(await feed(callback_query=callback),
                             ["answerCallbackQuery","sendDice","sendMessage"])
            self.assertIn("Гол",calls[-1].text)
            self.assertEqual(await feed(message={**MSG,"text":"/bears"}),
                             ["getAvailableGifts","sendMessage"])
            self.assertIn("demo",calls[-1].text)
            self.assertEqual(await feed(message={**MSG,"gift":{"gift":REG}}),["sendMessage"])
            self.assertIn("Обычный",calls[-1].text)
            self.assertEqual(await feed(message={**MSG,"dice":{"emoji":"🎯","value":6}}),
                             ["sendMessage"])
            self.assertIn("В яблочко",calls[-1].text)
