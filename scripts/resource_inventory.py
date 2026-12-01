#!/usr/bin/env python3
"""Read-only, bounded inventory. No raw paths, deletion or content scanning."""
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import time

from project_state import git, snapshot

ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = ("tracked", "local_private", "cache", "visual_artifacts", "other")
MAX_ENTRIES = 100_000
MAX_SECONDS = 10


def is_link(info):
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) &
        getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def category(relative, tracked):
    if relative in tracked:
        return "tracked"
    parts = relative.split("/")
    if any(p in {"local", "private"} for p in parts):
        return "local_private"
    if any(p in {".cache", "__pycache__", "node_modules"} for p in parts) or relative.endswith(".pyc"):
        return "cache"
    if "visual-qa" in parts:
        return "visual_artifacts"
    return "other"


def scan(root, tracked, max_entries=MAX_ENTRIES, max_seconds=MAX_SECONDS):
    deadline = time.monotonic() + max_seconds
    counts = {name: {"files": 0, "logical_bytes": 0} for name in CATEGORIES}
    result = {"categories": counts, "entries": 0, "skipped_links": 0,
              "skipped_special": 0, "errors": 0, "limit_reached": False}
    stack = [(Path(root), "")]
    while stack and not result["limit_reached"]:
        directory, prefix = stack.pop()
        try:
            info = directory.lstat()
            if is_link(info):
                result["skipped_links"] += 1
                continue
            with os.scandir(directory) as entries:
                for entry in entries:
                    if result["entries"] >= max_entries or time.monotonic() >= deadline:
                        result["limit_reached"] = True
                        break
                    if not prefix and entry.name == ".git":
                        continue
                    result["entries"] += 1
                    relative = prefix + entry.name
                    try:
                        info = entry.stat(follow_symlinks=False)
                        if is_link(info):
                            result["skipped_links"] += 1
                        elif stat.S_ISDIR(info.st_mode):
                            stack.append((Path(entry.path), relative + "/"))
                        elif stat.S_ISREG(info.st_mode):
                            group = counts[category(relative, tracked)]
                            group["files"] += 1
                            group["logical_bytes"] += info.st_size
                        else:
                            result["skipped_special"] += 1
                    except OSError:
                        result["errors"] += 1
        except OSError:
            result["errors"] += 1
    result["complete"] = not result["limit_reached"] and result["errors"] == 0
    return result


def inventory(root):
    root = Path(root).resolve()
    state = snapshot(root)
    tracked = {os.fsdecode(p) for p in git(root, "ls-files", "-z").split(b"\0") if p}
    blobs = []
    for line in git(root, "ls-tree", "-r", "-l", "-z", state["head"]).split(b"\0"):
        if line:
            _, kind, _, size = line.split(b"\t", 1)[0].split()
            if kind == b"blob":
                blobs.append(int(size))
    objects = {}
    allowed = {"count", "size", "in-pack", "packs", "size-pack",
               "prune-packable", "garbage", "size-garbage"}
    for line in git(root, "count-objects", "-v").decode("utf-8", errors="replace").splitlines():
        key, sep, value = line.partition(": ")
        if sep and key in allowed:
            objects[key] = int(value)
    if set(objects) != allowed:
        raise ValueError("Incomplete object inventory")
    working = scan(root, tracked)
    if git(root, "rev-parse", "HEAD").decode("ascii").strip() != state["head"]:
        raise ValueError("HEAD moved during inventory")
    disk = shutil.disk_usage(root)
    return {"schema": 1, "head": state["head"], "version": state["version"],
            "head_blobs": len(blobs), "head_blob_bytes": sum(blobs),
            "index_paths": len(tracked), "worktrees": state["worktrees"],
            "git_objects": objects, "git_size_unit": "KiB",
            "worktree": working, "disk_total_bytes": disk.total,
            "disk_free_bytes": disk.free}


def main():
    try:
        data = inventory(ROOT)
        print(json.dumps(data, sort_keys=True), flush=True)
        return 0 if data["worktree"]["complete"] else 1
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(json.dumps({"error": type(exc).__name__}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
