"""aiogram 3.34. Owner-only /ids in reply to a message, plus rich card builders."""
from html import escape
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import (InputRichMessage, InputRichBlockParagraph, InputRichBlockPhoto,
    InputRichBlockAnimation, InputMediaPhoto, InputMediaAnimation, Message)


def codepoints(value):
    return " ".join(f"U+{ord(char):04X}" for char in value)


def walk(value):
    if isinstance(value, dict):
        yield value
        for item in value.values():
            yield from walk(item)
    elif isinstance(value, list):
        for item in value:
            yield from walk(item)


def inspect_message(m):
    lines, ids = [], []
    for text, entities in ((m.text, m.entities), (m.caption, m.caption_entities)):
        for e in entities or ():
            if e.type == "custom_emoji" and e.custom_emoji_id:
                ids.append(e.custom_emoji_id)
                lines.append(f"{e.extract_from(text or '')} · custom_emoji_id={e.custom_emoji_id}")
    if m.sticker:
        st = m.sticker
        lines.append(f"{st.type} · {kind(st)} · file_id={st.file_id}")
        if st.custom_emoji_id:
            ids.append(st.custom_emoji_id)
            lines.append(f"custom_emoji_id={st.custom_emoji_id}")
    if m.photo:
        lines.append("photo file_id=" + m.photo[-1].file_id)
    for field in ("animation", "video", "document"):
        item = getattr(m, field)
        if item:
            lines.append(f"{field} file_id={item.file_id}")
            break
    if m.rich_message:
        for node in walk(m.rich_message.model_dump(mode="python", exclude_none=True)):
            if node.get("type") == "custom_emoji" and node.get("custom_emoji_id"):
                ids.append(node["custom_emoji_id"])
                lines.append(f"{node.get('alternative_text','')} · custom_emoji_id={ids[-1]}")
            for key in ("photo","animation","video"):
                if node.get("type") != key:
                    continue
                media = node.get(key)
                if isinstance(media, list) and media:
                    media = media[-1]
                if isinstance(media, dict) and media.get("file_id"):
                    lines.append(f"{key} file_id={media['file_id']}")
    if m.reply_markup:
        for row in m.reply_markup.inline_keyboard:
            for b in row:
                if b.icon_custom_emoji_id:
                    ids.append(b.icon_custom_emoji_id)
                    lines.append(f"button custom_emoji_id={ids[-1]}")
    raw = m.text or m.caption
    if raw and not ids and len(raw) <= 32:
        lines.append("Кодовые точки строки · " + codepoints(raw))
    return lines, list(dict.fromkeys(ids))


def kind(st):
    return "TGS" if st.is_animated else "WebM" if st.is_video else "static"


async def resolve(bot, ids):
    keys = list(dict.fromkeys(ids))
    if any(not isinstance(i,str) or not i.isascii() or not i.isdigit() for i in keys):
        raise ValueError("Expected decimal custom emoji IDs as strings")
    result = {}
    for pos in range(0, len(keys), 200):
        batch = keys[pos:pos+200]
        for st in await bot.get_custom_emoji_stickers(custom_emoji_ids=batch):
            if st.custom_emoji_id in batch:
                result[st.custom_emoji_id] = st
    return result


def tag(st):
    if not st or not st.custom_emoji_id or not st.emoji:
        raise ValueError("Missing custom emoji or its alternative")
    return f'<tg-emoji emoji-id="{escape(st.custom_emoji_id, quote=True)}">{escape(st.emoji)}</tg-emoji>'


def collector(owner_id: int):
    router = Router()
    @router.message(Command("ids"), F.chat.type == "private", F.from_user.id == owner_id)
    async def ids_command(m: Message, bot):
        if not m.reply_to_message:
            return await m.answer("Ответьте /ids на сообщение с эмодзи или файлом.")
        lines, ids = inspect_message(m.reply_to_message)
        found = await resolve(bot, ids)
        for eid in ids:
            st = found.get(eid)
            lines.append(f"{eid} · " + (f"{kind(st)} · {st.set_name or '—'}" if st else "не найден"))
        if not lines:
            lines.append("Нет доступного ID. Пришлите нужный символ отдельным сообщением.")
        page = ""
        for line in lines:
            if len(page) + len(line) > 1900:
                await m.answer(page, parse_mode=None)
                page = ""
            page += line + "\n"
        await m.answer(page, parse_mode=None)
    return router


def media_card(photo, animation, st):
    """Pass a file_id or an aiogram InputFile for each medium."""
    from aiogram.types import RichTextCustomEmoji
    if not st or not st.custom_emoji_id or not st.emoji:
        raise ValueError("Resolve a custom emoji first")
    icon = RichTextCustomEmoji(custom_emoji_id=st.custom_emoji_id, alternative_text=st.emoji)
    return InputRichMessage(blocks=[
        InputRichBlockParagraph(text=["Сегодня ", icon, " новый урок"]),
        InputRichBlockPhoto(photo=InputMediaPhoto(media=photo)),
        InputRichBlockParagraph(text="Сначала выберите тему. Посмотрите, как это сделать."),
        InputRichBlockAnimation(animation=InputMediaAnimation(media=animation)),
        InputRichBlockParagraph(text="Продолжить можно командой /start"),
    ])
