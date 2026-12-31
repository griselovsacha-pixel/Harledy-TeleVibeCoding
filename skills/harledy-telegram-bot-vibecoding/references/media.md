# Медиа · от исходника до отправки

См. также [фото и GIF между абзацами](rich-media.md) и [получение ID эмодзи через /ids](emoji.md).

## Выбрать формат

| Материал | Подготовка | Отправка |
|---|---|---|
| Фото или баннер | Сохрани исходник, проверь читаемость на маленьком экране | sendPhoto для превью, sendDocument для оригинала |
| GIF или короткая анимация | GIF либо H.264 в MP4 без звука | sendAnimation |
| Ролик со звуком | Совместимый MP4 с корректной ориентацией | sendVideo |
| Статический стикер | PNG или WebP с прозрачностью, одна сторона 512 px, вторая до 512 px | sendSticker |
| Векторный стикер | TGS, 512×512, 60 кадров/с, цикл до 3 секунд, до 64 КБ | sendSticker |
| Видеостикер | WebM VP9 без звука, до 30 кадров/с, до 3 секунд и 256 КБ, одна сторона 512 px, другая до 512 px | sendSticker |
| Видеоэмодзи | Аналогичный WebM, ровно 100×100 | После добавления в набор используй custom_emoji_id |

Для TGS рисуй векторными контурами, держи элементы в границах кадра. Экспортируй через Bodymovin-TG. Исключи неподдерживаемые эффекты, изображения, текстовые слои, маски и выражения. Обычный Lottie JSON не становится TGS от переименования. Сравни начало и конец цикла. Для видео из собственного исходника попробуй

```sh
ffmpeg -i input.mov -t 3 -an -vf "fps=25,scale=512:512:force_original_aspect_ratio=decrease:force_divisible_by=2" -c:v libvpx-vp9 -pix_fmt yuva420p -b:v 480k sticker.webm
python scripts/check_media.py sticker.webm
python scripts/check_media.py emoji.webm --emoji
python scripts/check_media.py motion.tgs
```

Запускай только команду для своего файла. Для видеоэмодзи впиши изображение в квадрат с полями до 100×100 без растяжения. При превышении размера снизь битрейт или длительность. Проверь прозрачность на двух фонах. [Скрипт](../scripts/check_media.py) использует ffprobe для видео, ограничивает распаковку TGS и проверяет основные параметры. Он не проверяет все эффекты, пригодность цикла или принятие файла сервером.

## Вызов и повторное использование

```python
from aiogram.types import FSInputFile
async def preview(bot, chat_id, path):
    sent = await bot.send_animation(chat_id=chat_id, animation=FSInputFile(path),
                                    caption="Как открыть каталог")
    if sent.animation:
        return sent.animation.file_id
# await bot.send_animation(chat_id=chat_id, animation=saved_id)
# await bot.send_sticker(chat_id=chat_id, sticker=FSInputFile("sticker.webm"))
```

Кэшируй file_id по боту, типу медиа и версии ресурса. file_unique_id годится для сравнения, отправить по нему нельзя. При замене файла обнови кэш. Для альбома собери InputMediaPhoto или InputMediaVideo и вызови send_media_group, навигацию отправь отдельно. Для замены карточки проверь допустимые типы editMessageMedia. При ошибке загрузки сохрани понятное действие повтора.

Для набора подготовь InputSticker с подходящим format и emoji_list, проверь владельца и короткое имя, вызови createNewStickerSet, для дополнения addStickerToSet. Сверь результат через getStickerSet. Для иконки кнопки выбирай именно custom_emoji_id из набора эмодзи. [Правила Premium](buttons.md). Для аватара используй настройки профиля нужного бота и отдельно проверь превью круглой обрезки. Для значка загрузки Mini App открой [отдельную инструкцию](miniapps.md).

[Требования к файлам](https://core.telegram.org/stickers) · [Стикеры Bot API](https://core.telegram.org/bots/api#stickers) · [Анимации](https://core.telegram.org/bots/api#sendanimation)
