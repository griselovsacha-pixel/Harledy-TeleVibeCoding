# Разработка на aiogram 3

## Спроектировать путь пользователя

Для каждого действия заполни строку «событие → проверка → запись → ответ → повтор». Например, на «Забрать бонус» бот получает callback, определяет человека по from_user.id, сверяет период и доступ, одной транзакцией регистрирует выдачу и показывает новый баланс. Повтор читает уже созданную запись. Для действия без записи, например «Помощь», достаточно отправить текст. Если задача учебная, показывай путь от входящего JSON до результата в чате и объясняй каждую изменённую функцию.

1. Создай тестового бота в @BotFather через /newbot. Подбери имя, username, краткое описание результата и понятный список команд. Убедись через getMe, что подключён нужный бот. В 10.5 это BotFullInfo. Для изменения настроек посмотри [setMySettings](https://core.telegram.org/bots/api#setmysettings). Не меняй privacy mode, группы или callback_query_mode без нужды.
2. Выбери минимальный стек. Для нового небольшого бота начни с одного Router и polling. В большом проекте раздели обработчики, сервисы правил, доступ к БД, построение экранов и фоновые задачи. Инициализируй соединения один раз на процесс. Не запускай второй polling с тем же токеном.
3. Составь схему БД и миграции, опиши переходы статусов и уникальные ключи. Финансовые величины храни целыми минимальными единицами или точным NUMERIC. Используй параметры SQL. Передавай пул через `dp.start_polling(bot, pool=pool)` или контекст middleware. В обработчике аргумент должен называться pool.
4. В [Router](https://docs.aiogram.dev/en/latest/dispatcher/router.html) регистрируй специфичные фильтры раньше общих, обработка обычно останавливается на первом совпадении. Подключи router до вычисления allowed_updates. Различай message, edited_message, callback_query, widget_query, chat_member, my_chat_member, inline_query, pre_checkout_query. Сервисный Update может не содержать text или from_user.
5. Собери первый рабочий путь целиком до добавления дополнительных экранов. Затем проверь отмену, повтор, пропущенное сообщение, перезапуск, отзыв разрешений, таймаут и обработку старых кнопок. Команды в меню должны иметь реальные обработчики.

## Состояние формы

Используй [FSM](https://docs.aiogram.dev/en/latest/dispatcher/finite_state_machine/index.html) для незавершённого диалога, постоянную БД для подтверждённых результатов. Ниже пример одношагового предпросмотра названия. Подключи его к Dispatcher. Если есть другие формы, согласуй общий маршрут отмены и порядок подключения.

```python
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message
from html import escape

forms = Router()
forms.message.filter(F.chat.type == "private")

class Draft(StatesGroup):
    title = State()

@forms.message(Command("title"))
async def begin(m: Message, state: FSMContext):
    await state.set_state(Draft.title)
    await m.answer("Пришли заголовок до 48 символов. Для выхода нажми /cancel")

@forms.message(Draft.title, Command("cancel"))
async def cancel(m: Message, state: FSMContext):
    await state.clear()
    await m.answer("Предпросмотр закрыт")

@forms.message(Draft.title, F.text, ~F.text.startswith("/"))
async def preview(m: Message, state: FSMContext):
    value = m.text.strip()
    if not 1 <= len(value) <= 48:
        await m.answer("Нужно от 1 до 48 символов. Попробуй ещё раз.")
        return
    await m.answer(f"<b>{escape(value)}</b>", parse_mode="HTML")
    await state.clear()

@forms.message(Draft.title, ~F.text)
async def ask_text(m: Message):
    await m.answer("Пришли заголовок текстом или нажми /cancel")
```

Порог 48 — решение для этой формы. При нескольких шагах используй update_data, get_data и clear после успешного сохранения. Для перезапусков настрой RedisStorage и срок жизни данных. Выбери стратегию по пользователю, чату и теме. MemoryStorage теряет данные при рестарте. Не полагайся на FSM для защиты от одновременных операций, используй ограничения БД.

## Права, навигация и медиа

- В callback проверяй query.from_user.id, роль и принадлежность записи. Автор сообщения с кнопкой обычно сам бот. Скрытая кнопка не даёт контроля доступа. Для администратора повторяй проверку на каждом шаге, включая ввод в FSM. В группах связывай личное действие с владельцем.
- Обработай query.message как Message, недоступное сообщение или None. В режиме inline_message_id редактируй через `await bot.edit_message_text(inline_message_id=q.inline_message_id, text=text)`, когда это уместно. Если исходный чат недоступен для нужной проверки, ответь на callback предложением открыть личку. Не считай inline ID доказательством прав.
- Для текста используй sendMessage и editMessageText, для подписи — editMessageCaption, только для клавиатуры — editMessageReplyMarkup. Сверяй лимит конкретного метода после разбора сущностей. Для sendMessage это 1–4096 символов. Делить текст с HTML можно только по завершённым блокам. Для пользовательской строки используй escape или aiogram.utils.formatting. При передаче entities выключи конфликтующий parse_mode.
- Для первой локальной загрузки используй FSInputFile, например `sent = await m.answer_photo(FSInputFile(path), caption="Каталог")`. Проверь sent.photo перед сохранением `sent.photo[-1].file_id`. Для группы медиа передай подпись нужному элементу, кнопки вынеси отдельным сообщением, если метод их не принимает.
- При inline-поиске верни ответ через answerInlineQuery. Персональные данные не выноси в общий кэш. Для персональной выдачи используй is_personal=True, подходящий cache_time и перепроверку прав при выборе. Текст публичного результата может увидеть весь чат.

## Mini App и доверие к данным

Мини-приложение с формой или запросами к серверу открывай через WebAppInfo с HTTPS URL в подходящем контексте, например в личном чате. С клиента передай исходную строку Telegram.WebApp.initData своему серверу. Не доверяй полям initDataUnsafe. Пример серверной проверки со сроком 5 минут и допуском часов 30 секунд для обмена на собственную сессию.

```python
from time import time
from aiogram.utils.web_app import safe_parse_webapp_init_data

def verified_uid(raw, token):
    data = safe_parse_webapp_init_data(token=token, init_data=raw)
    age = time() - data.auth_date.timestamp()
    if not data.user or not -30 <= age <= 300:
        raise ValueError("Открой приложение заново")
    return data.user.id
```

Верни контролируемый отказ при невалидных входных данных. Ограничь размер запроса, предотвращай повтор обмена там, где нужен одноразовый вход. Токен остаётся на сервере. Для каждого списания повтори проверку прав и уникальности операции. [Проверка Mini Apps](https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app).

## Telegram Stars

При продаже цифрового товара внутри Telegram используй [Stars](https://core.telegram.org/bots/payments-stars). Сначала сохрани заказ с покупателем, товаром, суммой и состоянием pending. Укажи непрозрачный payload, один LabeledPrice в целых XTR, пустой provider_token. Пример для товара стоимостью 10 Stars.

```python
from aiogram.types import LabeledPrice

async def invoice(bot, uid, order_ref):
    await bot.send_invoice(chat_id=uid, title="Дополнительный урок",
        description="Доступ к одному уроку", payload=order_ref,
        currency="XTR", provider_token="", prices=[LabeledPrice(label="Урок", amount=10)])
```

В pre_checkout_query за 10 секунд сверь заказ, покупателя, валюту, сумму и доступность, ответь `await q.answer(ok=True)` либо `await q.answer(ok=False, error_message="Обнови заказ")`. Только при message.successful_payment ещё раз сверь поля, уникально запиши telegram_payment_charge_id и поставь выдачу в очередь той же транзакцией. Повтор оплаты одного заказа с другим charge_id разбери отдельно. Для возвратов используй refundStarPayment и журнал, учитывай refunded_payment. Реализуй /paysupport, покажи условия покупки и контакт поддержки. Проверяй в тестовой среде без реальных трат.

## Карта документации

Для каждой новой возможности сверяй метод Telegram, типы входа и результата, ограничения чата, права, возврат при ошибке и наличие в SDK. У aiogram имена методов в snake_case, типы из aiogram.types, запросы из aiogram.methods. Не переноси синтаксис executor и message_handler из 2.x. Для более редких задач используй [список методов](https://docs.aiogram.dev/en/latest/api/methods/index.html), [типы](https://docs.aiogram.dev/en/latest/api/types/index.html), [обновления](https://core.telegram.org/bots/api#update), [встроенный режим](https://core.telegram.org/bots/api#inline-mode), [объекты Telegram Business](https://core.telegram.org/bots/api#businessconnection) и [команды BotFather](https://core.telegram.org/bots/features#botfather).
