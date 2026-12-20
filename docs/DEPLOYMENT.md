# Установка на сервер и Telegram

Установите Docker Engine и Docker Compose v2. В корне выполните `cp .env.example .env` и `chmod 600 .env`. Заполните DB_PASSWORD и MASTER_KEY разными случайными строками, например результатами отдельных вызовов `openssl rand -hex 32`. Для пароля БД используйте символы, допустимые в URL. MASTER_ID задаёт Telegram ID первого мастера или строку admin для браузерной установки. PUBLIC_URL укажите в виде https://map.example.org без пути. Локально без Telegram допустимо оставить адрес пустым.

```bash
docker compose up -d --build
docker compose ps
```

При недостатке места для сборки Node в Docker используйте Node 24 на хосте и альтернативный вариант

```bash
npm ci
npm run build
docker compose -f compose.yaml -f compose.runtime.yaml up -d --build
```

Сервис доступен на 127.0.0.1:8102. Поставьте перед ним HTTPS-прокси с поддержкой WebSocket и ограничением размера запросов до 12 МБ. Для Caddy достаточно адреса домена и директивы `reverse_proxy 127.0.0.1:8102`. Ограничьте частоту /api/login. Ведите один процесс API. PUBLIC_URL проверяется на POST и WebSocket. Откройте домен и войдите MASTER_KEY. Первичные ID и ключ считываются при создании базы. Для дальнейшей смены назначьте ещё одного мастера в «Пользователи», войдите им и измените старую запись. Смена прав отзывает сессии. Пустое поле ключа у участника оставляет только вход через Telegram.

## BotFather

1. В официальном @BotFather используйте /newbot. Задайте имя и уникальный username с окончанием bot. Запишите полученный токен в BOT_TOKEN, username без @ в BOT_NAME.
2. В /mybots выберите бота и настройте Main Mini App с HTTPS-адресом PUBLIC_URL. Для /setcommands используйте start, map, time, weather, help, admin с описаниями. Кнопку меню бот установит при запуске.
3. Через «Мастер → Пользователи» внесите числовые Telegram ID. Незарегистрированный участник увидит свой ID при обращении в личный чат бота.
4. Запустите `docker compose --profile telegram up -d --build`. Для варианта со сборкой на хосте добавьте оба параметра -f из команды выше. В группе используйте https://t.me/USERNAME?startapp=map . Личные чаты используют WebApp-кнопку. Настройте права бота на отправку, если нужны ответы в группе.
5. Необязательные объявления требуют NOTIFY_CHAT_ID, включённой опции в настройках кампании и согласия при публикации. В течение 10 секунд несколько объявлений объединяются. Пропущенные при остановленном боте объявления не воспроизводятся.

## Полная копия

```bash
umask 077
docker compose exec -T db pg_dump -U postgres -Fc postgres > campaign.dump
docker compose exec -T db pg_restore -l < campaign.dump
```

Проверяйте восстановление сначала в отдельной установке. Сохраните копию текущей базы перед заменой. Остановите app и bot. Следующая операция заменяет данные, включая сессии и изображения.

```bash
docker compose exec -T db pg_restore --clean --if-exists --single-transaction -U postgres -d postgres < campaign.dump
docker compose up -d
```

Храните отдельно .env, копию PostgreSQL и соответствующий релиз тайлов. Локальную SQLite копируйте при остановленном сервере. JSON из редактора содержит состояние мира без файлов, учётных записей и пользовательских отметок.
