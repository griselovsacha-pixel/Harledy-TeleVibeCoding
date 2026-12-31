import unittest
from urllib.parse import parse_qs, urlsplit
from find_emoji import lookup


class Catalog(unittest.TestCase):
    def test_ui(self):
        def get(url):
            params = parse_qs(urlsplit(url).query)
            self.assertEqual(params,{"q":["подарок color:blue"],"pack":["example"]})
            row = dict(id="9007199254740993",pack="example",fallback="🎁",adaptive=False)
            return dict(ok=True,emoji=[row,row,dict(id="bad")])
        items = lookup("ui","подарок","example",["color:blue"],get)
        self.assertEqual([i["id"] for i in items],["9007199254740993"])
        self.assertFalse(items[0]["adaptive"])

    def test_wivvi(self):
        get=lambda url: {"emoji":[dict(name="Звёзды",id="123",emoji="⭐️",tgs="example")]}
        for query in ("звезд","⭐","ЗВЁЗДЫ"):
            self.assertEqual(lookup("wivvi",query,get=get)[0]["id"],"123")
        self.assertEqual(lookup("wivvi","часы",get=get),[])

    def test_errors(self):
        for data in ({},{"ok":False},{"unknownFilters":["color:unknown"],"emoji":[]}):
            with self.assertRaises(ValueError):
                lookup("ui","home",get=lambda url:data)
