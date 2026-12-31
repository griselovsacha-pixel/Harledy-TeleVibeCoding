"""Дополнительные функции для одного процесса. Никаких покупок и смены настроек."""
import asyncio
import secrets
from contextlib import aclosing
from urllib.parse import urlencode

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramRetryAfter
from aiogram.filters import Command
from aiogram.types import (CopyTextButton, DisabledButton, InlineKeyboardButton as B,
                           InlineKeyboardMarkup as K, InputPollOption, Message,
                           MessageGenerationStopped)

extras = Router(name="extras")
extras.message.filter(F.chat.type == "private")
active = {}


def sharing(link):
    if not 1 <= len(link) <= 256:
        raise ValueError("Проверь длину ссылки для копирования")
    params = urlencode({"url": link, "text": "Разберём кнопки Telegram за один вопрос?"})
    return K(inline_keyboard=[
        [B(text="Поделиться с другом", url="https://t.me/share/url?" + params, style="primary")],
        [B(text="Скопировать ссылку", copy_text=CopyTextButton(text=link))],
    ])


def result_menu():
    return K(inline_keyboard=[
        [B(text="Урок засчитан", disabled=DisabledButton())],
        [B(text="Посмотреть результат", style="success", callback_data="stats")]])


@extras.message(Command("help"))
async def help_menu(m: Message):
    await m.answer("/start — пройти урок\n/stats — проверить баллы\n/rich — кнопка в тексте\n/widget — проба HTML-виджета\n"
                   "/quiz — потренироваться без баллов\n/gifts — обзор подарков\n"
                   "/demo — генерация с остановкой\n/games — шесть игр Telegram\n"
                   "/catalog — подарки по страницам\n/previewgift ID — стикер подарка\n"
                   "/bears — мишки\n/newgifts — изменения каталога\n"
                   "/nft ToyBear-267 — коллекционный подарок\n/mygifts — мои подарки")


@extras.message(Command("quiz"))
async def quiz(m: Message, bot: Bot):
    await bot.send_poll(chat_id=m.chat.id, message_thread_id=m.message_thread_id,
        question="Где у обычной inline-кнопки указывают пользовательский эмодзи?",
        options=[InputPollOption(text=t) for t in ("text", "icon_custom_emoji_id", "style")],
        type="quiz", is_anonymous=True, allows_revoting=False, shuffle_options=True,
        correct_option_ids=[1], explanation="Иконка задаётся в icon_custom_emoji_id. "
        "Поле style отвечает за цвет. Это тренировка без баллов.")


def catalog(gifts, limit=5):
    available = sorted((g for g in gifts if g.remaining_count != 0 and
                        g.personal_remaining_count != 0), key=lambda g: (g.star_count, g.id))
    lines = []
    for g in available[:limit]:
        notes = [f"{g.star_count} ⭐"]
        if g.is_premium:
            notes.append("Premium")
        if g.remaining_count is not None:
            notes.append(f"осталось {g.remaining_count}")
        if g.personal_remaining_count is not None:
            notes.append(f"лимит бота {g.personal_remaining_count}")
        lines.append(f"{g.sticker.emoji or 'Подарок'} · " + " · ".join(notes))
    if not lines:
        return "Доступных подарков пока нет. Попробуй /gifts позже."
    return "Подарки по возрастанию цены\n" + "\n".join(lines) + "\n\nТолько просмотр. Цена и наличие могут измениться."


@extras.message(Command("gifts"))
async def gifts(m: Message, bot: Bot):
    items = await bot.get_available_gifts()
    await m.answer(catalog(items.gifts), parse_mode=None)


async def example_chunks():
    for part in ("Кнопка с callback_data ", "отправляет событие боту. ",
                 "Обработчик проверяет права, ", "затем вызывает query.answer()."):
        yield part
        await asyncio.sleep(1.2)


async def until_stopped(chunks, stopped):
    """Освободи ожидающий генератор даже при отсутствии новых фрагментов."""
    signal = asyncio.create_task(stopped.wait())
    try:
        while not stopped.is_set():
            pending = asyncio.ensure_future(anext(chunks))
            try:
                await asyncio.wait({pending, signal}, return_when=asyncio.FIRST_COMPLETED)
                if stopped.is_set():
                    return
                try:
                    part = pending.result()
                except StopAsyncIteration:
                    return
            finally:
                pending.cancel()
                await asyncio.gather(pending, return_exceptions=True)
            yield part
    finally:
        signal.cancel()
        await asyncio.gather(signal, return_exceptions=True)


async def stream(bot, chat_id, thread, source):
    """source — фабрика асинхронного генератора с коротким результатом."""
    key = (chat_id, thread)
    if key in active:
        return "busy"
    draft_id = secrets.randbelow(2**31 - 1) + 1
    stopped = asyncio.Event()
    active[key] = (draft_id, stopped)
    target = dict(chat_id=chat_id, message_thread_id=thread, parse_mode=None)
    text = ""
    next_preview = 0.0
    clock = asyncio.get_running_loop().time
    try:
        async with aclosing(source()) as chunks, aclosing(until_stopped(chunks, stopped)) as parts:
            async with asyncio.timeout(60):
                async for part in parts:
                    if stopped.is_set():
                        return "stopped"
                    text += part
                    if len(text.encode("utf-16-le")) // 2 > 4096:
                        raise ValueError("Раздели длинный ответ на отдельные сообщения")
                    if clock() >= next_preview:
                        await bot.send_message_draft(**target, draft_id=draft_id, text=text,
                                                     can_stop=True, keep_on_stop=False)
                        next_preview = clock() + 1
                    if stopped.is_set():
                        return "stopped"
        if stopped.is_set():
            return "stopped"
        if not text.strip():
            return "empty"
        await bot.send_message(**target, text=text)
        return "done"
    finally:
        active.pop(key, None)


@extras.stopped_message_generation()
async def stop(event: MessageGenerationStopped):
    current = active.get((event.chat.id, event.message_thread_id))
    if current and current[0] == event.draft_id:
        current[1].set()


@extras.message(Command("demo"))
async def demo(m: Message, bot: Bot):
    try:
        state = await stream(bot, m.chat.id, m.message_thread_id, example_chunks)
    except TelegramRetryAfter as exc:
        await asyncio.sleep(exc.retry_after)
        await m.answer("Telegram ограничил обновления. Повтори /demo.")
        return
    except TimeoutError:
        await m.answer("Время ожидания истекло. Повтори /demo.")
        return
    if state == "busy":
        await m.answer("В этом чате уже идёт генерация.")
    elif state == "empty":
        await m.answer("Ответ пуст. Повтори /demo.")
