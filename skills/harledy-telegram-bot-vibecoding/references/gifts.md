# Telegram Gifts, Stars и выдача приза

## Каталог и стоимость

Для получения подарков, отслеживания новых мишек, проверки NFT и единиц последней перепродажи используй [распознавание подарков](recognition.md). Реализация с командами /catalog и /previewgift доступна в [presents.py](../assets/starter/presents.py).

Команда /gifts в [features.py](../assets/starter/features.py) читает getAvailableGifts и показывает пять вариантов с наименьшей ценой, отбрасывая исчерпанные позиции. Это предварительный просмотр. Для полноценной витрины храни отображённый снимок с ID варианта, сроком актуальности и кнопкой обновления. Чтобы отличать одинаковые эмодзи, покажи карточку с конкретным sticker.file_id и стоимостью. Сохраняй gift.id строкой. Выбирай подарок по ID, не по цене, символу или позиции в массиве.

| Объект | Подходящий метод | Что проверить |
| --- | --- | --- |
| Обычный подарок из каталога | getAvailableGifts, sendGift | gift_id, цена, лимиты, соответствие получателю |
| Существующий уникальный экземпляр | getUniqueGift(name=...) | Название конкретного экземпляра, номер, модель, фон, статус. Чтение не передаёт владение |
| Подарки профиля | getUserGifts или getChatGifts | Доступность, страницы и фильтры. Отсутствие в видимой выдаче само по себе не доказывает отсутствие владения |
| Управляемый бизнес-аккаунт | getBusinessAccountGifts, transferGift | business_connection_id, права, owned_gift_id, срок доступности и стоимость перевода |
| Средства бота | getMyStarBalance, getStarTransactions | Разделяй баланс Telegram, внутренние баллы, резервы и поступления от покупок |

Для обещания «любой NFT до лимита» сначала уточни, покупается подарок из каталога или передаётся уже принадлежащий продавцу экземпляр. Не обещай покупку произвольного уникального подарка только по результатам getUniqueGift. Проверь ограничения операции в [Telegram Gifts](https://core.telegram.org/bots/api#sendgift).

## Проверка перед выдачей

```python
async def quote(bot, gift_id, upgrade=False):
    items = await bot.get_available_gifts()
    gift = next((x for x in items.gifts if x.id == gift_id), None)
    if gift is None or gift.remaining_count == 0 or gift.personal_remaining_count == 0:
        raise ValueError("Выбранный подарок недоступен")
    if gift.is_premium:
        raise ValueError("Проверь право покупки Premium-позиции отдельно")
    if upgrade and gift.upgrade_star_count is None:
        raise ValueError("Стоимость улучшения недоступна")
    return gift.star_count + (gift.upgrade_star_count if upgrade else 0)

async def find_unique(bot, name):
    item = await bot.get_unique_gift(name=name)
    return item.name, item.number, item.model.name, item.backdrop.name, bool(item.is_burned)
```

В приложении отдели показ предварительной цены от действия, расходующего Stars. Параметр pay_for_upgrade увеличивает расход и требует отдельного решения. Перед подтверждением покажи получателя, выбранный подарок, базовую цену, улучшение, итог и остаток. Повторно запрашивай стоимость перед отправкой. При любом расхождении запрашивай новое подтверждение. Одинаковая цена не разрешает заменить выбранный подарок.

1. Сверь владельца заявки, права проверяющего, условия и уже выполненные выдачи. Заблокируй запись заявки и зарезервируй бюджет в транзакции. Используй одну операцию на приз и статус sending с владельцем обработки. Сохрани снимок цены, время и версию.
2. Работник, получивший эту операцию, выполняет `await bot.send_gift(user_id=recipient_id, gift_id=gift_id, pay_for_upgrade=upgrade)` только при подтверждении расхода. Для допустимой отправки в канал укажи chat_id вместо user_id. Лимитированные подарки в канал отправить нельзя. Получатель подарка, отправленного через sendGift, не может конвертировать его обратно в Stars.
3. Метод возвращает True при успехе. Собственный ключ операции не передаётся параметром sendGift. При таймауте после запроса не повторяй его автоматически. Отметь pending_reconciliation и сверь списания. При окончательном отказе освободи резерв. Уведомляй об успехе только после подтверждения. Не используй deleteBusinessAccountGift для отмены выплаты, он удаляет подарок без возврата Stars.
4. В тестах замени транспорт и убедись, что просмотр, смена цены, устаревшее подтверждение и повторное нажатие не вызывают покупку. Проверь две заявки, конкурирующие за последний доступный остаток.

## Сверка платежей

[StarTransaction](https://core.telegram.org/bots/api#startransaction) может содержать тот же ID для платежа и его возврата. Сохраняй направление, тип контрагента и операцию. У входящего платежа пользователя id совпадает с telegram_payment_charge_id. Не определяй направление только по числовому знаку. Не своди дробные части к float.

```python
def reconcile_row(tx):
    if (tx.source is None) == (tx.receiver is None):
        raise ValueError("Неоднозначное направление")
    incoming = tx.source is not None
    partner = tx.source if incoming else tx.receiver
    kind = getattr(partner, "transaction_type", partner.type)
    direction = "in" if incoming else "out"
    return {"key": (tx.id, direction, partner.type, kind),
            "amount": tx.amount, "nanostar_amount": tx.nanostar_amount or 0,
            "date": tx.date}
```

Читай `await bot.get_star_transactions(offset=offset, limit=100)` порциями до 100 записей. Сохраняй позицию после успешной фиксации страницы, повторно проверяй перекрывающийся диапазон и не удваивай проводки. Ключ примера различает обычный платёж и возврат. Если у события с тем же ключом отличаются сумма или время, сохрани расхождение для сверки. Для исходящего gift_purchase сверяй receiver.user.id, receiver.gift.id при наличии, сумму и временное окно. Несколько одинаковых кандидатов требуют ручной проверки. Не списывай внутренний баланс повторно за уже отражённое внешнее событие.
