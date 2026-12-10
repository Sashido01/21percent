# Текущее состояние и цель

Актуализация: 10.12.2026. Источник фактов — GitHub refs, CI и решения владельца; этот файл только рабочий указатель.

## Миграция GitHub-логина — DONE

0.1.56 `049726f7c0db7dae28d4df3a7894b9af58a299b5`, PR #174, 245 файлов проверены (206 текстовых, 39 бинарных), 52 изменены. Main quality 48289063256/public 48289063389/Pages 48289060967/maintenance 48290393003/tag PASS. 103 публичных ресурса побайтно совпали, About readback и запуск Telegram подтверждены. Владелец 09.12 подтвердил ручное сканирование опубликованного QR. Локальный remote DEFERRED (GitHub-only).

## Активная цель SIGNAL-NAV

Статус: IN_PROGRESS — #193. Решение владельца 10.12.2026: визуальная основа принята, главная — только компактная стартовая карта, остальные разделы — согласованные экраны; на компьютере и телефоне без прокрутки либо с минимальной прокруткой. Длинные материалы могут прокручиваться в своём разделе. Сохранять доступность, исходный рубль, MAXIMUS, обе темы, URL Mini App. S2 DONE, новые анимации и сервисы вне цели.

Защищённый main 0.1.75 `f97e71a9b721e67dadb0e115ed5f0ae25fb88b81`, tree `6be64c23dace0a2b879c8ca70eff7d1a2092cfb1`. PR #192 quality 48549173464/public 48549173562 PASS; архив 16408018972 SHA-256 `2de56aa1c1fe1b5344a0f5a044538a652b84374d006d27b5e044286b37d3f457`, 70/70 PNG, 68/70 пар идентичны; оба оригинала сверены. Main quality 48554497475/public 48554497357/Pages 48554495700/maintenance 48555888020 PASS, точный тег v0.1.75 подтверждён. #119 закрыта владельческой приёмкой (комментарий 7587821481). Исторические доказательства — #119, не дублировать. База cold transfer главной 452766 Б, warm 0 Б; лабораторные показатели, не универсальный лимит.

N01/N02: 0.1.76 интегрирована `537293d7ec8c19678321f7e506e9fb29c3066484`, tree `dc201488f819bb9f78fec11c9e45e80002e2c90d`, PR #194 exact head `618b0fc50d4f71e6efa5014b756e6fc88e4fd72c`, quality 48572162165/public 48572161948 PASS. Архив 16417967246 SHA-256 `740c0d3b55cb75fa8c5af401a3b092b12ddbb18f03a75a7e3508ac96a16870b1`, 70/70 PNG и оригинальные WebP подтверждены, 28/70 пар идентичны; report commit c753f2bc3027a98dd63b47ab49bbefc45bc4ec8b имеет то же дерево. Обе темы 1440/1920/390 и экран лекций просмотрены. Main quality 48593166338/public 48593166455/Pages 48593164704/maintenance 48594908990 PASS; точный тег v0.1.76 подтверждён. Сохранены десять адресуемых экранов, no-JS, hash, Back/Forward, вложенные ссылки, исходный рубль. Старые hero и index-strip перенесены в #ecosystem, в main нет прямых детей вне адресуемых секций. Из exact job 149242828731: overflowY обеих тем до исправления hero/index-strip → после: 1920×1080 1016→99 px; 1440×1000 1033→117; 390×844 3662→2386; 320×800 3802→2534. 0.1.76 — архитектурная база, не утверждение компактности. N01/N02 DONE.

N03a 0.1.77 интегрирована `a5a6045710d29e34e2774b168496176ceb9a3451`, tree `7375e0b206c5a1ebdf4831e81f1322d9629ef0b1`. PR #195 head `5adb5e69151101834bdb56d14df62d6e8c11d331`, quality 48612858323/public 48612858302 PASS. Архив 16436358950 SHA-256 `7f0f481cbcea22b0b68d90c0e6ef3415f0524803a20c6fd94e2ee3c912ab3a38`: 70/70 PNG, 66/70 идентичны; только desktop/fullhd home light/dark изменены, оба оригинальных WebP проверены. Report merge commit `6d55da345b77b22a6a51bbebde2f763b7486c5c5` имеет то же дерево. Обе темы 1440/1920 просмотрены: нулевая прокрутка, предупреждение и ссылки сохранены. Exact job 149389648033: 1440×900/1920×1080 в обеих темах documentHeight=viewport, overflowX/Y=0, 19 видимых ссылок, все цели ≥44 px и внутри экрана; desktop 1440×1000 screenshot overflowY=0. Main quality 48616651435/public 48616651136/Pages 48616649319/maintenance 48618222811 PASS, точный тег v0.1.77 подтверждён. N03a DONE.

N03b 0.1.78 интегрирована `314bc05623eceab9fd3b019ba923993b956df62d`, tree `d8488de7184d501eadc126c82a0be78712d6111f`, PR #196 exact head `995addd4023b569c435c912fa3588ae1c57c6481`, quality 48619863227/public 48619863384 PASS. Archive 16443150030 SHA-256 `7de00e091279995feb5d8f9116003962693e645036851579a0bd6847e7ad5f7e`; 70/70 PNG verified, 52/70 identical, 18 changed at mobile/tablet (including header on interior screens), original SIGNAL ROOM WebP unchanged. Report commit e335721506519ac772d1c1f1f9aae87bf10346d5 same tree. Exact job 149414868042: overflowY both themes 320×568=274, 320×800=42, 360×640=162, 390×844=0, 430×932=0, 768×1024=0; overflowX=0; desktop 1440×900/1920×1080 remain zero. Both 390×844 screenshots viewed. Narrow screenshot 320×800 separately reports 18 px because capture environment differs from browser viewport gate; do not conflate. No-JS, native navigation, calculator and offline ruble gates PASS. Performance (same-run historical A/B): root cold transfer 189599→461396 B, warm 0 B; universe 71080→250064 B, warm 0 B, page errors 0. These are historical-baseline comparisons, not direct 0.1.77 comparisons. Main 48622495745 quality/48622495815 public/48622493566 Pages/48624049966 maintenance PASS; exact v0.1.78 tag matches 314bc05623eceab9fd3b019ba923993b956df62d. N03b DONE.

N03c 0.1.79 интегрирована `a7d87332b122a1554c09b970e3a855089dd97dce`, tree `36250c33eef36c6de33457c851fb43a211cf3300`, PR #197 exact head `f5b95e1ceeb9a68300823bdb58d7ecb8d4e85e79`, quality 48625675343/public 48625675472 PASS. Archive 16444633877 SHA-256 `99dc6cef6df8301b17fdfee1e128f9c6f213298520878444facbfadea2e8d7ea`; 74/74 PNG verified, 68/74 identical to same-run baseline, 6 changed (tablet-menu-boundary/tablet-wide-home/landscape-phone-home in both themes), original WebP SHA unchanged. Report commit db5ed33f1d8c73eea40a42ce55e694d80f528ebb same tree. Exact job 149435604024: both themes 820×1180, 1024×768, 1199×900 overflowY=0; 844×390=60; X=0; 17 visible links; previous desktop and portrait results retained. Landscape light/dark and tablet light inspected: navigation fits, footer below short landscape. Desktop screenshot overflowY: 1200×900=233, 1256×1069=84, 1439×1000=149. Main 48628628007 quality/48628628348 public/48628624842 Pages/48630108788 maintenance PASS; exact v0.1.79 matches a7d87332b122a1554c09b970e3a855089dd97dce. N03c DONE.

N03d 0.1.80 integrated `4b7b52fb983e189b471d5044cab56fe521083ba2`, tree `f9aa44ab6fd8e3e84d60427701bd477c9c77dfa4`, PR #198 head `4a4321b0bd2b7389a2d2845c434afde11f16b718`, quality 48629355051/public 48629355048 PASS. Artifact 16447981364 SHA-256 `b23d8c1aeb496d71c1f74be59afb1b95d2dab01dc9db8812432f5a35703fca8e`, 76/76 PNG and original WebP SHA independently checked, 68/76 pairs identical; only desktop-menu-boundary/desktop-short-home/desktop-owner-edge/desktop-wide-boundary changed in both themes. Report merge commit `8f20af4017055b0f19acd47aa0eaeed53e47d488` has same tree. Exact job 149448721306: both themes 1200×900/1256×1069/1439×1000/1440×900/1920×1080 overflowY=0; 1280×720=186; 1366×768=144; X=0. 390×844 root font 32px (200%): X=0, Y=1058, footer reachable/focus true. Separate screenshot at 1366×768 reports 87 px; do not conflate measurement environments. Viewed 1200 light and 1366 dark; short-window footer below viewport; minor line break of MAXIMUS action label at 1200 remains legible. N03d REVIEW until main gate/tag. Real-device/Telegram acceptance remains N05.

N04a candidate 0.1.81: scoped common interior screen frame, nine root screens (research/ecosystem/feed/library/practice/projects/community/achievements/mascot), SIGNAL ROOM warm/light and dark palette, consistent headings/surfaces/card border rhythm, full-height short screens with footer in normal flow, long content naturally scrolls. No changes to data, markup generation, link IDs, functionality or separate universe/oasis/ruble routes; accepted opening unchanged apart from version query. Explicit CSS selectors use native direct/descendant :target and do not nest :has. New exact browser check all nine screens × two widths (390×844, 1440×900) × both themes = 36 cases, heading containment, title/background contrast ≥4.5, complete eight-link menu, footer position, native return and opening scope. Add eight views covering missing root screens/widths (92 total screenshots). No claim of visual acceptance before exact CI and image review. N04b: assess residual visual consistency and navigation/focus gaps, N05 full acceptance. Five QA branches retained. Next: main gate/tag 0.1.80 and exact candidate evidence.

Main 0.1.0 `7ce447f4a8c5bc85ecfc03a5ff80cf202ab8068d`: quality 47081480133, Pages 47081478565, public 47081480206 PASS; maintenance 47082605359 attempt 2/job 144196122640 PASS, `RELEASE_VERIFIED v0.1.0` (аннотированный tag object 474d97c6c1c3958d78859f2d47b49e1a74e493f9, release id 467551621). Публичный GET 47089854607/job 144195599737 подтвердил точные заметки и флаги; временная диагностика удалена. Причина первоначального несовпадения не установлена. #108 DONE.

0.0.98 интегрирована e7c030c6305575b711e787747a336c7412b1aec8, PR #107 CI 46971463338/public 46971463271 PASS, main CI 46974096575, Pages 46974094797/public 46974096404, maintenance 46975295845 и точный тег PASS. 94 JS, 56 Python, 64 скриншота, исправлено переполнение на 1024 px. Каркас /universe/ — шесть направлений и ядро, без новых публичных файлов. S1 DONE после подтверждения владельца 03.12.2026, S2 отложен за пределы релиза. [Критерии #103](https://github.com/TalonSQU/21percent/issues/103). Исходный transfer 71080/0 Б, кандидат 74811/0 Б, +3731 Б (CSS 3476, HTML 255), 12 timing entries; медиана load 67,9→68,6 мс без кеша, 35,7→35 с кешем. Главная 196953 Б, 10 предупреждений REVIEW, четыре на неизменённой лекции, 0 ошибок страницы.

0.0.99 интегрирована `6079626698a087be0efda213723c4f140f0eeaa6` (#109), PR quality 46980281249 и public 46980281235 PASS, main Pages 47060625536/public 47060628525 PASS; main quality 47060628494, maintenance 47061548138 и точный v0.0.99 PASS. Механизм подготовки релиза: обычные микротеги неизменны, релизный X.Y.0 (кроме 0.0.0) должен иметь аннотацию и точный SHA. GitHub Release создаётся только при наличии явных заметок releases/vX.Y.0.md в точном проверенном main, успешных quality/public и полном комплекте тегов; при создании не должно быть открытых PR. Существующую публикацию не перезаписывать, при отказе POST только readback. Фактический write релиза пока не проверен. [Релизный контроль](docs/RELEASE_010.md).

Редакционная правка 03.12.2026 по поручению владельца: удалить объяснения происхождения имён, философию и описание графики из публичных карточек; сохранить названия, назначение, статус, маршруты и предупреждения. Единый реестр без origin, генератор и проверка публичных текстов. Точный кандидат 924a8a642be71fbd83d3912e2b77af7c5aa7935a: quality 46977702586/job 143809969469 и public 46977702547 PASS после редакционной правки; следующий commit содержит только отчёт и checkpoint, требует собственного CI. Main 0.0.99: /universe/ 71617/0 Б (−3194 Б к 0.0.98), 12 entries, load 68,2/20,2 мс против 70,1/22 baseline; главная 196953 Б, 0 ошибок; стандартное сравнение NOT_COMPARABLE (иная версия браузера). Security alerts через доступный интерфейс не подтверждены.

PERF-PORTAL #92 — REVIEW. PR #110 CI 47062440961/public 47062441074 PASS, 0.0.100 интегрирована `a74ff0fb03680e726ad0fb896353a4fa4502d80e`. 95 JS, 67 Python, 64 снимка, 0 ошибок. Обе trace-серии OBSERVED, cold/warm парные median delta layout +4,907/+3,486 мс, style +3,118/+2,739, script −0,115/+0,113; положительные диапазоны layout/style, причина не локализована. Главная 196958 Б, /universe/ 71618 Б, 5 предупреждений REVIEW. Baseline сохранить. Main 0.0.100 и тег подтверждены. ASSET-IMPORT, TAG-RECOVERY, SIGNAL-REFS и STACK-ACTIONS — DONE. NORM-REMOTE — репозиторные проверки PASS, локальная часть DEFERRED. Цифровой рубль, исходные ассеты и MAXIMUS защищены.

MAINT-HTTP — DONE: PR #111, CI 47069863150/public 47069863034 PASS, main `14eebd818d3bed81bd1ee38de3971b95ae9e9267`, quality 47072409863, Pages 47072407624, public 47072409782, maintenance 47073457761 и точный v0.0.101 PASS. 95 JS, 69 Python, 64 скриншота, 0 ошибок страницы, прежний ResourceWarning отсутствует. Clean recovery PASS: 201 файл, 6711007 логических байт, 423,151 мс. Main 0.0.100 quality 47069516135, Pages/public, maintenance 47070624128 и точный тег PASS. Main 0.0.101: четыре предупреждения REVIEW (одно на неизменённой лекции), главная 196958 Б; trace OBSERVED, парные median delta layout +3,536/+1,026 мс, style +2,444/+1,015 мс, script −1,070/−0,053 мс. Причина задержек не локализована. Исходные критерии #92 выполнены; остаточная диагностика DEFERRED до 0.1.0, source-only `62ce472e48222056d33aa21a59a783c865113a9e` сохранён на qa/renderer-phases.

RELEASE-010 — DONE: #108 закрыта после точного readback; доказательства выше и в [контроле релиза](docs/RELEASE_010.md). #98, #106 и qa/renderer-phases — без дополнительных изменений в SOCIAL-DARK.

## Закрытие рабочего дня

[Дневной отчёт 02.12.2026](reports/DAILY-2026-12-02.md). Исторический отчёт закрытия; развитие возобновлено владельцем 03.12.2026. Локальные операции DEFERRED.

## Подтверждённое состояние

- 0.0.87, main `1685aa686ff333c45d8a0c19086c4739bb56bfbc`, тег v0.0.87 указывает на этот SHA. [CI 46748469860](https://github.com/TalonSQU/21percent/actions/runs/46748469860), Pages 46748467140, public 46748469900, maintenance 46766420873 — PASS. 87 JS + 43 Python теста, 64 скриншота Chromium, 0 ошибок страницы benchmark. Clean recovery: 188 файлов, 6153359 логических байт, 392,09 мс, чистая временная копия удалена.
- MAXIMUS-REFRESH — DONE. [#88](https://github.com/TalonSQU/21percent/issues/88) закрыта после подтверждения владельцем 02.12.2026 образа на сайте и в Telegram. Три оригинала и исторические носители сохранены. Это не приёмка команд бота.
- Цифровой рубль 0.0.34 принят, не менять. Новых тем исследований не согласовано. PIXEL SIGNAL и исходные ассеты защищены.
- Предыдущие цели и доказательства: [исторический checkpoint 0.0.87](https://github.com/TalonSQU/21percent/blob/1685aa686ff333c45d8a0c19086c4739bb56bfbc/PROJECT_STATE.md), [CHANGELOG](CHANGELOG.md), [ROADMAP](ROADMAP.md), [benchmark](benchmarks/README.md). Историю не дублировать.

## Незавершённые цели

| Цель | Статус | Следующее действие / условие |
| --- | --- | --- |
| PERF-PORTAL | DONE | #92 закрыта; 0.1.3 и эксперимент #118 проверены, остаточные предупреждения в #92. |
| MAINT-HTTP | DONE | #111, 0.0.101 main quality, Pages, public, maintenance и точный тег PASS. |
| SIGNAL-REFS | DONE | #95 закрыта, оригиналы, тег и maintenance PASS. |
| ASSET-IMPORT | DONE | #101, main CI, тег и обслуживание PASS. |
| SIGNAL-S1 | DONE | #103 закрыта, ручная визуальная приёмка подтверждена 03.12.2026. |
| SIGNAL-S2 | DONE | #119 закрыта; 0.1.75 принята владельцем, exact main и тег PASS. |
| SIGNAL-NAV | IN_PROGRESS | #193; 0.1.80 интегрирована, N04a кандидат 0.1.81, N04b/N05 далее. |
| RELEASE-010 | DONE | #108 закрыта; точный main, тег и GitHub Release подтверждены. |
| SOCIAL-DARK | DONE | #113 закрыта; 0.1.2 exact CI/Pages/public/maintenance и тег PASS, алгоритм сохранён. |
| TAG-RECOVERY | DONE | Точный ref v0.0.93 восстановлен владельцем, maintenance PASS. |
| CINEMA-01 / LECTURES-01 | WAITING | Реальные команды, Menu Button/Main App, клиент и постоянный учёт достижений не приняты. Защита сессии одного checkout не гарантирует exactly-once. Правовая и внешняя приёмка отдельно. Не хранить токены в Git. |
| UI-HEADER | REVIEW | В 0.0.84 убраны коды из верхнего меню, CI PASS; ручная приёмка именно навигации отдельно. Кеш на устройстве не подтверждён. |
| R03-MATRIX | IN_PROGRESS | Семь задач и калькуляторов реализованы; полноценная академия и реальные занятия отдельно. |
| R04-OASIS | IN_PROGRESS | Три условные траектории и сравнение стратегий проверены, полноценный сервис частичный; без реальных цен, сделок, рейтинга и хранения ввода. |
| R06-COMMUNITY | IN_PROGRESS | Каналы предложений проверены, реальный сбор идей отдельно. |
| R02 | WAITING | Только после согласования новой темы владельцем. |
| NORM-01 (локальная часть) | DEFERRED | Windows, нативная Goal, TESSERA, физический Philips, локальные ресурсы и измерения — только по явному разрешению. |

## План удалённой работы

1. NORM-REMOTE — репозиторная часть подтверждена; семантическая проверка отдельно.
2. PERF-PORTAL и STACK-ACTIONS — DONE; остаточные предупреждения в #92.

3. SIGNAL ROOM — после импорта оригиналов (#95), поэтапная иммерсивная навигация в принятой айдентике; не менять принятый рубль.
4. RELEASE-010, SOCIAL-DARK и PERF-PORTAL — DONE. Текущая цель SIGNAL-NAV #193; S2 принят, новые анимации и сервисы отдельно не начинать.

## Восстановление

1. Прочитать [AGENTS.md](AGENTS.md) и этот файл; получить GitHub main, VERSION, открытые PR/Issues, CI и refs. Для кандидата сверить его SHA с PR и текущей базой.
2. Открыть только нужный раздел [ROADMAP.md](ROADMAP.md) и [документации](docs/README.md). Не считать старый текст доказательством сегодняшнего CI.
3. NORM-01: сохранены критерии и инструкции локальной приёмки в [историческом checkpoint](https://github.com/TalonSQU/21percent/blob/1685aa686ff333c45d8a0c19086c4739bb56bfbc/PROJECT_STATE.md#отложенная-цель-norm-01). Репозиторная часть была подтверждена в 0.0.63 (PR #64). Возвращаться к локальным проверкам только после разрешения владельца; полная нормализация владельческого окружения не объявлена.
