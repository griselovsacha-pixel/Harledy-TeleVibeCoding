# Приглашения, гостевой режим, подписки и рассылки

Для полноценного поиска с кнопками, страницами и обработкой /start открой [инлайн-режим](inline-mode.md). Выбери один обработчик поиска, чтобы два общих маршрута не перехватывали запросы друг друга.

## Из любого чата в личку

Выбери вход по задаче. Кнопки в [features.py](../assets/starter/features.py) предлагают поделиться ссылкой через [окно выбора чата](https://core.telegram.org/widgets/share) или скопировать строку через CopyTextButton (1–256 символов). Кодируй url и text отдельно через urlencode. При вложенной ссылке проверь сохранность ?start= и специальных символов. Не подставляй имя приглашённого без его действия. Telegram не сообщает об успешном копировании как о callback. Аналитика начинается с принятого /start.

Отдельный механизм Bot API 10.5 — ссылка `https://t.me/botinvite/<bot_username>` для владельца бота. Владелец может пригласить до 10 пользователей за раз. В служебном сообщении проверяй `message.write_access_allowed` и необязательное `inviter`. Не засчитывай его автоматически как переход по персональной ссылке и согласие на маркетинговые рассылки.

Для поиска публичных карточек из поля ввода включи inline mode только при настроенном обработчике. Пример возвращает открытый урок. Кнопка над результатами ведёт в личку, кнопка в самой карточке доступна и читателям чата. Обе используют один маршрут.

```python
from aiogram import Router
from aiogram.types import (InlineQuery, InlineQueryResultArticle, InlineQueryResultsButton,
    InlineKeyboardButton, InlineKeyboardMarkup, InputTextMessageContent, Message)
from aiogram.utils.deep_linking import create_start_link

discovery = Router()

def lesson_card(link):
    return InlineQueryResultArticle(id="lesson-1", title="Как работает Callback",
        input_message_content=InputTextMessageContent(
            message_text="Один вопрос о кнопках Telegram. Попробуй в личке."),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="Пройти урок", style="primary", url=link)]]))

@discovery.inline_query()
async def search(q: InlineQuery, bot):
    link = await create_start_link(bot, "lesson_1")
    match = not q.offset and q.query.strip().casefold() in ("", "урок", "callback")
    await q.answer(results=[lesson_card(link)] if match else [], cache_time=10,
        is_personal=True, next_offset="",
        button=InlineQueryResultsButton(text="Открыть урок в боте", start_parameter="lesson_1"))

@discovery.guest_message()
async def guest(m: Message, bot):
    if m.guest_query_id:
        link = await create_start_link(bot, "lesson_1")
        await bot.answer_guest_query(guest_query_id=m.guest_query_id, result=lesson_card(link))
```

Подключи discovery через dp.include_router до расчёта allowed_updates. В существующем CommandStart после регистрации добавь ветку для `command.args == "lesson_1"`, вызывающую общую функцию показа вопроса. Для другого параметра сохрани обычную обработку рефералов. Не вставляй приватные данные в карточку, которую могут отправить в группу. Для закрытого материала проверяй права в личке при каждом открытии. Факт выбора результата не гарантирует переход или завершение.

Гостевое сообщение доступно при supports_guest_queries, в том числе в чате, где бота нет. Обработай guest_message через [answerGuestQuery](https://core.telegram.org/bots/api#answerguestquery). В примере бот специализируется на одном уроке. Для каталога сначала сопоставь запрос с темой. Используй только разрешённый публичный контент. Запрос не даёт общий доступ к истории чата.

## Приватный канал с заявками

Различай поля ChatJoinRequest. Для стандартной заявки решение принимается через approveChatJoinRequest либо declineChatJoinRequest по chat.id и from_user.id при нужных правах. Для назначенного обработчика со специальным query_id действуют другие вызовы. Настройка supports_join_request_queries позволяет назначение, но сама по себе не назначает бота.

```python
from aiogram.types import ChatJoinRequest

@discovery.chat_join_request()
async def route_request(event: ChatJoinRequest, bot):
    if event.query_id:
        await bot.answer_chat_join_request_query(
            chat_join_request_query_id=event.query_id, result="queue")
```

Этот вариант сохраняет решение за администраторами. Обычную заявку оставляет без изменений. Для [запроса с query_id](https://core.telegram.org/bots/api#chatjoinrequest) уложись в 10 секунд. Варианты результата — approve, decline, queue. Если нужна анкета, первым ответом вызови send_chat_join_request_web_app с HTTPS URL и ID запроса. После проверки данных Mini App заверши запрос через answer_chat_join_request_query. Перед автоматическим решением сверяй доверенный chat.id, инициатора и согласованное правило. При неизвестном результате передавай на ручное решение.

Для связи по обычной заявке user_chat_id действует до пяти минут, пока заявку не обработали и другой администратор не связался с человеком. Не подменяй им from_user.id. Для награды используй реальное членство через getChatMember. Включи chat_member явно и выдай боту необходимые права. Для отслеживания блокировки самого бота используй my_chat_member. Тесты должны отличать заявку, подтверждение, повтор события, выход и повторное вступление.

## Уведомления по запросу проекта

Добавляй отправку уведомлений только при явной задаче. Источник события, аудиторию, частоту, канал, часовой пояс и согласование определяй по требованиям конкретного бота. Без таких требований не создавай планировщик или фоновую отправку.

Если нужны массовые уведомления, храни уникальное задание на пару (event_id, recipient_id), проверяй согласие и отключение перед отправкой. При редактировании уже одобренного содержания меняй редакцию и запрашивай новое согласование, если оно предусмотрено. Сохрани message_id по успешному ответу API. После сетевого таймаута с неопределённым исходом не повторяй доставку вслепую. При 429 учитывай retry_after и [текущие лимиты Bot API](https://core.telegram.org/bots/faq). Платную отправку включай только по согласованному бюджету.
