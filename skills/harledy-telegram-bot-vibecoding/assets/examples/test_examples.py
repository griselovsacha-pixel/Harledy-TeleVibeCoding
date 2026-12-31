import unittest, sqlite3, tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import AsyncMock, patch
from types import SimpleNamespace as Obj
from datetime import datetime, timezone
from admin import setup, decide, first, panel
from guards import business_help, verified_uid


class Tests(unittest.IsolatedAsyncioTestCase):
    def test_admin(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"queue.db"
            roles = {1:"moderator",2:"moderator",3:"viewer"}
            setup(p)
            self.assertTrue(panel(p,roles))
            db = sqlite3.connect(p)
            db.execute("INSERT INTO requests(owner) VALUES(1)")
            db.commit()
            for uid in (1,3,4):
                self.assertFalse(decide(p,roles,uid,1,"approved"))
            with ThreadPoolExecutor(2) as pool:
                results = list(pool.map(lambda x: decide(p,roles,2,1,x),["approved","rejected"]))
            self.assertEqual(sum(results),1)
            self.assertIsNone(first(p))
            self.assertEqual(db.execute("SELECT count(*) FROM audit").fetchone()[0],1)
            db.close()

    def test_launch(self):
        with self.assertRaises(ValueError):
            verified_uid("user=42","dummy")
        with patch("guards.safe_parse_webapp_init_data") as parse:
            parse.return_value=Obj(user=Obj(id=7),auth_date=datetime.fromtimestamp(100,timezone.utc))
            self.assertEqual(verified_uid("data","dummy",now=120),7)
            for t in (69,401):
                with self.assertRaises(ValueError):
                    verified_uid("data","dummy",now=t)

    async def test_business(self):
        bot=AsyncMock()
        c=Obj(id="shop",user=Obj(id=2),rights=Obj(can_reply=True),is_enabled=True)
        bot.get_business_connection.return_value=c
        m=Obj(chat=Obj(type="private",id=1),from_user=Obj(id=1,is_bot=False),
              business_connection_id="shop",sender_business_bot=None,
              text="/help",date=datetime.now(timezone.utc))
        await business_help(bot,m,{9})
        c.rights.can_reply=False
        await business_help(bot,m,{2})
        c.rights.can_reply=True
        c.is_enabled=False
        await business_help(bot,m,{2})
        bot.send_message.assert_not_awaited()
        c.is_enabled=True
        await business_help(bot,m,{2})
        self.assertEqual(bot.send_message.await_args.kwargs["business_connection_id"],"shop")
