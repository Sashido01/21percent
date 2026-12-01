"""Read-only, compact Git state for restoring a project session."""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def git(root, *args):
    return subprocess.check_output(
        ["git", "--no-optional-locks", "-C", str(root), *args],
        stderr=subprocess.DEVNULL, timeout=15,
    )


def snapshot(root):
    root = Path(root)
    head = git(root, "rev-parse", "HEAD").decode("ascii").strip()
    version = (root / "VERSION").read_text(encoding="utf-8").strip()
    committed = git(root, "show", "HEAD:VERSION").decode("utf-8").strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", version) or not re.fullmatch(r"\d+\.\d+\.\d+", committed):
        raise ValueError("invalid VERSION")
    branch = git(root, "rev-parse", "--abbrev-ref", "HEAD").decode("utf-8", errors="replace").strip()
    status = git(root, "status", "--porcelain=v1", "-z", "--untracked-files=normal", "--no-renames")
    records = [entry for entry in status.split(b"\0") if entry]
    tags = git(root, "tag", "--points-at", head).decode("utf-8", errors="replace").splitlines()
    worktrees = git(root, "worktree", "list", "--porcelain", "-z").split(b"\0")
    if git(root, "rev-parse", "HEAD").decode("ascii").strip() != head:
        raise ValueError("HEAD moved during snapshot; retry")
    return {
        "schema": 1,
        "head": head,
        "branch": branch,
        "version": version,
        "head_version": committed,
        "version_matches_head": version == committed,
        "version_tag_at_head": "v" + committed in tags,
        "tracked_changes": sum(not entry.startswith(b"??") for entry in records),
        "untracked_entries": sum(entry.startswith(b"??") for entry in records),
        "worktrees": sum(entry.startswith(b"worktree ") for entry in worktrees),
    }


def changed_fields(current, previous):
    if not isinstance(previous, dict) or previous.get("schema") != current["schema"]:
        raise ValueError("unsupported snapshot schema")
    return sorted(key for key, value in current.items() if previous.get(key) != value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--against", type=Path, help="Compare with a saved JSON snapshot")
    args = parser.parse_args()
    try:
        current = snapshot(ROOT)
        if args.against:
            previous = json.loads(args.against.read_text(encoding="utf-8-sig"))
            differences = changed_fields(current, previous)
            print(json.dumps({"state": current, "changed_fields": differences}, ensure_ascii=False))
            return 1 if differences else 0
        print(json.dumps(current, ensure_ascii=False))
        return 0
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        # Do not print local paths, command arguments or raw Git output.
        print(json.dumps({"error": type(exc).__name__}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
