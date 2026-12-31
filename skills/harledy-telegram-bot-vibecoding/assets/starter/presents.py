"""Распознавание и каталог. Отправка вынесена в отдельную функцию без команды."""
import os
import re
from decimal import Decimal
from collections import OrderedDict

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandObject
from aiogram.types import Message, OwnedGiftRegular, OwnedGiftUnique

presents = Router(name="presents")
presents.message.filter(F.chat.type == "private")
BEARS = frozenset(x.strip() for x in os.getenv("BEAR_GIFT_IDS","").split(",") if x.strip())
PAGE = 6
observations = OrderedDict()


def available(g):
    return g.remaining_count != 0 and g.personal_remaining_count != 0


def bear_status(g, known):
    if g.id in known:
        return "Мишка · подтверждённый ID"
    if any(x in (g.sticker.emoji or "") for x in ("🧸", "🐻")):
        return "Возможный мишка · проверь стикер"
    return ""


def snapshot_catalog(gifts):
    return {g.id: (g.star_count, available(g), g.sticker.file_unique_id) for g in gifts}


def compare_catalog(previous, current):
    if previous is None:
        return {"added":set(),"returned":set(),"changed":set(),"missing":set()}
    common = current.keys() & previous.keys()
    return {"added":current.keys()-previous.keys(),
            "returned":{k for k in common if not previous[k][1] and current[k][1]},
            "changed":{k for k in common if current[k][0] != previous[k][0]},
            "missing":previous.keys()-current.keys()}


def regular(g, known=BEARS):
    parts = [g.sticker.emoji or "Подарок", "ID "+g.id, f"{g.star_count} ⭐"]
    if g.upgrade_star_count is not None:
        parts.append(f"улучшение +{g.upgrade_star_count} ⭐")
    if g.is_premium:
        parts.append("Premium")
    if g.remaining_count is not None:
        parts.append(f"остаток {g.remaining_count}")
    if g.personal_remaining_count is not None:
        parts.append(f"боту доступно {g.personal_remaining_count}")
    if bear_status(g,known):
        parts.append(bear_status(g,known))
    return " · ".join(parts)


def resale(currency, amount):
    if amount is None:
        return "нет данных"
    if currency == "XTR":
        return f"{amount} ⭐"
    if currency == "TON":
        return format(Decimal(amount).scaleb(-9), "f").rstrip("0").rstrip(".") + " TON"
    return "неизвестная валюта"


def unique(g):
    lines = [f"Коллекционный · {g.base_name} #{g.number}",
             f"{g.name} · базовый ID {g.gift_id}",
             f"Модель {g.model.name} · фон {g.backdrop.name} · символ {g.symbol.name}"]
    if g.is_burned:
        lines.append("Использован в крафте")
    if g.is_from_blockchain:
        lines.append("Назначен из TON · передача в Telegram недоступна")
    return "\n".join(lines)


def describe_box(info):
    if isinstance(info, OwnedGiftUnique):
        return unique(info.gift)
    if isinstance(info, OwnedGiftRegular):
        return ("Возвращён · " if info.was_refunded else "Обычный · ") + regular(info.gift)
    raise ValueError("Неизвестный тип подарка")


def recognize(m):
    if m.forward_origin:
        return None
    if m.gift_upgrade_sent:
        return "Оплачено улучшение · ID " + m.gift_upgrade_sent.gift.id
    if m.unique_gift:
        item = m.unique_gift
        lines = [unique(item.gift), "Событие · "+item.origin,
                 "Последняя перепродажа · "+resale(item.last_resale_currency,item.last_resale_amount)]
        if item.transfer_star_count is not None:
            lines.append(f"Передача · {item.transfer_star_count} ⭐")
        return "\n".join(lines)
    if m.gift:
        item = m.gift
        lines = ["Обычный · "+regular(item.gift)]
        if item.convert_star_count is not None:
            lines.append(f"При конвертации · {item.convert_star_count} ⭐")
        if item.prepaid_upgrade_star_count is not None:
            lines.append(f"Уже оплачено за улучшение · {item.prepaid_upgrade_star_count} ⭐")
        return "\n".join(lines)
    return None


@presents.message(F.gift | F.unique_gift | F.gift_upgrade_sent)
async def notice(m: Message):
    text = recognize(m)
    if text:
        await m.answer("Событие Telegram\n"+text, parse_mode=None)


def slug(text):
    found = re.fullmatch(r"(?:https://t\.me/nft/)?([a-zA-Z0-9]+-[1-9][0-9]*)/?",text or "")
    return found.group(1) if found and len(found.group(1))<=128 else None


@presents.message(Command("nft"))
async def lookup(m: Message, command: CommandObject, bot: Bot):
    name = slug(command.args)
    if not name:
        await m.answer("Пример команды /nft ToyBear-267")
        return
    try:
        gift = await bot.get_unique_gift(name=name)
    except TelegramBadRequest:
        await m.answer("Telegram не вернул карточку. Проверь название и номер.")
        return
    await m.answer(unique(gift)+"\nТекущая цена продажи этим методом не определяется.",parse_mode=None)


@presents.message(Command("catalog", "bears", "previewgift"))
async def listing(m: Message, command: CommandObject, bot: Bot):
    arg = (command.args or "").strip()
    if command.command != "previewgift" and arg and not re.fullmatch("[1-9][0-9]{0,5}",arg):
        await m.answer("Укажи номер страницы от 1.")
        return
    items = (await bot.get_available_gifts()).gifts
    if command.command == "previewgift":
        g = next((item for item in items if item.id == arg),None)
        if g is None:
            await m.answer("Укажи ID из /catalog после команды /previewgift")
            return
        await m.answer_sticker(g.sticker.file_id)
        await m.answer("Предпросмотр стикера без покупки\n"+regular(g),parse_mode=None)
        return
    items = [g for g in items if available(g) and
             (command.command != "bears" or bear_status(g,BEARS))]
    items.sort(key=lambda g:(g.star_count,g.id))
    page = int(arg or 1)
    rows = items[(page-1)*PAGE:page*PAGE]
    if not rows:
        await m.answer("Здесь нет совпадений. Все доступные позиции — /catalog")
        return
    lines = [f"Страница {page} из {(len(items)+PAGE-1)//PAGE}"] + [regular(g) for g in rows]
    lines.append("Посмотреть стикер — /previewgift ID")
    if page*PAGE < len(items):
        lines.append(f"Далее — /{command.command} {page+1}")
    await m.answer("\n\n".join(lines),parse_mode=None)


@presents.message(Command("newgifts"))
async def changes(m: Message, bot: Bot):
    items = (await bot.get_available_gifts()).gifts
    if not items:
        await m.answer("Каталог пуст. Сохранили предыдущую точку сравнения.")
        return
    key = (bot.id, m.chat.id)
    current = snapshot_catalog(items)
    previous = observations.pop(key, None)
    observations[key] = current
    if len(observations) > 128:
        observations.popitem(last=False)
    if previous is None:
        await m.answer("Каталог запомнен до перезапуска или вытеснения. Повтори /newgifts позже.")
        return
    delta = compare_catalog(previous,current)
    lines = []
    for g in items:
        tags = [label for key,label in (("added","Появился"),("returned","Снова доступен"),
                ("changed","Новая цена")) if g.id in delta[key]]
        if tags:
            lines.append(", ".join(tags)+" · "+regular(g))
    if delta["missing"]:
        lines.append(f"Исчезло из выдачи · {len(delta['missing'])}")
    if len(lines)>10:
        lines = lines[:10]+["Показаны первые изменения. Весь каталог — /catalog"]
    await m.answer("\n".join(lines) or "С прошлого сравнения изменений нет.",parse_mode=None)


@presents.message(Command("mygifts"))
async def inventory(m: Message, bot: Bot):
    if not m.from_user or m.from_user.id != m.chat.id or m.from_user.is_bot:
        return
    result = await bot.get_user_gifts(user_id=m.from_user.id,limit=5)
    lines = [f"Подарки, видимые боту · {result.total_count}"]
    lines.extend(describe_box(g) for g in result.gifts)
    if result.next_offset:
        lines.append("Показаны первые пять доступных позиций.")
    await m.answer("\n\n".join(lines),parse_mode=None)


async def send_reserved(bot, *, recipient, gift_id, expected_stars, upgrade=False):
    """Только работник уже одобренной и зарезервированной операции, один вызов."""
    if type(recipient) is not int or recipient <= 0 or type(expected_stars) is not int:
        raise ValueError("Неизвестный получатель или бюджет")
    items = (await bot.get_available_gifts()).gifts
    g = next((item for item in items if item.id == gift_id),None)
    if not g or not available(g) or g.is_premium:
        raise ValueError("Нужна повторная проверка доступности")
    if upgrade and g.upgrade_star_count is None:
        raise ValueError("Цена улучшения недоступна")
    total = g.star_count + (g.upgrade_star_count if upgrade else 0)
    if total != expected_stars:
        raise ValueError("Цена изменилась")
    return await bot.send_gift(user_id=recipient, gift_id=g.id, pay_for_upgrade=upgrade)
