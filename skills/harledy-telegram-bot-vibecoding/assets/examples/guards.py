"""Server-side helpers for aiogram 3.34. Inject trusted configuration."""
from time import time
from aiogram.utils.web_app import safe_parse_webapp_init_data


def verified_uid(raw, token, *, now=None):
    if not token or not isinstance(raw, str) or not raw or len(raw.encode()) > 16384:
        raise ValueError("invalid launch")
    try:
        info = safe_parse_webapp_init_data(token=token, init_data=raw)
        age = (time() if now is None else now) - info.auth_date.timestamp()
        if not info.user or not -30 <= age <= 300:
            raise ValueError()
        return info.user.id
    except (TypeError, KeyError, ValueError, OverflowError, OSError, AttributeError):
        raise ValueError("invalid launch") from None


async def business_help(bot, message, allowed_owners):
    """Only respond to an incoming /help. Deduplicate updates before dispatch."""
    cid, sender = message.business_connection_id, message.from_user
    if (not cid or message.chat.type != "private" or not sender or sender.is_bot
            or message.sender_business_bot or message.text != "/help"):
        return
    connection = await bot.get_business_connection(business_connection_id=cid)
    if (connection.id != cid or not connection.is_enabled
            or connection.user.id not in allowed_owners or sender.id == connection.user.id
            or not connection.rights or not connection.rights.can_reply
            or not 0 <= time() - message.date.timestamp() < 86400):
        return
    return await bot.send_message(chat_id=message.chat.id, business_connection_id=cid,
                                  text="Автоответ. Напишите вопрос для оператора.")
