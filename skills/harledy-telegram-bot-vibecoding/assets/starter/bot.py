"""Учебный бот. Личные чаты, polling, одна схема PostgreSQL на бота."""
import asyncio
import json
import logging
import os
import re
import secrets
from html import escape
from pathlib import Path

import asyncpg
from aiogram import Bot, Dispatcher, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import (CallbackQuery, InlineKeyboardButton as Button,
                           InlineKeyboardMarkup as Keyboard, InputRichMessage,
                           Message, WidgetQuery)
from aiogram.utils.deep_linking import create_start_link
from features import extras, result_menu, sharing
from games import games
from presents import presents

DOC = Path(__file__).with_name("progress.html").read_text(encoding="utf-8")
router = Router()
router.message.filter(F.chat.type == "private")
PROFILE = "SELECT * FROM harledy.profile WHERE uid=$1"


def referral(payload):
    return payload[2:] if re.fullmatch(r"r_[A-Za-z0-9_-]{16}", payload or "") else None


async def resolve_icon(bot, eid):
    if eid is None:
        return ""
    if not eid.isascii() or not eid.isdecimal():
        raise ValueError("CUSTOM_EMOJI_ID должен быть строкой цифр")
    items = await bot.get_custom_emoji_stickers(custom_emoji_ids=[eid])
    for st in items:
        if st.custom_emoji_id == eid and st.emoji:
            return f'<tg-emoji emoji-id="{eid}">{escape(st.emoji)}</tg-emoji> '
    raise ValueError("Telegram не вернул выбранный custom emoji и его emoji")


def menu(eid):
    return Keyboard(inline_keyboard=[
        [Button(text="Начать урок", callback_data="lesson", style="primary",
                icon_custom_emoji_id=eid)],
        [Button(text="Пригласить", callback_data="invite"),
         Button(text="Прогресс", callback_data="stats")],
    ])


def snapshot(row):
    return json.dumps(dict(v=1, p=row["points"], q=row["qualified"],
                           j=row["joined"], i=row["indirect"]), separators=(",", ":"))


def summary(row):
    return (f"Баллы · {row['points']}\nПрошли урок · {row['qualified']} из {row['joined']}"
            f"\nВторой уровень · {row['indirect']}")


@router.message(CommandStart())
async def start(message: Message, command: CommandObject, pool, icon, eid):
    user = message.from_user
    if not user or user.is_bot:
        return
    await pool.fetchval("SELECT harledy.enroll($1,$2,$3)", user.id,
                        secrets.token_urlsafe(12), referral(command.args))
    await message.answer(f"{icon}<b>Привет, {escape(user.first_name)}!</b>\n"
                         "За один вопрос научишься отличать кнопки Telegram. Ещё команды — /help",
                         parse_mode="HTML", reply_markup=menu(eid))


@router.message(Command("stats"))
async def stats(message: Message, pool):
    row = await pool.fetchrow(PROFILE, message.chat.id)
    await message.answer(summary(row) if row else "Начни с /start")


def progress_card(row, icon):
    body = (f'<h2>{icon}Прогресс</h2>'
            '<table bordered striped>'
            f'<tr><td>Баллы</td><td>{int(row["points"])}</td></tr>'
            f'<tr><td>Прошли урок</td><td>{int(row["qualified"])} из {int(row["joined"])}</td></tr>'
            '</table>'
            '<details><summary>Второй уровень</summary>'
            f'<p>Участников · {int(row["indirect"])}</p></details>'
            '<tg-button-row align="center">'
            '<tg-button type="callback_data" data="refresh_stats" style="primary">'
            'Обновить</tg-button></tg-button-row>')
    return InputRichMessage(html=body)


@router.message(Command("widget"))
async def widget_demo(message: Message, bot: Bot, pool, icon):
    uid = message.chat.id
    row = await pool.fetchrow(PROFILE, uid)
    if not row:
        return await message.answer("Сначала отправь /start")
    try:
        await bot.send_widget(chat_id=uid, html=DOC, allow_queries=True,
                              chat_data=snapshot(row), parse_mode="HTML",
                              show_caption_above_media=True, caption=icon+"<b>Прогресс</b> · /stats")
    except TelegramBadRequest as exc:
        if "INPUT_MEDIA_WIDGET_NOT_ALLOWED" not in exc.message:
            raise
        logging.warning("sendWidget refused: INPUT_MEDIA_WIDGET_NOT_ALLOWED")
        await message.answer("Telegram отклонил виджет. Ниже показана карточка Rich Message.")
        await bot.send_rich_message(chat_id=uid, rich_message=progress_card(row, icon))


@router.message(Command("rich"))
async def rich(message: Message, bot: Bot, icon):
    html = ('<p>Проверить знания за один вопрос. '
            f'<tg-button type="callback_data" style="primary" data="lesson">{icon}К уроку</tg-button></p>')
    await bot.send_rich_message(chat_id=message.chat.id, rich_message=InputRichMessage(html=html))


@router.callback_query(F.data.in_({"lesson","invite","stats","refresh_stats","url","callback","stop","reset"}))
async def action(query: CallbackQuery, bot: Bot, pool, icon):
    msg = query.message
    uid = query.from_user.id
    if not isinstance(msg, Message) or msg.chat.type != "private" or msg.chat.id != uid:
        await query.answer("Открой личный чат и отправь /start", show_alert=True)
        return
    if query.data == "url":
        await query.answer("URL открывает ссылку. Попробуй ещё раз.", show_alert=True)
        return
    await query.answer()
    row = await pool.fetchrow(PROFILE, uid)
    if not row:
        await msg.answer("Сначала отправь /start")
        return
    if query.data == "invite":
        link = await create_start_link(bot, "r_" + row["code"])
        await msg.answer("Когда новый друг пройдёт урок, ты получишь 5 баллов. "
                         "За ученика друга получишь 1 балл. Баллы учебные.\n" + link,
                         reply_markup=sharing(link))
    elif query.data == "stats":
        await bot.send_rich_message(chat_id=uid, rich_message=progress_card(row, icon))
    elif query.data == "refresh_stats":
        try:
            await bot.edit_message_text(chat_id=uid, message_id=msg.message_id,
                                        rich_message=progress_card(row, icon))
        except TelegramBadRequest as exc:
            if "message is not modified" not in exc.message.lower():
                raise
    elif query.data == "lesson":
        await msg.answer("Какая кнопка передаёт данные боту без открытия ссылки?",
                         reply_markup=Keyboard(inline_keyboard=[
                             [Button(text="URL",callback_data="url"),
                              Button(text="Callback",callback_data="callback")],
                             [Button(text="Завершить попытку",callback_data="stop")]]))
    elif query.data == "stop":
        await msg.edit_text("Завершить попытку? Начисленные баллы сохранятся.",
                            reply_markup=Keyboard(inline_keyboard=[
                                [Button(text="Завершить",style="danger",callback_data="reset")],
                                [Button(text="К вопросу",callback_data="lesson")]]))
    elif query.data == "reset":
        await msg.edit_text("Попытка закрыта. Новая попытка доступна через /start")
    elif query.data == "callback":
        first = await pool.fetchval("SELECT harledy.pass_lesson($1)", uid)
        text = "Верно! Урок пройден." if first else "Урок уже был засчитан."
        await msg.answer(icon + text, parse_mode="HTML", reply_markup=result_menu())


@router.callback_query()
async def expired(query: CallbackQuery):
    await query.answer("Меню устарело. Открой /start", show_alert=True)


@router.widget_query()
async def refresh(query: WidgetQuery, bot: Bot, pool):
    data = None
    try:
        if (query.type.type == "data" and query.data == "v1:stats" and query.chat
                and query.chat.type == "private" and query.chat.id == query.from_user.id
                and query.message_id and not query.widget_id):
            async with asyncio.timeout(3):
                row = await pool.fetchrow(PROFILE, query.from_user.id)
                if row:
                    data = snapshot(row)
    finally:
        await bot.answer_widget_query(widget_query_id=query.id, data=data)
    if data:
        try:
            await bot.edit_message_widget_data(chat_id=query.chat.id, message_id=query.message_id,
                                               chat_data=data)
        except TelegramBadRequest as exc:
            if "message is not modified" not in exc.message.lower():
                raise


async def main():
    dp = Dispatcher()
    dp.include_routers(games, presents, extras, router)
    async with Bot(os.environ["BOT_TOKEN"]) as bot:
        if (await bot.get_webhook_info()).url:
            raise RuntimeError("Уже настроен webhook. Согласуй переключение режима.")
        eid = os.getenv("CUSTOM_EMOJI_ID")
        icon = await resolve_icon(bot, eid)
        async with asyncpg.create_pool(os.environ["DATABASE_URL"], min_size=1, max_size=4,
                                       statement_cache_size=0, command_timeout=6) as pool:
            await pool.fetchval("SELECT 1 FROM harledy.profile LIMIT 1")
            await dp.start_polling(bot, pool=pool, icon=icon, eid=eid,
                                   allowed_updates=dp.resolve_used_update_types(),
                                   close_bot_session=False)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
