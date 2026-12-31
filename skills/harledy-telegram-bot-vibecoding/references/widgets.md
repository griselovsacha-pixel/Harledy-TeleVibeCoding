# Виджет прямо в сообщении

Проверь [доступность](https://core.telegram.org/bots/widgets#availability), [профиль HTML](https://core.telegram.org/bots/widgets), [sendWidget](https://core.telegram.org/bots/api#sendwidget) и [WidgetQuery](https://core.telegram.org/bots/api#widgetquery). На проверенной версии production доступен только личный чат пользователя с ботом. Сообщение защищено от пересылки. Группы, inline и пересылка описаны для тестовой среды. Копирование через copyMessage не подходит. На старых клиентах может быть видна только подпись при неподдерживаемом медиа. Дай команду, например /stats, и реализуй её.

## Собрать карточку

Для прогресса с одной кнопкой возьми [progress.html](../assets/starter/progress.html) и обработчик refresh из [bot.py](../assets/starter/bot.py). Подставляй пользовательские данные в textContent, не в HTML или исполняемый JS. Ограничь текст и числа, проверь версию структуры. HTML после отправки фиксирован, поэтому для нового макета отправляй новую карточку, сохрани поддержку старых запросов или дай путь обновления.

| Ограничение | Как проверить |
| --- | --- |
| Исходный HTML 1–32768 байт UTF-8, после zlib уровня 9 максимум 4096 | `python scripts/check_widget.py assets/starter/progress.html --query v1:stats`. Отправляй исходный HTML |
| chat_data и public_data до 1024 байт каждое, ответ до 1024 байт | Сериализуй JSON компактно, проверь `len(data.encode())` |
| Запрос 1–64 байта | Короткая команда с версией. Не передавай баланс, доступ или цену как доказательство |
| Один ожидающий запрос, до 5 запросов за 5 секунд на пользователя по виджетам бота | Временно блокируй кнопку, показывай ожидание, восстанавливай после ошибки. При RATE_LIMITED не запускай цикл |
| Ответ в течение 15 секунд | Ограничь медленные операции таймаутом. Долгую задачу сохрани в очередь, верни статус и обнови позже |

Виджет работает в QuickJS без сети. Не используй CDN, fetch, внешние шрифты, Telegram.WebApp или поля input. Включай стили и скрипты в документ. Для маленькой иконки разрешены встроенный SVG и поддержанные data-изображения. Будь осторожен с размером. Используй нативный button и переменные темы, например `var(--tg-theme-text-color)`. Для адаптивной карточки опусти width и height. Проверяй на узкой ширине и при длинных числах.

## Показать выбранный премиум-эмодзи

В профиле HTML виджета нет документированного нативного тега tg-emoji. Поле parse_mode обрабатывает подпись. Вынеси выбранный custom emoji в caption над виджетом или в icon_custom_emoji_id прикреплённой inline-кнопки. Если требование именно «внутри абзаца на кнопке», используй Rich Message из главы о кнопках. Для самостоятельного элемента дизайна внутри HTML можно встроить разрешённое изображение пользователя, явно назвав его статической иллюстрацией. Не заменяй заказанный ресурс без согласования.

```python
from pathlib import Path
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

async def show(bot, uid, icon_html, eid, state):
    body = Path(__file__).with_name("progress.html").read_text(encoding="utf-8")
    return await bot.send_widget(
        chat_id=uid, html=body, allow_queries=True, chat_data=state,
        caption=icon_html + "<b>Мой прогресс</b> · /stats", parse_mode="HTML",
        show_caption_above_media=True,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="Пригласить", icon_custom_emoji_id=eid,
                                 callback_data="invite", style="primary")]]))
```

Здесь icon_html — проверенный результат badge, eid — тот же ID, state — строка snapshot(row). Обработай `invite` через callback_query. Кнопка «Обновить» в HTML вызывает другой тип события.

## Данные и обмен

1. Сохрани в БД связь (chat_id, message_id) с объектом, владельцем и версией для операций над объектом. У стартера запрос только читает профиль самого отправителя. Не помещай приватные данные в public_data. В chat_data включай лишь то, что допустимо увидеть всем участникам чата.
2. При показе отрисуй `TelegramWidget.chatData`, подпишись на `chatDataChanged`. Для общего состояния используй publicDataChanged, для shared widget подключи watchPublicData(). Вызови ready() после первого отображения.
3. Вызови `TelegramWidget.request("v1:stats")` синхронно в обработчике нажатия. Получи Promise с `answer.result` (строка либо null). При TIMEOUT или BUSY покажи понятный повтор. Не запускай повторное списание при неопределённом результате.
4. В aiogram зарегистрируй `@router.widget_query()`, включи widget_query в allowed_updates. Проверь тип, команду, отправителя, чат, сообщение и права. На неизвестный запрос также дай answerWidgetQuery. Применяй эффект один раз по бизнес-ключу. Данные клиента не подтверждают внешнюю оплату.
5. Метод `await bot.answer_widget_query(widget_query_id=q.id, data=state)` отвечает только запросившему экземпляру. Метод `await bot.edit_message_widget_data(chat_id=q.chat.id, message_id=q.message_id, chat_data=state)` отдельно сохраняет снимок для повторного открытия. Для общего состояния shared widget используй editSharedWidgetData. Не обновляй неизменившийся снимок без необходимости.
6. Ответ и событие об изменении могут прийти в разном порядке. Для изменяемой карточки добавь серверную монотонную ревизию и игнорируй старые снимки. Сериализуй запись по сообщению. На повторном открытии сверяй состояние с сервером.

Проверь отказ при неверной команде, пустое состояние, невидимый виджет, медленный сервер, второе нажатие, устаревший снимок, смену темы и открытие после перезапуска. Браузерная имитация проверяет логику, отрисовку подтверждай отдельно в Telegram.
