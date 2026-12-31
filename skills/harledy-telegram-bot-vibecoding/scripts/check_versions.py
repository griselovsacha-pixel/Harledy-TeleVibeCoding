"""Read public release pages. Does not use a bot token or update installed packages."""
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from importlib.metadata import version
from urllib.request import urlopen
from aiogram import methods, types

BASELINE = ("10.5", "3.34.0")


class Headings(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tag = None
        self.labels = []
        self.releases = []

    def handle_starttag(self, tag, attrs):
        if tag in {"strong", "h4"} and not self.tag:
            self.tag, self.parts = tag, []

    def handle_data(self, data):
        if self.tag:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag != self.tag:
            return
        value = "".join(self.parts).strip()
        if tag == "h4" and re.fullmatch(r"[a-zA-Z][a-zA-Z0-9]*", value):
            self.labels.append(value)
        if re.fullmatch(r"Bot API [0-9]+(?:[.][0-9]+)+", value):
            self.releases.append(value.split()[-1])
        self.tag = None


def read(url):
    with urlopen(url, timeout=25) as resp:
        return resp.read(8_000_000).decode("utf-8")


def main():
    with ThreadPoolExecutor(2) as executor:
        html, package = executor.map(read, ["https://core.telegram.org/bots/api",
                                            "https://pypi.org/pypi/aiogram/json"])
    doc = Headings()
    doc.feed(html)
    remote = json.loads(package)["info"]["version"]
    installed = version("aiogram")
    calls = {n for n in doc.labels if n[0].islower()}
    classes = set(doc.labels) - calls
    if not doc.releases or len(calls)<100 or len(classes)<200:
        raise ValueError("Изменилась структура документации или ответ неполный")
    supported = {getattr(c,"__api_method__",None) for c in vars(methods).values()
                 if isinstance(c,type)}
    missing = sorted(calls - supported)
    unknown = sorted(name for name in classes if not hasattr(types,name))
    current = (doc.releases[0],remote)
    print(json.dumps(dict(bot_api=current[0],aiogram_pypi=remote,aiogram_local=installed,
        guide_baseline=BASELINE,method_count=len(calls),type_count=len(classes),
        missing_methods=missing,unmatched_types=unknown),indent=2,ensure_ascii=False))
    return int(bool(missing or unknown or current != BASELINE or installed != remote))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError) as exc:
        print("Сверка недоступна.", type(exc).__name__, file=sys.stderr)
        sys.exit(2)
