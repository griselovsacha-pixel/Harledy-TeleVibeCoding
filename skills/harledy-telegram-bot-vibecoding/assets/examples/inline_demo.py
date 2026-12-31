"""Standalone public lesson catalog. Enable /setinline before launching."""
import asyncio
import os

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import CommandObject, CommandStart
from aiogram.types import (
    CallbackQuery, InlineKeyboardButton as Button, InlineKeyboardMarkup,
    InlineQuery, InlineQueryResultArticle, InlineQueryResultsButton,
    InputTextMessageContent, Message, SwitchInlineQueryChosenChat,
)

router = Router()
LESSONS = {
    "buttons": ("Кнопки", "Для короткого ответа на нажатие вызовите query.answer()."),
    "colors": ("Цветные кнопки", "Стиль primary выделяет основное действие."),
    "links": ("Кнопки со ссылками", "Для перехода по ссылке задайте кнопке поле url."),
    "photo": ("Фото", "Для отправки снимка используйте send_photo()."),
}


def launch():
    return InlineKeyboardMarkup(inline_keyboard=[
        [Button(text="Искать здесь", switch_inline_query_current_chat="")],
        [Button(text="Выбрать чат", switch_inline_query="кнопки")],
        [Button(text="Отправить в группу", switch_inline_query_chosen_chat=
                SwitchInlineQueryChosenChat(query="", allow_group_chats=True,
                                            allow_user_chats=False, allow_bot_chats=False,
                                            allow_channel_chats=False))],
    ])


def page(text, offset, username):
    matches = [(key, title) for key, (title, _) in LESSONS.items()
               if text.strip().casefold() in title.casefold()]
    start = int(offset or "0") if not offset or (offset.isascii() and offset.isdigit() and len(offset) <= 8) else len(matches)
    results = []
    for key, title in matches[start:start + 2]:
        results.append(InlineQueryResultArticle(
            id=key, title=title, description="Отправить ссылку на урок",
            input_message_content=InputTextMessageContent(
                message_text=f"Урок · {title}", parse_mode=None),
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
                Button(text="Открыть урок", url=f"https://t.me/{username}?start=lesson_{key}"),
                Button(text="Подсказка", callback_data=f"hint:{key}"),
            ]]),
        ))
    return results, str(start + 2) if start + 2 < len(matches) else ""


@router.inline_query()
async def search(query: InlineQuery, bot: Bot):
    username = (await bot.me()).username
    results, cursor = page(query.query, query.offset, username)
    button = None
    if not query.offset and not results:
        button = InlineQueryResultsButton(text="Все уроки в боте", start_parameter="catalog")
    await query.answer(results, next_offset=cursor, cache_time=0, is_personal=True,
                       button=button)


@router.callback_query(F.data.startswith("hint:"))
async def hint(query: CallbackQuery):
    item = LESSONS.get(query.data.partition(":")[2])
    await query.answer(item[1] if item else "Урок недоступен", show_alert=True)


def screen(payload):
    if payload in (None, "", "catalog"):
        return "Выберите, где искать урок."
    if payload.startswith("lesson_") and payload[7:] in LESSONS:
        return "\n\n".join(LESSONS[payload[7:]])
    return "Урок недоступен. Выберите другой."


@router.message(CommandStart(), F.chat.type == "private")
async def start(message: Message, command: CommandObject):
    await message.answer(screen(command.args), reply_markup=launch(), parse_mode=None)


async def main():
    dp = Dispatcher()
    dp.include_router(router)
    async with Bot(os.environ["BOT_TOKEN"]) as bot:
        if not (await bot.me()).supports_inline_queries:
            raise RuntimeError("Включите /setinline в @BotFather")
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types(),
                               close_bot_session=False)


if __name__ == "__main__":
    asyncio.run(main())
