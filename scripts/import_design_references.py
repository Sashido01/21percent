#!/usr/bin/env python3
"""Validate and import only the two exact approved design PNGs from their archive."""
import argparse
import hashlib
from pathlib import Path
import struct
import zipfile

ROOT = Path(__file__).resolve().parents[1]
REL = Path("design/references/pixel-signal")
EXPECTED = {
    "light.png": (1739714, "dabcdda0c9acd08983bd5f72d1ce3fdf4cc2063bf6b27112e66230eb6b76151f"),
    "dark.png": (1775714, "868dd87cf58202f2ee0bdc76dbcd7687620e21d62f0f77f0feee59564cd31103"),
}

def validate(name, data):
    size, digest = EXPECTED[name]
    if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"{name}: original byte count or SHA-256 differs")
    if data[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" or struct.unpack(">II", data[16:24]) != (1672,941):
        raise ValueError(f"{name}: incorrect PNG dimensions")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Import the approved ZIP")
    args = parser.parse_args()
    dest = ROOT / REL
    manifest = dict((line.split()[1], line.split()[0]) for line in (dest / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines() if line.strip())
    if manifest != {name: pair[1] for name,pair in EXPECTED.items()}:
        raise ValueError("Reference checksum manifest differs")
    if args.archive:
        # Verify both before writing either; never extract archive paths or replace existing files.
        pending = {}
        with zipfile.ZipFile(args.archive) as z:
            for name,(size,_) in EXPECTED.items():
                member = (REL / name).as_posix()
                matches = [info for info in z.infolist() if info.filename == member]
                if len(matches) != 1 or matches[0].file_size != size:
                    raise ValueError(f"{member}: absent, duplicate or incorrect length")
                data = z.read(matches[0])
                validate(name,data)
                target = dest / name
                if target.is_symlink():
                    raise ValueError(f"{name}: symbolic link rejected")
                if target.exists():
                    validate(name,target.read_bytes())
                else:
                    pending[target] = data
        for target,data in pending.items():
            with target.open("xb") as f:
                f.write(data)
    for name in EXPECTED:
        target = dest / name
        if target.is_symlink():
            raise ValueError(f"{name}: symbolic link rejected")
        validate(name,target.read_bytes())
        print(f"PASS: {name}, original SHA-256 verified")

if __name__ == "__main__":
    try:
        main()
    except (OSError,ValueError,zipfile.BadZipFile) as exc:
        raise SystemExit(f"Reference check failed: {exc}") from exc
