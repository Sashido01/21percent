#!/usr/bin/env python3
"""Package approved SIGNAL ROOM and PIXEL SIGNAL originals and verified screenshots for offline review."""
import argparse
import hashlib
from html import escape
import json
from pathlib import Path
import re
import struct
import subprocess

from import_design_references import EXPECTED, REL, ROOT, validate, SIGNAL_EXPECTED, SIGNAL_REL, validate_signal_room

VIEWS = {
    "desktop-home": ("Главная / компьютер", 1440, 1000, ""),
    "fullhd-home": ("Главная / Full HD — боковые границы", 1920, 1080, ""),
    "desktop-menu-boundary": ("Меню / граница настольной компоновки", 1200, 900, ""),
    "desktop-short-home": ("Главная / низкий настольный экран", 1366, 768, ""),
    "desktop-owner-edge": ("Главная / боковые границы по снимку владельца", 1256, 1069, ""),
    "desktop-wide-boundary": ("Главная / перед широкой компоновкой", 1439, 1000, ""),
    "tablet-menu-boundary": ("Меню / граница компактной компоновки", 1199, 900, ""),
    "desktop-ecosystem": ("Экосистема / компьютер", 1440, 1000, "#ecosystem"),
    "mobile-ecosystem": ("Экосистема / телефон", 390, 844, "#ecosystem"),
    "desktop-universe": ("Вселенная / компьютер", 1440, 1000, "universe/"),
    "mobile-universe": ("Вселенная / телефон", 390, 844, "universe/"),
    "desktop-oasis": ("Симулятор OASIS / компьютер", 1440, 1000, "oasis/"),
    "mobile-oasis": ("Симулятор OASIS / телефон", 390, 844, "oasis/"),
    "desktop-universe-map": ("Карта вселенной / компьютер", 1440, 1000, "universe/#constellation"),
    "mobile-universe-detail": ("Карточка ENDURANCE / телефон", 390, 844, "universe/#component-endurance"),
    "desktop-library": ("Лекции / компьютер", 1440, 1000, "#research"),
    "mobile-lectures": ("Лекции / телефон", 390, 844, "#research"),
    "desktop-feed": ("Лента / компьютер", 1440, 1000, "#feed"),
    "mobile-feed": ("Лента / телефон", 390, 844, "#feed"),
    "desktop-resources": ("Библиотека / компьютер", 1440, 1000, "#library"),
    "mobile-resources": ("Библиотека / телефон", 390, 844, "#library"),
    "desktop-community": ("Сообщество / компьютер", 1440, 1000, "#community"),
    "mobile-community": ("Сообщество / телефон", 390, 844, "#community"),
    "mobile-projects": ("Проекты / телефон", 390, 844, "#projects"),
    "desktop-practice": ("Практикум / компьютер", 1440, 1000, "#practice"),
    "desktop-projects": ("Проекты / компьютер", 1440, 1000, "#projects"),
    "tablet-home": ("Главная / планшет", 768, 1024, ""),
    "tablet-wide-home": ("Главная / промежуточный экран", 1024, 768, ""),
    "landscape-phone-home": ("Главная / телефон в альбомной ориентации", 844, 390, ""),
    "mobile-home": ("Главная / телефон", 390, 844, ""),
    "mobile-practice": ("Практикум / телефон", 390, 844, "#practice"),
    "desktop-goal": ("Финансовая цель / компьютер", 1440, 1000, "#goal-title"),
    "mobile-goal": ("Финансовая цель / телефон", 390, 844, "#goal-title"),
    "desktop-scenario": ("Сценарии накоплений / компьютер", 1440, 1000, "#scenario-title"),
    "mobile-scenario": ("Сценарии накоплений / телефон", 390, 844, "#scenario-title"),
    "narrow-home": ("Главная / узкий экран", 320, 800, ""),
    "desktop-achievements": ("Эмблемы / компьютер", 1440, 1000, "#achievements"),
    "mobile-achievements": ("Эмблемы / телефон", 390, 844, "#achievements"),
    "desktop-mascot": ("Маскот и паттерн / компьютер", 1440, 1000, "#mascot"),
    "mobile-mascot": ("Маскот и паттерн / телефон", 390, 844, "#mascot"),
}

def checked_png(path, width, height, digest):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Missing regular PNG: {path.name}")
    data = path.read_bytes()
    if data[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR":
        raise ValueError(f"Invalid PNG header: {path.name}")
    if struct.unpack(">II", data[16:24]) != (width, height):
        raise ValueError(f"Wrong dimensions: {path.name}")
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Wrong SHA-256: {path.name}")
    return data

def build_review(out):
    out = Path(out).resolve()
    report = json.loads((out / "report.json").read_text(encoding="utf-8"))
    commit = report["commit"]
    current = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if not re.fullmatch(r"[a-f0-9]{40}", commit) or commit != current:
        raise ValueError("Screenshot report does not match the current commit")
    # Verify both originals before creating any copy.
    originals = {}
    manifest = dict((line.split()[1], line.split()[0]) for line in
                    (ROOT / REL / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines() if line.strip())
    if manifest != {name: pair[1] for name, pair in EXPECTED.items()}:
        raise ValueError("Reference checksum manifest differs")
    for name in EXPECTED:
        path = ROOT / REL / name
        if path.is_symlink():
            raise ValueError(f"Symbolic link rejected: {name}")
        data = path.read_bytes()
        validate(name, data)
        originals[name] = data
    validate_signal_room()
    signal_originals = {}
    for name, (size, digest, dims) in SIGNAL_EXPECTED.items():
        data = (ROOT / SIGNAL_REL / name).read_bytes()
        if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Original SIGNAL ROOM changed: {name}")
        signal_originals[name] = data
    sections = []
    hashes = []
    for theme, title in (("light", "Светлая тема"), ("dark", "Тёмная тема")):
        expected_names = {name + ("-dark" if theme == "dark" else "") for name in VIEWS}
        records = [r for r in report["views"] if r.get("theme") == theme]
        if len(records) != len(expected_names) or {r["view"] for r in records} != expected_names:
            raise ValueError(f"Incomplete or duplicate views: {theme}")
        by_name = {r["view"]: r for r in records}
        figures = []
        for name, (label, w, h, anchor) in VIEWS.items():
            view = name + ("-dark" if theme == "dark" else "")
            r = by_name[view]
            if (r["width"], r["height"]) != (w, h) or not re.fullmatch(r"[a-f0-9]{64}", r["sha256"]):
                raise ValueError(f"Invalid view metadata: {view}")
            file = view + ".png"
            checked_png(out / file, w, h, r["sha256"])
            hashes.append(f'{r["sha256"]}  {file}')
            figures.append(f'<figure><figcaption>{escape(label)} · {w} × {h}</figcaption>'
                           f'<a href="{file}"><img src="{file}" alt="{escape(label)}" loading="lazy"></a>'
                           f'<details><summary>SHA-256</summary><code>{r["sha256"]}</code></details></figure>')
        ref = f"reference-{theme}.png"
        digest = EXPECTED[theme + ".png"][1]
        hashes.append(f"{digest}  {ref}")
        concept = f"signal-room-{theme}.webp"
        _, concept_digest, (cw, ch) = SIGNAL_EXPECTED[concept]
        hashes.append(f"{concept_digest}  {concept}")
        sections.append(f'<section class="{theme}" id="{theme}"><h2>{title}</h2><div class="compare">'
                        f'<aside><h3>Утверждённая главная SIGNAL ROOM</h3><a href="{concept}"><img src="{concept}" alt="SIGNAL ROOM: {title}"></a>'
                        f'<p>{cw} × {ch} · <a href="{concept}">Открыть в полном размере</a></p>'
                        f'<details><summary>SHA-256 концепта</summary><code>{concept_digest}</code></details>'
                        f'<h3>Ранее утверждённая карта PIXEL SIGNAL</h3><a href="{ref}"><img src="{ref}" alt="PIXEL SIGNAL: {title}"></a>'
                        f'<p>1672 × 941 · <a href="{ref}">Открыть в полном размере</a></p>'
                        f'<details><summary>SHA-256 оригинала</summary><code>{digest}</code></details></aside>'
                        f'<div class="screens"><h3>Реализация</h3>{"".join(figures)}</div></div></section>')
    # All inputs have been checked. Write only generated files in the evidence directory.
    html = """<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SIGNAL ROOM / Визуальная сверка</title><style>
*{box-sizing:border-box}body{margin:0;font:16px/1.5 system-ui,sans-serif;background:#eef2f7;color:#1d2430}
header,section,footer{padding:clamp(16px,3vw,40px);max-width:1800px;margin:auto}
h1,h2,h3{line-height:1.2}nav{display:flex;gap:18px;flex-wrap:wrap}a{color:inherit;text-underline-offset:3px}
section{margin-bottom:20px;border:1px solid #a4b1c4;border-radius:12px;background:#f5f7fa}
section.dark{background:#0b1016;color:#f5f7fa;border-color:#48566a}
.compare{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:24px;align-items:start}
aside{position:sticky;top:12px}figure{margin:0 0 24px}figcaption{font-weight:600;margin-bottom:8px}
img{display:block;width:100%;height:auto;border:1px solid #a4b1c4}code{overflow-wrap:anywhere}
@media(max-width:850px){.compare{grid-template-columns:1fr}aside{position:static}}
@media print{aside{position:static}.compare{display:block}}
</style></head><body><header><p>21% / SIGNAL ROOM</p><h1>Визуальная сверка</h1>
<p>Оригиналы и снимки одной версии. Нажмите на изображение, чтобы открыть его в полном размере.</p>
<p><strong>Статус: эмблемы и паттерн утверждены 30.11.2026; новый образ MAXIMUS выбран владельцем 01.12.2026. Реализация на портале и экспортные носители проверяются отдельно.</strong> Контрольные суммы подтверждают целостность, а не визуальное соответствие.</p>
<nav><a href="#light">Светлая тема</a><a href="#dark">Тёмная тема</a><a href="#criteria">Критерии</a><a href="design-review-sha256.txt">Контрольные суммы</a></nav>
"""
    html += f'<p>Коммит: <code>{escape(commit)}</code><br>Браузер: {escape(str(report["browser"]))}</p></header>'
    html += "".join(sections)
    html += """<footer id="criteria"><h2>Критерии ручной приёмки</h2>
<p>Главную и карту сверить с утверждёнными SIGNAL ROOM WebP обеих тем; прежние PIXEL SIGNAL PNG использовать для исторической сверки. Записать отличия и причины. Не считать непроверенные элементы готовыми.</p>
<ul><li>Геометрия знака и читаемость.</li><li>Палитра, типографика, модульность и контраст.</li>
<li>Иконки, эмблемы, маскот, паттерны и носители; отсутствующие элементы отметить отдельно.</li>
<li>Адаптивность компьютера, планшета и телефона.</li>
<li>Движение и reduced motion — проверить отдельно в браузере, статичные снимки этого не доказывают.</li></ul>
<p>Цифровой рубль проверяется отдельно и не является объектом редизайна.</p></footer></body></html>"""
    outputs = {f"reference-{name}": data for name, data in originals.items()}
    outputs.update(signal_originals)
    outputs["design-review.html"] = html.encode("utf-8")
    outputs["design-review-sha256.txt"] = ("\n".join(hashes) + "\n").encode("utf-8")
    for name in outputs:
        path = out / name
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError(f"Unsafe output: {name}")
    for name, data in outputs.items():
        (out / name).write_bytes(data)
        if (out / name).read_bytes() != data:
            raise ValueError(f"Output differs: {name}")
    print(f"PASS: offline design review, 2 SIGNAL ROOM WebPs, 2 original PNGs and {2*len(VIEWS)} verified screenshots; remaining manual acceptance separate")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("visual-qa"))
    args = parser.parse_args()
    build_review(args.out)
