# MAXIMUS Cloud — кандидат

Решение владельца: Cloudflare Workers, не домашний ПК. Сайт и Mini App остаются на GitHub Pages. Участник не обращается к Worker; Telegram отправляет HTTPS POST /telegram, Worker отвечает через sendMessage. Серверный маршрут требуется проверить реально.

C01: общий `bot/command-core.mjs`, Node-адаптер сохранён; `bot/cloudflare-worker.mjs` использует тот же реестр выпуска. SQLite Durable Object сохраняет только update_id, время claim и состояние. Перед sendMessage claim фиксируется на диске. Повтор в течение 48 часов не отправляет сообщение снова. Неопределённый send или crash после claim могут потерять ответ, но не повторяют его; это не гарантия доставки. Alarm очищает истёкшие записи, возможны платформенные резервные копии. Логи только коды ошибок, observability отключена. Секретный заголовок, лимит тела 64 KiB, POST и точный путь, отдельная переменная MAXIMUS_ENABLED=0. До настройки выключено. Без сетевых вызовов в тестах.

C02: проверка реального workerd, точная фиксация CLI, dry-run, deploy только проверенного выпуска через защищённое GitHub Environment, сериализация, секреты и безопасный rollback с сохранением того же Durable Object. Не подключать deployment из PR.

C03: Cloudflare Free, workers.dev без домена, GitHub Environment и ограниченный токен CI. Telegram-токен только в secret binding, отдельный случайный webhook secret. Проверить getMe и текущий getWebhookInfo; не заменять неизвестный webhook, не сбрасывать очередь, не запускать polling вместе с webhook. Только после проверки фактического адреса включить MAXIMUS_ENABLED и установить webhook. C04: проверить с телефона в РФ без VPN, с выключенным ПК, повтор доставки, rollback и лимиты. Никаких токенов в Git или переписке.

Документация: [Workers](https://developers.cloudflare.com/workers/get-started/dashboard/), [SQLite storage](https://developers.cloudflare.com/durable-objects/api/sqlite-storage-api/), [GitHub Actions](https://developers.cloudflare.com/workers/ci-cd/external-cicd/github-actions/), [Telegram webhook](https://core.telegram.org/bots/api#setwebhook).
