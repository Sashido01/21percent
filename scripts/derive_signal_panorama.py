#!/usr/bin/env python3
"""Extract the decorative lower panorama, excluding all UI from the approved originals."""
from pathlib import Path
from hashlib import sha256
import argparse
import io
from PIL import Image

CROP = (0, 905, 1446, 1087)
SIZE = (1446, 182)
SPECS = {
    'dark': ('2ad5c197467fb762ec305b2e8890a0cb7c45c8d36f3492c7ee5cb0dabff81b26', (1447, 1087)),
    'light': ('a91a7ddac80c0e1b02db9b01e8004884468fb878468a769547b014d8ca1a51ec', (1446, 1087)),
}

def derive(data, theme):
    digest, dims = SPECS[theme]
    if sha256(data).hexdigest() != digest:
        raise ValueError('Original concept SHA-256 mismatch')
    with Image.open(io.BytesIO(data)) as original:
        if original.size != dims:
            raise ValueError('Original concept dimensions differ')
        art = original.crop(CROP).convert('RGBA')
    mask = Image.new('L', SIZE, 0)
    # Smooth the horizontal crop edge into the real page; do not retain UI.
    if theme == 'light':
        for y in range(SIZE[1]):
            alpha = round(255 * min(y / 34, 1))
            mask.paste(alpha, (0, y, SIZE[0], y+1))
    else:
        # The dark original has no continuous mountain landscape.
        # Preserve its small lower-left terrain fragment only.
        for y in range(64):
            for x in range(260):
                alpha = round(255 * min(y / 12, 1) * min((64-y)/18, 1) * min((260-x)/40, 1))
                mask.putpixel((x,y), alpha)
    art.putalpha(mask)
    out = io.BytesIO()
    art.save(out, 'WEBP', quality=89, method=6, alpha_quality=100)
    return out.getvalue()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('theme', choices=tuple(SPECS))
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    data = derive(args.source.read_bytes(), args.theme)
    if args.check:
        if args.output.read_bytes() != data:
            raise SystemExit('Derived asset differs')
    else:
        with args.output.open('xb') as out:
            out.write(data)
    print(f'{len(data)} bytes; SHA256 {sha256(data).hexdigest()}')
