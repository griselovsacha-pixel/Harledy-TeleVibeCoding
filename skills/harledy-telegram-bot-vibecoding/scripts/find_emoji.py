"""Public catalog candidates only. Never send bot tokens or private text."""
import argparse
import json
import re
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen

UI = "https://telegram-bot-ui.hlixli.com"
WIVVI = "https://emoji.wivvi.net"


def fetch(url):
    req = Request(url, headers={"Accept":"application/json","User-Agent":"Harledy-TeleVibeCoding/2.3"})
    with urlopen(req, timeout=12) as res:
        raw = res.read(4_000_001)
    if len(raw) > 4_000_000:
        raise ValueError("catalog response too large")
    return json.loads(raw, parse_int=str)


def norm(s):
    return s.casefold().replace("ё","е").replace("\ufe0f","")


def lookup(source, query, pack=None, filters=(), get=fetch):
    if source == "ui":
        params = {"q":" ".join([query, *filters])}
        if pack:
            params["pack"] = pack
        data = get(UI+"/api/emoji-search?"+urlencode(params))
        if not isinstance(data,dict) or data.get("ok") is False or data.get("unknownFilters"):
            raise ValueError("check query and supported filters")
    else:
        data = get(WIVVI+"/emoji.json")
    if not isinstance(data,dict) or not isinstance(data.get("emoji"),list):
        raise ValueError("catalog schema changed")
    items = []
    seen = set()
    for row in data["emoji"]:
        if not isinstance(row,dict):
            continue
        eid = str(row.get("id",""))
        if not re.fullmatch("[0-9]{1,20}",eid) or eid in seen:
            continue
        if source == "wivvi":
            label = str(row.get("name",""))
            alt = str(row.get("emoji",""))
            if not all(t in norm(label+" "+alt) for t in norm(query).split()):
                continue
            item = dict(pack="tgiosicons",name=label,alt=alt,preview=WIVVI+"/",format="TGS" if row.get("tgs") else None)
        else:
            name = str(row.get("pack",""))
            if not re.fullmatch("[a-zA-Z0-9_]{1,64}",name):
                continue
            item = dict(pack=name,alt=row.get("fallback"),format=row.get("format"),
                        adaptive=row.get("adaptive"),preview=f"{UI}/emoji/{name}#e={eid}")
        items.append(dict(source=source,id=eid,**item))
        seen.add(eid)
    return items


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query")
    parser.add_argument("--source",choices=["ui","wivvi","both"],default="both")
    parser.add_argument("--pack",help="Telegram Bot UI only")
    parser.add_argument("--filter",action="append",default=[],help="Telegram Bot UI only")
    parser.add_argument("--limit",type=int,default=5)
    args = parser.parse_args()
    if not args.query.strip() or not 1 <= args.limit <= 25:
        parser.error("provide search terms and a limit of 1..25")
    if (args.pack or args.filter) and args.source != "ui":
        parser.error("pack and filter require --source ui")
    results, errors = {}, {}
    for source in (["ui","wivvi"] if args.source=="both" else [args.source]):
        try:
            results[source] = lookup(source,args.query.strip(),args.pack,args.filter)[:args.limit]
        except (OSError,ValueError) as exc:
            errors[source] = str(exc)[:180]
    print(json.dumps(dict(candidates=results,errors=errors),ensure_ascii=False,indent=2))
    return 2 if not results else 1 if errors else 0


if __name__=="__main__":
    sys.exit(main())
