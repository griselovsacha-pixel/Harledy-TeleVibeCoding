# Фото и GIF в сообщениях на aiogram

Сначала набросай порядок чтения. Если пользователь хочет «заголовок → фото → условия → GIF → кнопка» в одном сообщении, используй Rich Message. Отдельные sendPhoto и sendMessage создадут два сообщения. Для картинки между словами выбирай подходящий custom emoji. Полноразмерное фото или GIF занимает самостоятельный блок между абзацами.

## Фото или анимация с подписью

```python
from aiogram.types import FSInputFile

async def cover(bot, uid, keyboard):
    sent = await bot.send_photo(
        chat_id=uid, photo=FSInputFile("cover.jpg"),
        caption="<b>Мастерская</b>\\nВыберите урок ниже.", parse_mode="HTML",
        show_caption_above_media=True, reply_markup=keyboard)
    return sent.photo[-1].file_id

async def tutorial(bot, uid):
    sent = await bot.send_animation(
        chat_id=uid, animation=FSInputFile("tutorial.gif"),
        caption="<b>Как выбрать тему</b>", parse_mode="HTML",
        show_caption_above_media=False)
    return sent.animation.file_id
```

Вызывай нужную функцию отдельно. True показывает подпись сверху, False снизу. Для обычной подписи соблюдай лимит метода (до 1024 символов после разбора сущностей для этих вызовов). Через caption_entities можно задать custom emoji, тогда отключи parse_mode. Для изменения подписи используй edit_message_caption, для замены самого вложения — edit_message_media с InputMediaPhoto либо InputMediaAnimation, передавая нужную подпись заново.

Для анимации подходят GIF и немой H.264/MP4. Если важен звук, отправь видео. Для уменьшения размера собственной GIF попробуй `ffmpeg -i tutorial.gif -an -vf "fps=24,scale=trunc(iw/2)*2:trunc(ih/2)*2" -c:v libx264 -pix_fmt yuv420p -movflags +faststart tutorial.mp4`. Проверь плавность, цвет фона и размер. Этот вариант MP4 не сохраняет прозрачность. Не обещай автоматическое воспроизведение на каждом клиенте. Для оригинального файла без преобразования есть sendDocument, но такой документ не даёт тот же интерфейс просмотра.

## Фото и GIF между абзацами одного Rich Message

Для доступных Telegram прямых HTTPS-ссылок на файлы используй HTML. Задавай адреса в доверенном каталоге проекта. Проверяй схему и разрешённый домен до подстановки, не помещай приватные ссылки или токены в сообщение. HTML-экранирование защищает разметку, само по себе оно не проверяет адрес.

```python
from html import escape
from aiogram.types import InputRichMessage

async def send_lesson(bot, uid, photo_url, gif_url, title):
    body = (f'<h2>{escape(title)}</h2>'
            '<p>Сначала выберите тему.</p>'
            f'<figure><img src="{escape(photo_url, quote=True)}"/>'
            '<figcaption>Экран выбора</figcaption></figure>'
            '<p>Затем откройте первый урок.</p>'
            f'<video src="{escape(gif_url, quote=True)}"></video>'
            '<p>Проверьте себя одним вопросом.</p>'
            '<tg-button-row align="center">'
            '<tg-button type="callback_data" data="lesson" style="primary">'
            'Начать</tg-button></tg-button-row>')
    return await bot.send_rich_message(chat_id=uid, rich_message=InputRichMessage(html=body))
```

Здесь gif_url указывает на файл .gif. В Rich HTML для GIF применяется video. Для немого MP4 с гарантированным выбором типа анимации укажи InputRichBlockAnimation явно. В примере подключи callback «lesson» из стартера или свой обработчик. Никакого sendWidget, JS или parse_mode для тела Rich Message. Один ответ сервера даёт один message_id.

## Локальные файлы и Telegram file_id

Используй [rich_media.py](../assets/examples/rich_media.py) из каталога примеров. Передай ровно один формат содержимого InputRichMessage — blocks, html или markdown. В варианте blocks SDK собирает загрузку файлов вместе с сообщением. Предварительно отправлять фото в чат не требуется.

```python
from aiogram.types import FSInputFile
from rich_media import media_card, resolve

async def send_assets(bot, uid, emoji_id):
    found = await resolve(bot, [emoji_id])
    card = media_card(FSInputFile("cover.jpg"), FSInputFile("tutorial.gif"),
                      found.get(emoji_id))
    return await bot.send_rich_message(chat_id=uid, rich_message=card)
```

Для повторной отправки вызови `media_card(photo_file_id, animation_file_id, st)`. ID должны принадлежать этому боту и подходящему типу файла. Пример помещает эмодзи между словами, а фото и анимацию — между текстовыми блоками. Для макета без эмодзи достаточно собрать блоки отдельно.

```python
from aiogram.types import (InputRichMessage, InputRichBlockParagraph,
    InputRichBlockPhoto, InputMediaPhoto)

def page(photo_id):
    return InputRichMessage(blocks=[
        InputRichBlockParagraph(text="До фото"),
        InputRichBlockPhoto(photo=InputMediaPhoto(media=photo_id)),
        InputRichBlockParagraph(text="После фото")])
```

Для HTML с именованной загрузкой Bot API также описывает InputRichMessage.media. Например, `<img src="tg://photo?id=cover"/>` связывается с `media=[InputRichMessageMedia(id="cover", media=InputMediaPhoto(media=photo_id))]`. Имя cover — локальный ключ длиной 1–64 из латинских букв, цифр, дефиса и подчёркивания. Импортируй InputRichMessageMedia из aiogram.types. Прямые сетевые адреса и ссылки на описанные в media ресурсы — разные варианты. Не вставляй путь диска или голый file_id в src. При несовместимости парсера проверь вариант blocks.

## Галерея, замена и диагностика

- Для нескольких изображений внутри карточки помести img в tg-collage для общей композиции или tg-slideshow для последовательного просмотра. Общую подпись помещай в figcaption. Альбом sendMediaGroup возвращает несколько сообщений, GIF как InputMediaAnimation туда не входит.
- В ответе Rich Message ищи sent.rich_message.blocks и соответствующие photo, animation или video. Для вложенных блоков пример inspect_message обходит дерево. У обычного сообщения смотри sent.photo или sent.animation. Кэшируй file_id по боту, роли ресурса, версии и типу. Для замены Rich Message используй `await bot.edit_message_text(chat_id=uid, message_id=sent.message_id, rich_message=page(photo_id))`. Передай весь новый макет, сохрани нужные кнопки и проверь message_id.
- Если медиа отсутствует, проверь фактический метод, права отправки в чат, прямую доступность URL без cookies, тип файла и ответ API. Для диагностики отправь один блок в тестовую личку. Затем добавляй подпись, GIF, кнопки. Убедись, что осталась ровно одна карточка и нажатие доходит. Отдельно проверь клиент с отключённым автопроигрыванием и предпросмотр первого кадра.

[Rich HTML и блоки](https://core.telegram.org/bots/api#rich-messages) · [InputRichMessage](https://core.telegram.org/bots/api#inputrichmessage) · [Фото](https://core.telegram.org/bots/api#sendphoto) · [GIF](https://core.telegram.org/bots/api#sendanimation) · [Эмодзи](emoji.md)
