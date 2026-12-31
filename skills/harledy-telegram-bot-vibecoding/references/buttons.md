# Кнопки, стикеры и custom emoji

Для поиска через @username и выбора чата открой [инлайн-режим](inline-mode.md). Обычная кнопка под сообщением сама по себе не требует /setinline.

Если ID ещё не выбраны, пройди [поиск по смыслу, цвету и движению](emoji-search.md).

См. также [фото и GIF между абзацами](rich-media.md) и [получение ID эмодзи через /ids](emoji.md).

Сверяй поля в [InlineKeyboardButton](https://core.telegram.org/bots/api#inlinekeyboardbutton), [KeyboardButton](https://core.telegram.org/bots/api#keyboardbutton), [HTML](https://core.telegram.org/bots/api#html-style), [Sticker](https://core.telegram.org/bots/api#sticker) и [answerCallbackQuery](https://core.telegram.org/bots/api#answercallbackquery).

## Выбрать поверхность и цвет

| Где | Поле | Что произойдёт |
| --- | --- | --- |
| Inline под сообщением | `callback_data` | Придёт CallbackQuery, чат не засоряется командой |
| Inline под сообщением | `url` | Клиент откроет ссылку. Подтверждение перехода боту не приходит |
| Reply в области ввода | `KeyboardButton(text=...)` | Простая кнопка отправит текст пользователя. Его можно набрать вручную |
| Rich Message | `tg-button` или `RichMessageButton` | Можно разместить действие прямо в абзаце |
| Widget | `<button>` с обработчиком | Код виджета вызывает TelegramWidget.request |

В обычных клавиатурах `primary` задаёт синий акцент для следующего шага, `success` — зелёный для подтверждения, `danger` — красный для разрушительного действия. Без style Telegram использует оформление клиента. Точный оттенок задаёт тема. HEX и произвольное значение `green` не подходят. Оставь «Назад» нейтральной.

```python
from aiogram.types import (InlineKeyboardButton as B, InlineKeyboardMarkup as K,
                           KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove)

def order_menu(order_id: int, icon_id: str) -> K:
    return K(inline_keyboard=[
        [B(text="Посмотреть заказ", style="primary", callback_data=f"view:{order_id}",
           icon_custom_emoji_id=icon_id)],
        [B(text="Подтвердить", style="success", callback_data=f"ok:{order_id}")],
        [B(text="Отменить заказ", style="danger", callback_data=f"ask_cancel:{order_id}")],
    ])

reply = ReplyKeyboardMarkup(keyboard=[
    [KeyboardButton(text="Мои заказы", style="primary")],
    [KeyboardButton(text="Помощь")]], resize_keyboard=True)
# await message.answer("Меню", reply_markup=reply)
# await message.answer("Готово", reply_markup=ReplyKeyboardRemove())
```

Это пример трёх стилей. В итоговом дизайне разнеси обзор и подтверждение на разные экраны. Для inline укажи одно действие. `callback_data` занимает 1–64 байта UTF-8, измеряй `len(data.encode())`. Храни цену и владельца на сервере. Для структурированных данных используй `CallbackData`, `.pack()` и фильтр `OrderAction.filter(F.action == "ok")`. Для удаления сначала покажи конкретный объект и последствия, затем отдельную кнопку с одноразовым подтверждением.

## Не потерять выбранную анимацию

До подключения сообщи владельцу «Для пользовательских эмодзи в прямых сообщениях бота в личных чатах, группах и супергруппах владельцу нужен Telegram Premium, если для бота не куплены дополнительные имена на Fragment». Не распространяй эту льготу Premium на публикации каналов или сообщения через inline mode. Inline-клавиатура в личке и inline mode через @username — разные механизмы. Цвет кнопки сам по себе Premium не требует.

1. Попроси отправить боту именно нужный custom emoji в тексте либо подписи, или отдельный стикер. Для коллектора ограничь доступ владельцем. Сохрани под смысловым ключом, например `lesson.icon`. Не придумывай ID и не преобразуй его в JS Number.
2. Для текста извлеки `custom_emoji_id` из сущности. Для стикера проверь `type`, `file_id` и `custom_emoji_id`. `file_unique_id` не используется для отправки. `file_id` привязан к боту. `premium_animation` описывает эффект обычного премиум-стикера, не является ID иконки.
3. Разреши до 200 ID за запрос через [getCustomEmojiStickers](https://core.telegram.org/bots/api#getcustomemojistickers). Сопоставь результат по ID. Сохрани `emoji` исходного объекта для содержимого тега. Отсутствующий ID пометь ошибкой настройки.

```python
from html import escape

def incoming_ids(m):
    entities = list(m.entities or []) + list(m.caption_entities or [])
    ids = [e.custom_emoji_id for e in entities if e.type == "custom_emoji" and e.custom_emoji_id]
    if m.sticker and m.sticker.custom_emoji_id:
        ids.append(m.sticker.custom_emoji_id)
    return list(dict.fromkeys(ids))

async def badge(bot, eid):
    found = await bot.get_custom_emoji_stickers(custom_emoji_ids=[eid])
    s = next((item for item in found if item.custom_emoji_id == eid and item.emoji), None)
    if s is None:
        raise ValueError("Проверь ID выбранной иконки")
    return f'<tg-emoji emoji-id="{escape(eid, quote=True)}">{escape(s.emoji)}</tg-emoji>'
```

Отправь `await message.answer(await badge(bot, eid) + " Профиль", parse_mode="HTML")`. В кнопке передай `icon_custom_emoji_id=eid`, поле text содержит обычную подпись. Для отдельного обычного стикера используй `await bot.send_sticker(chat_id=chat_id, sticker=sticker.file_id)`. Не пытайся поместить целый стикер в текст кнопки. Для entities вместо HTML используй `MessageEntity(type="custom_emoji", offset=0, length=len(alt.encode("utf-16-le")) // 2, custom_emoji_id=eid)` на начале текста `alt + " Профиль"`, отключи parse_mode. Смещения и длины измеряются в единицах UTF-16.

Внутри tg-emoji обязателен действительный emoji. Telegram сам показывает его, например в системном уведомлении. Не удаляй тег ради имитации успеха. При сбое сравни ID, исходный символ, права владельца, тип чата, режим отправки, сервер и библиотеку. Проверь возвращённые `entities` или `caption_entities` и кнопку, затем целевой клиент. Если ID не пришёл, отдельно укажи, какого ресурса не хватает.

## Алерт и сообщение внутри строки

`await query.answer("Заказ уже подтверждён", show_alert=True)` показывает 0–200 символов простого текста. Полей parse_mode, entities и icon_custom_emoji_id у метода нет. Для иконки оставь её в исходной карточке или отправь оформленный ответ. Выбери один способ подтверждения callback, не вызывай answer дважды. Для приватного результата на нажатие там, где поддерживаются [ephemeral replies](https://core.telegram.org/bots/api#ephemeralmessageparameters), подходит следующий вариант.

```python
from aiogram.types import EphemeralMessageParameters, InputRichMessage

async def result(bot, query, icon_html):
    await query.answer()
    await bot.send_message(text=icon_html + " Готово", parse_mode="HTML",
        ephemeral_message_parameters=EphemeralMessageParameters(callback_query_id=query.id))

async def inline_lesson(bot, chat_id, icon_html):
    body = ('<p>Первый шаг '
            '<tg-button type="callback_data" data="lesson" style="primary">'
            f'{icon_html} Открыть урок</tg-button></p>')
    await bot.send_rich_message(chat_id=chat_id, rich_message=InputRichMessage(html=body))
```

Эфемерный ответ на callback без receiver_user_id не поддерживается в чатах личных сообщений канала. Он не заменяет answerCallbackQuery. В [Rich Messages](https://core.telegram.org/bots/api#rich-messages) стиль `link` доступен только callback-кнопкам. Не посылай tg-button через обычный sendMessage. Для примера выше обработчик «lesson» есть в стартере.
