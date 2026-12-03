#!/usr/bin/env python3
"""Catalog product graphics once; validate tracked bytes without duplicating files."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SUFFIXES = {".svg", ".png", ".gif", ".webp", ".jpg", ".jpeg", ".ico", ".avif"}
SECTIONS = [
    ("references", "Эталоны и архивы"), ("brand", "Основная айдентика"),
    ("ecosystem", "Символы экосистемы"), ("maximus", "MAXIMUS"),
    ("achievements", "Эмблемы достижений"), ("icons", "Пиксельные иконки"),
    ("social", "Социальные носители"), ("research", "Графика принятой лекции"),
    ("other", "Прочая графика"),
]
MANIFEST = "assets/catalog.json"
README = "assets/README.md"
def is_asset(name):
    return PurePosixPath(name).suffix.lower() in SUFFIXES
def group(name):
    for prefix, category in [
        ("design/references/", "references"), ("assets/brand/", "brand"),
        ("docs/portal/ecosystem/", "ecosystem"), ("docs/portal/signal-room/", "ecosystem"), ("docs/portal/achievements/", "achievements"),
        ("docs/portal/icons/", "icons"), ("docs/ruble/", "research"),
    ]:
        if name.startswith(prefix):
            return category
    if name == "docs/portal/mascot.svg" or name.startswith("docs/portal/maximus-"):
        return "maximus"
    if name.startswith(("docs/portal/social-preview", "docs/portal/avatar-")):
        return "social"
    return "other"
def git_paths(root, *args):
    raw = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z", *args], timeout=15)
    return {p for p in raw.decode("utf-8").split("\0") if p}
def blob_digest(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()
def collect(root):
    untracked = git_paths(root, "--others", "--exclude-standard")
    extras = sorted(p for p in untracked if is_asset(p) and p.startswith(("assets/", "design/", "docs/")))
    if extras:
        raise ValueError("Untracked product graphics: " + ", ".join(extras))
    entries = []
    for name in sorted(p for p in git_paths(root) if is_asset(p)):
        if not re.fullmatch(r"[A-Za-z0-9_./-]+", name):
            raise ValueError("Unsupported asset path: " + name)
        file = root / name
        if not file.resolve().is_relative_to(root.resolve()) or any(p.is_symlink() for p in [file, *file.parents] if p != root and p.is_relative_to(root)):
            raise ValueError("Asset symlink or escaped path: " + name)
        if not file.is_file():
            raise ValueError("Missing tracked asset: " + name)
        data = file.read_bytes()
        if not data:
            raise ValueError("Empty asset: " + name)
        entries.append(dict(path=name, group=group(name), bytes=len(data), git_blob=blob_digest(data)))
    return dict(schema=1, hash="git-sha1-blob", assets=entries)
def retain(old, current):
    previous = {x["path"] for x in old["assets"]}
    now = {x["path"] for x in current["assets"]}
    removed = sorted(previous - now)
    if removed:
        raise ValueError("Previously catalogued assets removed: " + ", ".join(removed))
def render(manifest):
    items = manifest["assets"]
    intro = f"Всего **{len(items)} файлов**, {sum(x['bytes'] for x in items)} байт. Контрольные суммы Git blob и размеры — в [catalog.json](catalog.json).\n\n"
    blocks = []
    for key, title in SECTIONS:
        rows = [f"- [{PurePosixPath(x['path']).name}](../{x['path']}) — {x['bytes']} Б" for x in items if x["group"] == key]
        if rows:
            blocks.append("### " + title + "\n\n" + "\n".join(rows) + "\n")
    return intro + "\n".join(blocks)
def replace_block(source, text):
    start, end = "<!-- asset-catalog:start -->", "<!-- asset-catalog:end -->"
    if source.count(start) != 1 or source.count(end) != 1 or source.index(start) >= source.index(end):
        raise ValueError("Missing or duplicate catalog markers")
    return source.split(start, 1)[0] + start + "\n" + text + "\n" + end + source.split(end, 1)[1]
def run(root, write=False, baseline=None):
    current = collect(root)
    old = json.loads((root / MANIFEST).read_text(encoding="utf-8"))
    retain(old, current)
    if baseline:
        retain(baseline, current)
    source = (root / README).read_text(encoding="utf-8")
    page = replace_block(source, render(current))
    if write:
        (root / MANIFEST).write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (root / README).write_text(page, encoding="utf-8")
    elif old != current or page != source:
        raise ValueError("Asset catalog differs from tracked graphics; review and regenerate explicitly")
    return {"event":"asset_catalog", "files":len(current["assets"]), "bytes":sum(x["bytes"] for x in current["assets"]), "status":"PASS"}
def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", action="store_true")
    parser.add_argument("--baseline", default="")
    args = parser.parse_args()
    baseline = None
    if args.baseline and set(args.baseline) != {"0"}:
        if not re.fullmatch(r"[a-f0-9]{40}", args.baseline):
            raise ValueError("Invalid baseline SHA")
        # A previous commit may predate the catalog. Its tracked graphics still must be preserved.
        listing = subprocess.check_output(["git","-C",str(ROOT),"ls-tree","-r","--name-only","-z",args.baseline], timeout=15)
        baseline = {"assets":[{"path":p} for p in listing.decode("utf-8").split("\0") if is_asset(p)]}
    print(json.dumps(run(ROOT, args.write, baseline), ensure_ascii=False))
if __name__ == "__main__":
    main()
