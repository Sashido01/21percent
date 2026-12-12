# MAXIMUS — восстановление неоднозначной активации

12.12.2026 UTC: run 49003617172 / gate 150725916248 PASS / activation 150726012990 FAILED. Telegram configuration 10/10 PASS; webhook absent; queue 0 на момент проверки. Initial disabled HTTP 404/405/503 PASS. В 17:26:04.9902357Z получен MAXIMUS_ACTIVATION_RESULT status REVIEW, reason DEPLOY_WRITE_UNCERTAIN, write_attempted=true. В exact source 0.1.96 этот результат возможен после чтения active UUID, равного target; первоначальный POST не подтверждён, причина отказа парсинга/транспорта неизвестна. Не повторять activate, не создавать версию, не использовать force, не регистрировать webhook.

Подготовлен отдельный GET-only Cloudflare / read-only Telegram recovery с проверкой origin run, source/tag/CI, exact step window, list + detail deployment UUID/time/source/100%, повторной проверкой inventory/namespace/module и invalid HTTP 403/400, webhook absent и main до/после. При несовпадении — отказ, без повторных записей. Результат ACTIVE_READBACK_VERIFIED не заменяет failed origin и не подтверждает write acknowledgement. Сначала можно выполнить существующий verify-active на main 0.1.96 для диагностики; он не доказывает deployment provenance. Реальный recovery и новое испытание rollback/reactivate потребуют отдельного допуска, а PR #220 — обновления pinned trial evidence. Не менять production до readback.

Схема deployment GET/list сверена с Cloudflare API: https://developers.cloudflare.com/api/workers/deployments/methods/get/ и https://developers.cloudflare.com/api/workers/deployments/methods/list/. Реальный формат ответа в инциденте ещё не подтверждён.

## Независимая проверка состояния

12.12.2026 17:34:35 UTC: verify-active 49004532569/job 150728941893 PASS, main 58202b62a34bc407ba7f5e9deedf454b0fbf715b. MAXIMUS_ACTIVE_READBACK подтвердил target 2362c7f6-3841-4282-8596-e157ed51a508, digest e1b5f0aabbcf45f758187ba05c4617943bc4745b09929cd800ba20b76d89eac8, enabled/bindings/namespace true, unauthorized 403, authenticated invalid 400. Не подтверждает ID deployment, write acknowledgement или текущий Telegram webhook. Recovery остаётся обязательным.

Сверены официальные GA Create/Get/List API: create ожидает success, result.id, strategy=percentage, versions; пример соответствует исходному парсеру, причина реального отказа не доказана. Не ослаблять проверку. Добавлен однократный transport write guard и фиксированные признаки формы ответа без raw JSON, идентификаторов, текстов ошибок или credentials. Диагностика относится только к будущим разрешённым операциям; не повторять failed activation.
