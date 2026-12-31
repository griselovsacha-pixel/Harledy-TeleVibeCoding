# Что учитывать в Bot API 10.5 и aiogram 3.34.0

Сверено 30 декабря 2026 года. Для следующего проекта начни с `python scripts/check_versions.py` в каталоге навыка с интерпретатором проекта. Он читает [Bot API](https://core.telegram.org/bots/api) и [PyPI](https://pypi.org/project/aiogram/), сравнивает текущую и установленную версии, находит отсутствующие имена методов и типов. Токен не нужен. Код 0 означает совпадение снимка и имён, 1 требует сверки изменений, 2 означает сбой получения или разбора страниц. Набор имён не гарантирует совпадения параметров или поведения серверов. При недоступной сети явно укажи дату снимка.

При изменениях прочти [новые выпуски Telegram](https://core.telegram.org/bots/api-changelog) и [aiogram](https://docs.aiogram.dev/en/latest/changelog.html) до текущей версии проекта, затем проверь конкретные поля через `python scripts/inspect_api.py getMe BotFullInfo setMySettings`. При изменении типа Update проверь allowed_updates, тестовые JSON, обработчики и режим webhook. Обновляй базу примеров после проверки совместимости. Не меняй версии ради совпадения чисел.

## Настройки без ручного поиска в меню BotFather

В Bot API 10.5 getMe возвращает BotFullInfo. Для аудита получай свежий get_me(), поскольку bot.me() кэшируется. Наличие нескольких имён не означает нескольких ботов. Идентичность определяй по id. Для ссылок бери актуальный username. Когда бот сменил имя, обнови ссылки во всех шаблонах.

```python
async def capabilities(bot):
    me = await bot.get_me()
    return {
        "id": me.id, "username": me.username, "aliases": me.active_usernames or [],
        "inline": me.supports_inline_queries, "placeholder": me.inline_query_placeholder,
        "private_topics": me.has_topics_enabled, "sidebar": me.has_topic_sidebar,
        "guest": me.supports_guest_queries, "join_queries": me.supports_join_request_queries,
    }

async def configure_search(bot):
    await bot.set_my_settings(supports_inline_queries=True,
                              inline_query_placeholder="Найти открытый урок")
    return await capabilities(bot)
```

Вызов configure_search меняет настройки. Делай это только по задаче владельца, после подключения inline_query. Запиши старые значения, передай только нужные поля и сверь результат. При откате отсутствующую подсказку сбрось пустой строкой. Поля privacy mode, can_join_groups, guest, доступ к бизнес-чатам и темам оцени по отдельности. Не переключай всё при запуске.

Для личной поддержки или нескольких проектов подойдут `has_topics_enabled=True` и `has_topic_sidebar=True`. Выбери, может ли пользователь создавать темы, через allows_users_to_create_topics. Передавай message_thread_id в последующие send-методы, в ключ диалога и задачи. Если пользователь может вести несколько тем, храни FSM по паре пользователь и тема с подходящей FSMStrategy. Баланс пользователя при этом общий.

| callback_query_mode для сообщений бота | Что приходит | Что проверять |
| --- | --- | --- |
| default | message, в том числе InaccessibleMessage | Тип Message до вызова edit_text |
| auto | Возможен inline_message_id вместо недоступного сообщения | Обе ветки и только что удалённое сообщение |
| inline | inline_message_id заменяет message | Нельзя полагаться на query.message.chat.id |

В стартере действия привязаны к личному сообщению и рассчитаны на default. Не включай inline для такого кода без переработки. Для обычной кнопки на сообщении, созданном через inline mode, также учитывай inline_message_id. Режим callback_query_mode и настройка supports_inline_queries решают разные задачи. Не придумывай отсутствующее поле callback_query_mode в BotFullInfo. Храни выбранный режим в конфигурации развёртывания.

## Новые действия в карточке

- `InlineKeyboardButton(text="Уже получено", disabled=DisabledButton())` передаёт пустой объект disabled. Не добавляй callback_data или url. Используй после подтверждённого результата. Старый callback всё равно проверь по БД. Отдельно покажи активный следующий шаг.
- `InlineKeyboardMarkup(inline_keyboard=rows, force_reply=True)` просит пользователя ответить и сохраняет кнопки. Выбери флаг при отправке, при редактировании менять его нельзя. Для формы проверяй, что ответ принадлежит нужному пользователю, сообщению и шагу.
- Для индивидуального вида общей карточки после нажатия изучи `EphemeralMessageParameters(callback_query_id=q.id, replace_callback_query_message=True)`. Учитывай доступность эфемерного ответа, отдельное подтверждение callback и ограничения конкретного метода. Если исходный callback пришёл из эфемерного сообщения, replace_callback_query_message должен быть False. Применяй editEphemeralMessage… для редактирования. Не редактируй общую карточку, если изменение относится только к одному человеку.
- В Rich Message удобно показать компактную таблицу результатов (InputRichBlockTable.is_compact), свернуть длинные условия (InputRichBlockExpandableBlockQuotation) и поместить кнопку в текст. Для цитаты используй ReplyParameters.quote_rich_texts, сверяя оригинал. Прежде чем добавлять JavaScript, оцени, достаточно ли такой карточки.

## Черновик ответа и кнопка остановки

Смотри [features.py](../assets/starter/features.py), функции stream, stop и demo. Команда /demo работает без API нейросети. Для реального генератора передай фабрику асинхронного генератора строк вместо example_chunks. При закрытии генератора освобождай соединение поставщика в finally. Полученные части должны быть приращениями текста. Если поставщик возвращает накопленный ответ, замени накопление присваиванием.

1. В личке создай уникальный ненулевой draft_id. Один и тот же ID связывает все версии одного черновика. Пустой text показывает индикатор ожидания. Черновик [sendMessageDraft](https://core.telegram.org/bots/api#sendmessagedraft) временный, примерно на 30 секунд. Для структурированного содержимого доступен sendRichMessageDraft.
2. Передавай полный текущий текст с can_stop=True. Не отправляй запрос на каждый токен. Буферизуй обновления и обрабатывай retry_after. Пока теги не закрыты, безопаснее передавать простой текст с parse_mode=None. Пример ограничен одним коротким ответом. Для длинного потока заранее раздели текст на законченные части до лимита метода.
3. Зарегистрируй stopped_message_generation. Сопоставь chat.id, message_thread_id и draft_id. Дай диспетчеру обрабатывать события параллельно. Останови ожидающий поток, не отправляй финальное сообщение после обработанной отмены. keep_on_stop оставляет лишь временный фрагмент. Для явного сохранения нужен sendMessage.
4. При успехе отправь итог один раз, освободи ключ при успехе, ошибке и отмене. При нескольких репликах храни владельца задачи и сигнал отмены в общем хранилище. В демонстрации используется словарь одного процесса. Если остановка пришла после отправки финала, она не отменяет уже выполненный сетевой вызов.

## Викторины, реакции и обратная связь

У `/quiz` из примера один правильный ответ. В [sendPoll](https://core.telegram.org/bots/api#sendpoll) используй correct_option_ids со строго возрастающими индексами от нуля. Старое correct_option_id помечено устаревшим. Для нескольких верных вариантов включи allows_multiple_answers. Для тренировки можно перемешивать варианты, контролировать повторный выбор и показывать объяснение. Добавление вариантов пользователями не подходит викторине.

Анонимная тренировка не выдаёт персональную награду. Для зачёта используй неанонимный опрос бота и poll_answer. При отправке сохрани poll.id и persistent_id верных вариантов. В PollAnswer возможны voter_chat без user и пустой список при отзыве голоса. Не начисляй за любое непустое поле. При изменяемых ответах пересчитывай итог после закрытия.

```python
def answer_state(answer, poll_id, expected):
    if answer.poll_id != poll_id or answer.user is None or not expected:
        return "ignore"
    if not answer.option_persistent_ids:
        return "retracted"
    return "correct" if set(answer.option_persistent_ids) == set(expected) else "wrong"
```

Для лёгкой обратной связи можно применить setMessageReaction и ReactionTypeEmoji при доступности выбранной реакции в чате. Для отслеживания изменений явно включи message_reaction и message_reaction_count и проверь административные права. Счётчик анонимных реакций не доказывает действие конкретного участника. Для точной оценки привяжи callback к ID урока и при повторе заменяй оценку пользователя.
