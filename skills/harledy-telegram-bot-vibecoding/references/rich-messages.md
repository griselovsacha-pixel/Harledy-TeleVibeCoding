# Rich Messages · карточка внутри чата

См. также [фото и GIF между абзацами](rich-media.md) и [получение ID эмодзи через /ids](emoji.md).

Если пользователь говорит «виджет», выясни по поведению или коду, что ему нужно. Для таблицы, заголовков, раскрываемых условий и кнопок в тексте выбирай Rich Message. Признаки существующей реализации — sendRichMessage, rich_message.html, tg-button-row. Сохрани её при переносе между библиотеками.

| Задача | Отправка | Событие и обновление |
|---|---|---|
| Форматированный текст с клавиатурой снизу | sendMessage с parse_mode | callback_query, editMessageText |
| Структурированная карточка с кнопкой внутри | sendRichMessage с InputRichMessage | callback_query, editMessageText с rich_message |
| Локальная логика JavaScript в сообщении | [sendWidget](widgets.md) при фактическом доступе | widget_query, answerWidgetQuery, editMessageWidgetData |
| Форма, собственный сайт или запросы из браузера | [Mini App](miniapps.md) | WebApp API и проверенный серверный вход |

## Пример на aiogram

```python
from html import escape
from aiogram import F, Router
from aiogram.types import InputRichMessage, Message

cards = Router()

def card(title, count):
    return InputRichMessage(html=(
        f'<h2>{escape(title)}</h2>'
        f'<table bordered striped><tr><td>Уроков</td><td>{int(count)}</td></tr></table>'
        '<details><summary>Условия</summary><p>Каждый урок засчитывается один раз.</p></details>'
        '<tg-button-row align="center">'
        '<tg-button type="callback_data" data="lesson_count" style="primary">Обновить</tg-button>'
        '</tg-button-row>'))

async def send_card(bot, uid, count):
    return await bot.send_rich_message(chat_id=uid, rich_message=card("Прогресс", count))

@cards.callback_query(F.data == "lesson_count")
async def update(q, bot, lessons):
    m = q.message
    if not isinstance(m, Message) or m.chat.type != "private" or m.chat.id != q.from_user.id:
        return await q.answer("Открой личный чат", show_alert=True)
    await q.answer()
    count = await lessons.count_for(q.from_user.id)
    await bot.edit_message_text(chat_id=m.chat.id, message_id=m.message_id,
                                rich_message=card("Прогресс", count))
```

Передай сервис lessons через Dispatcher и подключи cards раньше общего callback. Для полностью готового примера смотри progress_card и refresh_stats в [bot.py](../assets/starter/bot.py). Там повтор неизменившейся карточки обработан отдельно. Для заказа проверь также принадлежность самого заказа по БД. Экранируй внешний текст, а шаблон и ключи действий создавай на сервере. Для выбранной иконки используй [правила custom emoji](buttons.md).

## Приёмка

Отправь карточку в тестовую личку. Убедись, что видны таблица, раскрывающийся блок и кнопка внутри сообщения. Измени тестовые данные и нажми «Обновить». Проверь callback, новое значение и прежний message_id. Повтори с неизменёнными данными. Если парсер отвергает разметку, сократи до одного абзаца и возвращай элементы по одному. Не пытайся запустить script или произвольный CSS в Rich Message. Отказ sendWidget сам по себе ничего не говорит о доступности Rich Messages.

[HTML Rich Messages](https://core.telegram.org/bots/api#rich-messages) · [Отправка](https://core.telegram.org/bots/api#sendrichmessage) · [Редактирование](https://core.telegram.org/bots/api#editmessagetext)
