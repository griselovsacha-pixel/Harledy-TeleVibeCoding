# Эмодзи, Premium, анимации и идентификаторы

Если ID ещё не выбраны, пройди [поиск по смыслу, цвету и движению](emoji-search.md).

## Определи объект

| Что прислал пользователь | Что получить | Как показать |
|---|---|---|
| Обычный ⭐ или ❤️ | Строка Unicode, при необходимости U+2B50 или U+2764 U+FE0F | Вставить исходную строку |
| Обычный символ с эффектом клиента Telegram | Та же последовательность Unicode, отдельного доступного ID эффекта может не быть | Отправить символ, проверить клиент. Не обещать конкретный эффект |
| Custom emoji из набора | custom_emoji_id строкой, затем Sticker через getCustomEmojiStickers | tg-emoji, RichTextCustomEmoji, MessageEntity или иконка кнопки |
| Отдельный анимированный стикер | sticker.file_id, is_animated для TGS или is_video для WebM | sendSticker |
| GIF или немой MP4 | animation.file_id | sendAnimation либо [блок внутри Rich Message](rich-media.md) |

Premium обозначает условия доступа. Проверяй формат независимо. Custom emoji бывает статическим, векторным или видео. У обычного премиум-стикера premium_animation описывает дополнительный эффект. Его нельзя подставлять как custom_emoji_id. file_unique_id помогает сопоставлять файлы, для отправки используй file_id. Не пытайся угадать custom ID по картинке, цвету или базовому Unicode.

## Как получить ID через своего бота

1. Скопируй [rich_media.py](../assets/examples/rich_media.py). Зарегистрируй роутер до общих обработчиков и до вычисления allowed_updates. Передавай числовой ID владельца из доверенных настроек.
2. В личке с ботом отправь точный эмодзи из панели Telegram. Можно отправить несколько, подписать фото, отправить сам стикер или ответить на ранее полученную карточку. Для обычного Unicode удобнее отправить один символ отдельно.
3. Ответь командой /ids именно на исходное сообщение. Коллектор проверяет владельца, ищет сущности в тексте и подписи, поля стикера, дерево rich_message и иконки inline-кнопок. Для короткой строки без custom ID печатает кодовые точки всей строки, включая пробелы и соединители. Фото или скриншот эмодзи даёт только ID картинки.
4. Скопируй строку custom_emoji_id и привяжи к смысловому ключу, например lesson.icon. Храни как строку в JSON и БД, избегай округления JavaScript Number. Для повторного использования сохрани также исходный emoji, имя набора и формат. Не записывай всё входящее сообщение в журнал.

```python
from rich_media import collector
# dp уже создан, config.owner_id — проверенный int
dp.include_router(collector(config.owner_id))
```

Если сообщение пришло из обычного текста, перебери message.entities, для подписи — caption_entities. У каждой сущности типа custom_emoji возьми e.custom_emoji_id и e.extract_from(text). Telegram считает позиции в единицах UTF-16. Простой срез Python ошибётся, например после 🚀. Для 👩‍💻 сохрани все три кодовые точки, включая U+200D. Не удаляй FE0F, модификаторы тона кожи и другие части последовательности. Кодовые точки не дают ID Premium-аналога.

## Как получить ID из набора

Для ссылки t.me/addemoji/NAME возьми короткое имя NAME. Запроси набор и предложи владельцу выбрать точный вариант. Одинаковый базовый символ может встречаться в нескольких дизайнах.

```python
async def list_pack(bot, name):
    pack = await bot.get_sticker_set(name=name)
    return [(s.custom_emoji_id, s.emoji, s.is_animated, s.is_video)
            for s in pack.stickers if s.custom_emoji_id]
```

Пустой список означает отсутствие подходящих ID в ответе. Для известных ID используй resolve из примера. Он удаляет дубли, делит запросы по 200 и связывает ответы по ID независимо от порядка. Проверка существования ресурса не гарантирует право отправки.

## Показать выбранный эмодзи

До реализации предупреди владельца. Для отправленных ботом напрямую сообщений в личке, группе и супергруппе действует условие Telegram Premium у владельца или основание с дополнительными именами бота на Fragment. Не переноси льготу владельца на каналы и inline mode. Перепроверь условия целевого метода. Обычные Unicode-символы этого не требуют.

```python
from aiogram.types import (InputRichMessage, InlineKeyboardButton,
    InlineKeyboardMarkup, MessageEntity)
from rich_media import resolve, tag

async def examples(bot, uid, eid):
    st = (await resolve(bot, [eid])).get(eid)
    icon = tag(st)  # остановится, если точного ресурса или альтернативы нет
    body = (f'<h2>Ваш {icon} прогресс</h2>'
            '<tg-button-row align="center">'
            '<tg-button type="callback_data" data="lesson" style="primary">'
            f'{icon} Открыть урок</tg-button></tg-button-row>')
    rich = InputRichMessage(html=body)
    await bot.send_rich_message(chat_id=uid, rich_message=rich)

    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
        text="Открыть урок", callback_data="lesson", icon_custom_emoji_id=eid)]])
    await bot.send_message(chat_id=uid, text=f"{icon} Новый урок",
                           parse_mode="HTML", reply_markup=kb)

    alt = st.emoji
    entity = MessageEntity(type="custom_emoji", offset=0,
        length=len(alt.encode("utf-16-le")) // 2, custom_emoji_id=eid)
    await bot.send_message(chat_id=uid, text=alt+" Урок", entities=[entity], parse_mode=None)
```

Функция демонстрирует три отправки в тестовую личку. В проект переноси только нужную. Подключи callback «lesson». Для фото используй тот же tag в caption с HTML или entity в caption_entities с parse_mode=None. Для Rich Message в режиме blocks используй RichTextCustomEmoji(custom_emoji_id=eid, alternative_text=st.emoji) внутри списка text абзаца. Смотри media_card в примере. Для обычной inline-кнопки передай icon_custom_emoji_id, HTML в поле text не разбирается. В alert доступен простой текст, размести заказанный значок в самой карточке.

## Проверить результат

Сравни ID до отправки и в ответе через /ids. Для стандартного HTML проверь entities, для фото caption_entities, для Rich Message вложенные RichTextCustomEmoji. Базовый символ внутри tg-emoji обязателен и может быть виден в уведомлении. Если анимация не играет, проверь is_animated, is_video, доступность набора, права, клиент, энергосбережение и настройки воспроизведения. Если исчез сам ID, проверь способ отправки и сериализацию. Не подставляй другой набор или обычный символ молча. Если точного ресурса нет, запроси оригинал.

[MessageEntity](https://core.telegram.org/bots/api#messageentity) · [Sticker](https://core.telegram.org/bots/api#sticker) · [Получение эмодзи](https://core.telegram.org/bots/api#getcustomemojistickers) · [RichTextCustomEmoji](https://core.telegram.org/bots/api#richtextcustomemoji) · [Кнопки](buttons.md)

Для значка на веб-странице смотри [Premium Emoji внутри Mini App](miniapps.md#premium-emoji-внутри-mini-app).
