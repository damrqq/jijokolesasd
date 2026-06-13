# Kolesa.kz Monitor

Бот для отслеживания новых объявлений на kolesa.kz с уведомлениями в Telegram.

## Возможности

- Мониторинг нескольких фильтров одновременно
- Фильтрация по марке, модели, году выпуска, цене, городу
- Уведомления в Telegram с фото, ценой и ссылкой
- Настраиваемый интервал проверки
- Хранение уже виденных объявлений (не дублирует уведомления)

## Установка

```bash
pip install -r requirements.txt
```

## Настройка

1. Скопируйте `.env.example` в `.env` и заполните:
   ```
   TELEGRAM_BOT_TOKEN=токен_от_BotFather
   TELEGRAM_CHAT_ID=ваш_chat_id
   CHECK_INTERVAL_MINUTES=5
   ```

   - Токен получить у [@BotFather](https://t.me/BotFather)
   - Chat ID узнать у [@userinfobot](https://t.me/userinfobot)

2. Настройте фильтры в `config.json`:

```json
{
  "filters": [
    {
      "name": "Toyota Camry до 15 млн",
      "make": "toyota",
      "model": "camry",
      "year_from": 2018,
      "year_to": 2024,
      "price_from": 0,
      "price_to": 15000000,
      "city": "almaty",
      "enabled": true
    }
  ]
}
```

### Параметры фильтра

| Поле | Описание | Пример |
|------|----------|--------|
| `name` | Название фильтра (отображается в уведомлении) | `"Toyota Camry"` |
| `make` | Марка автомобиля (slug) | `"toyota"`, `"bmw"`, `"mercedes"` |
| `model` | Модель (slug) | `"camry"`, `"5-series"` |
| `year_from` | Год выпуска от | `2018` |
| `year_to` | Год выпуска до | `2024` |
| `price_from` | Цена от (тенге) | `5000000` |
| `price_to` | Цена до (тенге) | `15000000` |
| `city` | Город | `"almaty"`, `"astana"`, `"shymkent"` |
| `enabled` | Активен ли фильтр | `true` / `false` |

### Поддерживаемые города

`almaty`, `astana`, `shymkent`, `karaganda`, `aktobe`, `taraz`, `pavlodar`, `oskemen`, `semey`, `atyrau`

## Запуск

```bash
python main.py
```

При запуске бот:
1. Отправляет сообщение о старте в Telegram
2. Немедленно делает первую проверку
3. Периодически проверяет новые объявления по расписанию

## Структура файлов

```
├── main.py          # Точка входа, планировщик
├── scraper.py       # Парсер kolesa.kz
├── notifier.py      # Отправка в Telegram
├── storage.py       # Хранение виденных объявлений
├── config.json      # Фильтры поиска
├── .env             # Токены (не коммитить!)
└── requirements.txt
```
