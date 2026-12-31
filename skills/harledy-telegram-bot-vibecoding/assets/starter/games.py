"""Шесть встроенных анимаций Telegram. Учебные раунды без ставок и выплат."""
from aiogram import F, Bot, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import (InlineKeyboardButton, InlineKeyboardMarkup, Message,
                           CallbackQuery)

games = Router(name="games")
games.message.filter(F.chat.type == "private")
GAMES = {
    "basket": ("🏀", "Баскетбол", 5),
    "football": ("⚽", "Футбол", 5),
    "darts": ("🎯", "Дартс", 6),
    "dice": ("🎲", "Кубик", 6),
    "bowling": ("🎳", "Боулинг", 6),
    "slots": ("🎰", "Автомат", 64),
}
LIMITS = {emoji: limit for emoji, _, limit in GAMES.values()}


def slot_codes(value):
    if type(value) is not int or not 1 <= value <= 64:
        raise ValueError("Некорректный код комбинации")
    return tuple(((value - 1) >> shift) & 3 for shift in (0, 2, 4))


def outcome(emoji, value):
    emoji = emoji.replace("\ufe0f", "")
    if type(value) is not int or emoji not in LIMITS or not 1 <= value <= LIMITS[emoji]:
        raise ValueError("Неизвестный результат Dice")
    if emoji == "🏀":
        return "Попадание" if value in (4,5) else "Промах"
    if emoji == "⚽":
        return "Гол" if value in (3,4,5) else "Мимо"
    if emoji == "🎯":
        return "В яблочко" if value == 6 else ("Мимо мишени" if value == 1 else "Попадание в мишень")
    if emoji == "🎲":
        return f"Выпало {value}"
    if emoji == "🎳":
        return "Страйк" if value == 6 else "Без страйка"
    if value == 64:
        return "Три семёрки"
    return {1:"Три одинаковых символа", 2:"Пара", 3:"Разные символы"}[len(set(slot_codes(value)))]


def describe(dice):
    try:
        label = outcome(dice.emoji, dice.value)
    except ValueError:
        return "Этот результат пока не поддерживается."
    return f"{label} · {dice.emoji} · значение {dice.value}"


def keyboard():
    buttons = [InlineKeyboardButton(text=f"{emoji} {title}",callback_data="play:"+key)
               for key,(emoji,title,_) in GAMES.items()]
    return InlineKeyboardMarkup(inline_keyboard=[buttons[i:i+2] for i in range(0,len(buttons),2)])


async def play(bot, chat_id, thread, name):
    emoji = GAMES[name][0]
    target = dict(chat_id=chat_id, message_thread_id=thread)
    sent = await bot.send_dice(**target, emoji=emoji)
    if sent.dice is None or sent.dice.emoji.replace("\ufe0f","") != emoji:
        await bot.send_message(**target, text="Telegram не подтвердил результат этого раунда.")
        return
    await bot.send_message(**target, text=describe(sent.dice), parse_mode=None)


@games.message(Command("games"))
async def choose(m: Message):
    await m.answer("Выбери игру. Каждый запуск — новый раунд без ставок и наград.",
                   reply_markup=keyboard())


@games.message(Command(*GAMES.keys()))
async def direct(m: Message, command: CommandObject, bot: Bot):
    await play(bot, m.chat.id, m.message_thread_id, command.command)


@games.callback_query(F.data.startswith("play:"))
async def clicked(q: CallbackQuery, bot: Bot):
    m, name = q.message, q.data.partition(":")[2]
    if (name not in GAMES or not isinstance(m,Message) or m.chat.type != "private"
            or m.chat.id != q.from_user.id or q.from_user.is_bot):
        await q.answer("Открой /games в личном чате",show_alert=True)
        return
    await q.answer()
    await play(bot, m.chat.id, m.message_thread_id, name)


@games.message(F.dice)
async def received(m: Message):
    if m.forward_origin or m.via_bot or not m.from_user or m.from_user.is_bot:
        return
    await m.answer(describe(m.dice), parse_mode=None)
