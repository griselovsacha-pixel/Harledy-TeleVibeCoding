![Harledy TeleVibeCoding](.github/cover.webp)

# Harledy TeleVibeCoding

**An Agent Skill for Telegram bot development, from idea to tested implementation.**

Навык для ИИ-агентов, которые создают, дорабатывают и тестируют Telegram-ботов на Python и aiogram 3. Включает практические инструкции, примеры API, готовые обработчики, SQL и тесты.

![Agent Skills](https://img.shields.io/badge/Agent%20Skills-compatible-2563eb)
![Python](https://img.shields.io/badge/Python-3.12-3776ab)
![aiogram](https://img.shields.io/badge/aiogram-3.x-229ed9)

[![skills.sh](https://skills.sh/b/griselovsacha-pixel/Harledy-TeleVibeCoding)](https://skills.sh/griselovsacha-pixel/Harledy-TeleVibeCoding)

## Подключение по ссылке

Передайте нейросети ссылку на этот репозиторий и следующий запрос.

```text
Установи и используй навык harledy-telegram-bot-vibecoding
из https://github.com/griselovsacha-pixel/Harledy-TeleVibeCoding
Прочитай SKILL.md и применяй его инструкции.
Загрузи всю папку навыка вместе с references, assets, scripts и agents.
Если постоянная установка не поддерживается, прочитай файлы
и применяй навык в текущей беседе.
```

[Открыть SKILL.md](skills/harledy-telegram-bot-vibecoding/SKILL.md) · [Текст SKILL.md](https://raw.githubusercontent.com/griselovsacha-pixel/Harledy-TeleVibeCoding/main/skills/harledy-telegram-bot-vibecoding/SKILL.md)

Для агентов с терминалом и поддержкой Agent Skills можно использовать CLI.

```bash
npx skills add https://github.com/griselovsacha-pixel/Harledy-TeleVibeCoding --skill harledy-telegram-bot-vibecoding
```

Выберите нужный агент и область установки в диалоге CLI. Затем попросите агента использовать `harledy-telegram-bot-vibecoding`. В Codex можно обратиться к нему как `$harledy-telegram-bot-vibecoding`. Если ваш агент поддерживает ручное подключение, поместите всю папку `skills/harledy-telegram-bot-vibecoding` в каталог навыков, предусмотренный его документацией.

Ссылка сама по себе не устанавливает файлы, не предоставляет доступ к GitHub, токен Telegram или разрешения на сервисах. Для чата без установки достаточно дать агенту доступ к тексту навыка и необходимых глав.

### ChatGPT и Codex

Репозиторий также содержит [манифест плагина](plugin.json) для упаковки навыка в формате Agent Plugins. Публикация в каталоге ChatGPT требует отдельной проверки OpenAI. До одобрения доступна установка навыка с GitHub.

## Возможности

| Направление | Руководство |
| --- | --- |
| Mini Apps, Premium Emoji в тексте и кнопках, загрузка, анимации, темы и жесты | [Mini Apps](skills/harledy-telegram-bot-vibecoding/references/miniapps.md) |
| Проверка initData, вебхуки, защита баланса и прав | [Безопасность](skills/harledy-telegram-bot-vibecoding/references/security.md) |
| Админ-панели, очередь заявок, роли, аудит | [Админ-панели](skills/harledy-telegram-bot-vibecoding/references/admin.md) |
| Telegram Business, входящие сообщения и права владельца | [Telegram Business](skills/harledy-telegram-bot-vibecoding/references/business.md) |
| Фото с подписью, GIF и картинки между абзацами | [Медиа внутри Rich Messages](skills/harledy-telegram-bot-vibecoding/references/rich-media.md) |
| Самостоятельный поиск Premium Emoji по смыслу, палитре и анимации | [Telegram Bot UI и Emoji Wivvi](skills/harledy-telegram-bot-vibecoding/references/emoji-search.md) · [Скрипт](skills/harledy-telegram-bot-vibecoding/scripts/find_emoji.py) |
| Команда /ids, Unicode, анимированные и Premium Emoji | [Эмодзи и ID](skills/harledy-telegram-bot-vibecoding/references/emoji.md) |
| Фото, GIF, TGS, WebM, стикеры и эмодзи | [Медиа](skills/harledy-telegram-bot-vibecoding/references/media.md) |
| Цветные кнопки, Premium Emoji, стикеры, алерты | [Buttons](skills/harledy-telegram-bot-vibecoding/references/buttons.md) |
| Таблицы, условия и кнопки внутри сообщения | [Rich Messages](skills/harledy-telegram-bot-vibecoding/references/rich-messages.md) |
| JavaScript в сообщении и ограничения сервера | [HTML Widgets](skills/harledy-telegram-bot-vibecoding/references/widgets.md) |
| Снимки SQLite, PostgreSQL и восстановление истории | [Data Protection](skills/harledy-telegram-bot-vibecoding/references/data-protection.md) |
| Проверка томов, миграций и отката | [Deployment Safety](skills/harledy-telegram-bot-vibecoding/references/deployment-safety.md) |
| Тексты бота и Mini Apps, разбор штампов, кнопки и ошибки | [Тексты интерфейса](skills/harledy-telegram-bot-vibecoding/references/copywriting.md) |
| Композиция, цвет, навигация, мотивация и удержание | [Design](skills/harledy-telegram-bot-vibecoding/references/design.md) |
| Архитектура aiogram, FSM, БД, вебхуки, платежи Stars | [Development](skills/harledy-telegram-bot-vibecoding/references/development.md) |
| Регистрация, уровни рефералов, баланс, идемпотентность | [Referrals](skills/harledy-telegram-bot-vibecoding/references/referrals.md) |
| Подарки, мишки, NFT, каталог, отправка и сверка | [Gifts](skills/harledy-telegram-bot-vibecoding/references/gifts.md) |
| Распознавание подарков, события, цены Stars и TON | [Recognition](skills/harledy-telegram-bot-vibecoding/references/recognition.md) |
| Кубик, дартс, баскетбол, футбол, боулинг, слоты | [Games](skills/harledy-telegram-bot-vibecoding/references/games.md) |
| TDLib, Telethon, OpenTele, безопасность форматов сессий | [Clients](skills/harledy-telegram-bot-vibecoding/references/clients.md) |
| Инлайн-режим, поиск через @username, выбор чата и переход в личку | [Inline mode](skills/harledy-telegram-bot-vibecoding/references/inline-mode.md) |
| Deep links, гостевой режим, согласованные уведомления | [Growth](skills/harledy-telegram-bot-vibecoding/references/growth.md) |
| Сверка новых функций и версий Telegram | [Updates](skills/harledy-telegram-bot-vibecoding/references/updates.md) |
| Тестирование, развёртывание и передача проекта | [Release](skills/harledy-telegram-bot-vibecoding/references/release.md) |

Навык сохраняет выбранный Premium Emoji ID и проверяет доступность нужной функции. Если Telegram или библиотека её не поддерживают, агент должен объяснить ограничение. Цены и каталоги запрашиваются из подходящего источника, результаты встроенных игр считываются из события Telegram. Для каждого нового проекта агент отдельно определяет условия начисления, выдачи и правила интерфейса.

## Структура

```text
skills/
  harledy-telegram-bot-vibecoding/
    SKILL.md         # Основная инструкция и карта задач
    agents/          # Настройки отображения и вызова
    references/      # 25 тематических руководств
    assets/starter/  # Python, SQL, HTML, зависимости и тесты
    scripts/         # Проверка API, версий и HTML
```

## Примеры запросов

- Создай Telegram-бота с цветными inline-кнопками, Premium Emoji и реферальной системой. Используй Harledy TeleVibeCoding.
- Проверь обработку подарков и NFT, добавь каталог с реальными ID и источником цен.
- Сделай интерактивную карточку прогресса и игру в баскетбол с обработкой результата Telegram.
- Проверь мой бот перед запуском. Разбери состояния, права доступа, повторные запросы и тесты.

## Проверка стартера

Из корня клонированного репозитория:

```bash
cd skills/harledy-telegram-bot-vibecoding
python -m venv .venv
source .venv/bin/activate
python -m pip install -r assets/starter/requirements.txt
python -m unittest discover -s assets/starter -q
python -m unittest discover -s assets/examples -v
python -m unittest discover -s scripts -q
python scripts/check_versions.py
python scripts/inspect_api.py InlineKeyboardButton
```

Демонстрационные баллы не являются реальными Stars. Для запуска учебного бота настройте отдельный тестовый токен и БД по [руководству выпуска](skills/harledy-telegram-bot-vibecoding/references/release.md). Не используйте ключи действующего бота в тестах. Не добавляйте секреты или пользовательские сессии в репозиторий.

## English quick start

Give your agent the repository URL and ask it to install and use the `harledy-telegram-bot-vibecoding` skill. Load the complete skill directory so the agent can follow relative links and use the examples. If installation is unavailable, ask the agent to read SKILL.md and its relevant references in the current conversation.

The skill covers modern Telegram Bot API capabilities, aiogram development, UI design, referrals, gifts and collectible gifts, Stars, built-in dice games, version checks, testing and deployment. Instructions and reference chapters are primarily in Russian. The agent is asked to respond in the user's language.

## Актуальность и источники

Базовая сверка примеров выполнена 30 декабря 2026 года. При применении навыка агент должен сверить актуальную стабильную версию API и установленную версию библиотеки, проверить поля и возможности целевого клиента. Документация может меняться.

- [Telegram Bot API](https://core.telegram.org/bots/api) и [changelog](https://core.telegram.org/bots/api-changelog)
- [Документация aiogram](https://docs.aiogram.dev/en/latest/) и [релизы](https://pypi.org/project/aiogram/)
- [Telegram Mini Apps](https://core.telegram.org/bots/webapps)
- [Agent Skills specification](https://agentskills.io/specification)
- [Skills CLI](https://github.com/vercel-labs/skills)

**Harledy TeleVibeCoding** · Независимый проект. Не является официальной разработкой Telegram или aiogram.
