# MAXIMUS — контракт первичного подключения webhook

C03, отдельный черновик. Согласованный владельцем URL и отсутствие других consumers сохранены в #211. Исходная версия Worker проверена побайтно 48955834499; 11 файлов Worker, конфигурации, зависимостей и реестров неизменны между 0.1.90 и 0.1.92. Это не разрешение на незаметное обновление и не подтверждение Telegram.

Последовательность после реального Telegram readiness:
1. Подготовить версию с двумя секретами и enabled, не переключая трафик. Получить exact UUID. Не использовать latest, не менять namespace или миграции, не публиковать секреты.
2. Проверить содержимое, bindings, namespace и прежнюю активную версию. Только затем переключить трафик на точный UUID, отдельным защищённым действием. Синтетически проверить 403 без заголовка и 400 с корректным заголовком и пустым JSON: ни одного валидного update или отправки сообщения.
3. Только при подтверждённом Worker и Telegram readiness зарегистрировать webhook одной попыткой с отдельным случайным секретом, allowed_updates=['message'], drop_pending_updates=false. max_connections=1 — консервативный начальный лимит для клуба, уменьшает параллельность. Сохранить очередь.
4. Прочитать состояние Telegram даже при неопределённом write. Не повторять write, не сбрасывать очередь, не удалять чужой webhook. REGISTERED означает только подтверждённую регистрацию, не реальную доставку. Проверить /start, /help и Mini App отдельно.
5. Rollback только к проверенному совместимому UUID с тем же Durable Object, с отдельным контролем webhook и секрета; хранилище не откатывается. Не выполнять автоматически.

Добавлен чистый контракт registerWebhookOnce с mock-only тестами. Он принимает доверенные adapters и точные evidence, не реализует Cloudflare/Telegram transport или production workflow. Входные проверки сами по себе не доказывают подлинность evidence, реальный адаптер обязателен. Между read и write нет транзакции across providers; сериализовать workflow и исключить внешние изменения. До actual Telegram readiness никаких production writes. Для создания версии предпочтительно исследовать GA Workers Versions API с явным inherit.version_id (не latest) или Wrangler versions upload --strict; требуется реальная проверка контрактов. Документация: https://developers.cloudflare.com/api/workers/versions/methods/create/ и https://core.telegram.org/bots/api#setwebhook.
