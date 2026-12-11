# MAXIMUS Cloud — кандидат

Решение владельца: Cloudflare Workers, не домашний ПК. Сайт и Mini App остаются на GitHub Pages. Участник не обращается к Worker; Telegram отправляет HTTPS POST /telegram, Worker отвечает через sendMessage. Серверный маршрут требуется проверить реально.

C01: общий `bot/command-core.mjs`, Node-адаптер сохранён; `bot/cloudflare-worker.mjs` использует тот же реестр выпуска. SQLite Durable Object сохраняет только update_id, время claim и состояние. Перед sendMessage claim фиксируется на диске. Повтор в течение 48 часов не отправляет сообщение снова. Неопределённый send или crash после claim могут потерять ответ, но не повторяют его; это не гарантия доставки. Alarm очищает истёкшие записи, возможны платформенные резервные копии. Логи только коды ошибок, observability отключена. Секретный заголовок, лимит тела 64 KiB, POST и точный путь, отдельная переменная MAXIMUS_ENABLED=0. До настройки выключено. Без сетевых вызовов в тестах.

C02: проверка реального workerd, точная фиксация CLI, dry-run, deploy только проверенного выпуска через защищённое GitHub Environment, сериализация, секреты и безопасный rollback с сохранением того же Durable Object. Не подключать deployment из PR.

C03: Cloudflare Free, workers.dev без домена, GitHub Environment и ограниченный токен CI. Telegram-токен только в secret binding, отдельный случайный webhook secret. Проверить getMe и текущий getWebhookInfo; не заменять неизвестный webhook, не сбрасывать очередь, не запускать polling вместе с webhook. Только после проверки фактического адреса включить MAXIMUS_ENABLED и установить webhook. C04: проверить с телефона в РФ без VPN, с выключенным ПК, повтор доставки, rollback и лимиты. Никаких токенов в Git или переписке.

Документация: [Workers](https://developers.cloudflare.com/workers/get-started/dashboard/), [SQLite storage](https://developers.cloudflare.com/durable-objects/api/sqlite-storage-api/), [GitHub Actions](https://developers.cloudflare.com/workers/ci-cd/external-cicd/github-actions/), [Telegram webhook](https://core.telegram.org/bots/api#setwebhook).

### C02 — техническая декомпозиция

1. Зафиксировать Wrangler 4.172.1 и соответствующий Miniflare 5.20261207.1 (проверены исходные package.json одного тега SDK); сформировать lockfile на GitHub-hosted runner, сверить зависимости и SHA-256, убрать временный bootstrap перед merge. Зафиксировать Node/npm после проверенного прогона.
2. Dry-run Wrangler без Cloudflare credentials; реальный workerd запускает именно полученный bundle, SQLite Durable Object и синтетический Telegram transport с запретом немокированного исходящего fetch. Проверить disabled, неверный secret, метод/маршрут, malformed/oversize, игнорирование групп, гонку и дедупликацию после перезапуска. Никаких реальных сообщений.
3. Отдельный доверенный workflow: только exact main, successful quality/runtime, GitHub Environment maximus-production, ручной read-only preflight, сериализация deployment и проверка версии; первый deploy строго MAXIMUS_ENABLED=0. Rollback без пересоздания Durable Object. Не подключать Telegram до отдельной приёмки C03.
4. Перед интеграцией согласовать VERSION/CHANGELOG/генерируемые страницы, exact CI, визуальную регрессию. Секреты Cloudflare владелец добавил; их действительность пока не проверена. Runtime/lockfile/deploy ещё не приняты. TESSERA repository-workflow применён по 14f8e4009b188c5e93996ed79da23246e295fdda.

C02 наблюдение: CI 48883602118, job 150331329828: Node 22.23.5, npm 10.9.9; npm ci и Wrangler dry-run PASS (59,67 KiB / gzip 12,69 KiB; MAXIMUS_ENABLED=0). Runtime FAIL: несуществующий export createFetchMock. В следующем кандидате используется проверенный исходный API Miniflare 5: convertV4MiniflareOptions, outboundService (полностью синтетический), resourcePersistencePath; lockfile перенесён из того же CI, bootstrap удалён, Node/npm зафиксированы, SHA-256 исходного файла проверяется в CI. Новый exact runtime ещё не принят.
