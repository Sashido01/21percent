# SIGNAL ROOM / Графика

Авторская векторная айдентика публичного репозитория, не официальная символика Школы 21.

- [Обложка](brand/hero.svg) — терминальный знак и три цветных модуля; статическая композиция.
- Motion PIXEL SIGNAL — [светлая](brand/signal-motion-light.gif) и [тёмная](brand/signal-motion.gif) версии, 28 кадров по 100 мс, один проход. Воспроизводимый генератор: `node scripts/build_signal_motion.mjs` из корня.
- [Исследования](brand/research.svg), [практикум](brand/practice.svg), [эксперименты](brand/experiments.svg), [сообщество](brand/community.svg) — навигационные модули.
- [Карта](brand/atlas.svg) — дополнительная схема четырёх направлений.
- [Манифест](brand/signature.svg) и [знак](brand/mark.svg) — завершающая панель и аватар.

Все SVG автономны; графика условная и не отображает рыночные данные. См. [визуальную систему](../docs/DESIGN.md) и [правила публикации](../docs/PUBLISHING.md).

- [Portal entry](brand/portal-entry.svg) — вход в интерактивный портал.

- [Social preview](../docs/portal/social-preview.png) — фирменная обложка 1280×640 для ссылок и настройки GitHub Social preview; воспроизводится `node scripts/build_social_preview.mjs`.

## PIXEL SIGNAL

- [Основной знак для светлой темы](brand/logo-light.svg) · [Для тёмной](brand/logo-dark.svg) · [Монохромный](brand/logo-mono.svg).
- [Аватар тёмный](brand/mark.svg) · [Аватар светлый](brand/mark-light.svg).
- [Светлая обложка](brand/hero.svg) · [Тёмная обложка](brand/hero-dark.svg).
- Навигационные карточки, карта, вход и манифест обновлены. Motion-лента обновлена в обеих темах.
- PNG 1280×640: [светлая социальная обложка](../docs/portal/social-preview.png) · [тёмная социальная обложка](../docs/portal/social-preview-dark.png).
- PNG 512×512: [светлый аватар](../docs/portal/avatar-light.png) · [тёмный аватар](../docs/portal/avatar-dark.png). Знак внутри безопасной области круглого кадрирования.
- Все четыре PNG воспроизводятся `node scripts/build_social_preview.mjs`; проверка `node scripts/build_social_preview.mjs --check` и `python scripts/check_social_preview.py`. Знак берётся из `brand/logo-mono.svg` без подмены шрифтом.

[Галерея пиксельных иконок](../docs/portal/icons/research.svg) — единая система из 14 локальных SVG; каталог и генератор описаны в [DESIGN.md](../docs/DESIGN.md).

Динамическая версия знака на главной странице использует [CSS](../docs/portal/brand-motion.css) и тот же векторный контур. Обе GIF-версии README строятся из того же канонического контура.

## Эмблемы PIXEL SIGNAL

- [Первые инвестиции](../docs/portal/achievements/first-investment.svg).
- [Стратег портфеля](../docs/portal/achievements/portfolio-strategist.svg).
- [Участник клуба](../docs/portal/achievements/club-member.svg).
- [AI-практик](../docs/portal/achievements/ai-practitioner.svg).
- [Хакатон 21%](../docs/portal/achievements/hackathon.svg).
- [Лидер инициатив](../docs/portal/achievements/initiative-leader.svg).

Векторные эскизы по шести образцам светлой карты. Одна контрастная графика для обеих тем; правила получения и присвоение наград пока не реализованы.

[Маскот клуба](../docs/portal/mascot.svg) · [Модульный паттерн](../docs/portal/pixel-pattern.svg). Векторные эскизы по карте PIXEL SIGNAL; ручная приёмка отдельно.
