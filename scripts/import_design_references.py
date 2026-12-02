#!/usr/bin/env python3
"""Validate original PNG and WebP design references; optionally import the PNG archive."""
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

SIGNAL_REL = Path("design/references/signal-room")
SIGNAL_EXPECTED = {
    "signal-room-dark.webp": (176096, "2ad5c197467fb762ec305b2e8890a0cb7c45c8d36f3492c7ee5cb0dabff81b26", (1447, 1087)),
    "signal-room-light.webp": (209928, "a91a7ddac80c0e1b02db9b01e8004884468fb878468a769547b014d8ca1a51ec", (1446, 1087)),
}


def validate_signal_room(root=ROOT):
    dest = root / SIGNAL_REL
    manifest = (dest / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
    expected = [digest + "  " + name for name, (_, digest, _) in SIGNAL_EXPECTED.items()]
    if manifest != expected:
        raise ValueError("SIGNAL ROOM checksum manifest differs")
    for name, (size, digest, dims) in SIGNAL_EXPECTED.items():
        target = dest / name
        if target.is_symlink() or not target.resolve().is_relative_to(root.resolve()):
            raise ValueError(f"{name}: symbolic link or escaped path rejected")
        data = target.read_bytes()
        if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"{name}: original byte count or SHA-256 differs")
        if (data[:4] != b"RIFF" or data[8:16] != b"WEBPVP8X" or
                int.from_bytes(data[4:8], "little") + 8 != len(data) or
                int.from_bytes(data[16:20], "little") != 10 or
                tuple(int.from_bytes(data[i:i+3], "little") + 1 for i in (24, 27)) != dims):
            raise ValueError(f"{name}: incorrect WebP header or dimensions")
        print(f"PASS: {name}, original SHA-256 and dimensions verified")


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
    validate_signal_room()

if __name__ == "__main__":
    try:
        main()
    except (OSError,ValueError,zipfile.BadZipFile) as exc:
        raise SystemExit(f"Reference check failed: {exc}") from exc
