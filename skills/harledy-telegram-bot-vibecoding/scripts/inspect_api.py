"""Show installed aiogram fields without a token or network access."""
import argparse
import inspect
from importlib.metadata import version
from aiogram import methods, types, Bot

def describe(name):
    for cls in vars(methods).values():
        if not isinstance(cls, type):
            continue
        method = getattr(cls, "__api_method__", None)
        if isinstance(method, str) and name in (method, cls.__name__, cls.__module__.split(".")[-1]):
            key = cls.__module__.split(".")[-1]
            print(method, "→", "Bot."+key, "callable", callable(getattr(Bot,key,None)))
            break
    else:
        cls = getattr(types, name, None)
    if cls is None or not hasattr(cls, "model_fields"):
        raise SystemExit(f"{name} — модель не найдена. Проверь написание, версию или тип-объединение.")
    print(inspect.getdoc(cls))
    for field, info in cls.model_fields.items():
        print("*" if info.is_required() else "-", field, "→", info.alias or field,
              info.description or "")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("names",nargs="+")
    print("aiogram", version("aiogram"))
    for item in parser.parse_args().names:
        describe(item)
