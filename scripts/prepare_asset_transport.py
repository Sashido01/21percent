#!/usr/bin/env python3
"""Prepare a temporary, lossless text transport for an authorized original."""
import argparse
import base64
import hashlib
import json
from pathlib import Path

CHUNK_CHARS = 1024


def prepare(source, destination):
    if source.is_symlink() or not source.is_file():
        raise ValueError("Source must be an original regular file")
    if destination.suffix.lower() != ".txt":
        raise ValueError("Temporary transport must be a .txt file")
    raw = source.read_bytes()
    if not raw:
        raise ValueError("Empty original")
    content = base64.b64encode(raw).decode("ascii")
    count = (len(content) + CHUNK_CHARS - 1) // CHUNK_CHARS
    # Exclusive creation; no existing file, including a symlink, is replaced.
    with destination.open("x", encoding="ascii", newline="\n") as out:
        for i in range(count):
            out.write(f"CHUNK {i:04d} {content[i*CHUNK_CHARS:(i+1)*CHUNK_CHARS]}\n")
    return {"size": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest(),
            "chunks": count, "chunk_chars": CHUNK_CHARS}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    print(json.dumps(prepare(args.source, args.destination), sort_keys=True))


if __name__ == "__main__":
    main()
