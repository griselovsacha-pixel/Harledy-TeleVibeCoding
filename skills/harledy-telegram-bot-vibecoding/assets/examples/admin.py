"""Private aiogram moderation queue. Local SQLite example for one bot."""
import asyncio
import sqlite3
from contextlib import closing
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import InlineKeyboardButton as Button, InlineKeyboardMarkup as Keyboard


def setup(path):
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS requests(
          id INTEGER PRIMARY KEY AUTOINCREMENT, owner INTEGER NOT NULL,
          status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected')));
        CREATE TABLE IF NOT EXISTS audit(
          request_id INTEGER PRIMARY KEY, actor INTEGER NOT NULL,
          decision TEXT NOT NULL, at TEXT DEFAULT CURRENT_TIMESTAMP);
        """)


def first(path):
    with closing(sqlite3.connect(path)) as db:
        return db.execute("SELECT id,owner FROM requests WHERE status='pending' ORDER BY id LIMIT 1").fetchone()


def decide(path, roles, actor, key, action):
    if roles.get(actor) != "moderator" or action not in ("approved", "rejected"):
        return False
    with closing(sqlite3.connect(path, timeout=3)) as db, db:
        result = db.execute("""UPDATE requests SET status=? WHERE id=? AND
                            status='pending' AND owner<>?""", (action, key, actor))
        if result.rowcount != 1:
            return False
        db.execute("INSERT INTO audit(request_id,actor,decision) VALUES(?,?,?)",
                   (key, actor, action))
        return True


def panel(path, roles):
    router = Router()

    @router.message(Command("admin"), F.chat.type == "private")
    async def queue(m):
        if not m.from_user or roles.get(m.from_user.id) not in ("viewer", "moderator"):
            return await m.answer("Нет доступа")
        row = await asyncio.to_thread(first, path)
        if not row:
            return await m.answer("Очередь пуста")
        keyboard = None
        if roles[m.from_user.id] == "moderator" and row[1] != m.from_user.id:
            keyboard = Keyboard(inline_keyboard=[[
                Button(text="Одобрить", style="success", callback_data=f"mod:approved:{row[0]}"),
                Button(text="Отклонить", style="danger", callback_data=f"mod:rejected:{row[0]}")]])
        await m.answer(f"Заявка №{row[0]} · ожидает решения", reply_markup=keyboard)

    @router.callback_query(F.data.startswith("mod:"))
    async def review(q):
        parts = q.data.split(":")
        if (not q.message or q.message.chat.type != "private" or
                q.message.chat.id != q.from_user.id or len(parts) != 3
                or not parts[2].isascii() or not parts[2].isdigit() or len(parts[2]) > 18):
            return await q.answer("Недоступно", show_alert=True)
        try:
            ok = await asyncio.to_thread(decide, path, roles, q.from_user.id,
                                         int(parts[2]), parts[1])
        except sqlite3.Error:
            return await q.answer("Проверьте очередь позже", show_alert=True)
        await q.answer("Решение сохранено" if ok else "Нет прав или заявка закрыта")
        if ok:
            await q.bot.edit_message_text(chat_id=q.message.chat.id, message_id=q.message.message_id,
                text=f"Заявка №{parts[2]} · " + ("одобрена" if parts[1]=="approved" else "отклонена"))
    return router
