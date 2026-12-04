#!/usr/bin/env python3
"""Derive isolated MATRIX scenes from the immutable approved concepts.
Authoring only: Pillow 12.3.0 / libwebp 1.6.0; no runtime dependency.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import io
from PIL import Image, ImageDraw, ImageFilter

CROP = (1060, 285, 1275, 415)
SIZE = (216, 132)
SPECS = {
    'dark': {
        'sha': '2ad5c197467fb762ec305b2e8890a0cb7c45c8d36f3492c7ee5cb0dabff81b26',
        'size': (1447, 1087),
        'outline': [(10,32),(13,24),(20,16),(28,10),(40,7),(192,7),(201,12),(207,20),(207,108),(202,115),(197,119),(38,120),(25,116),(16,109),(10,100)],
        'fade': (185, 208),
    },
    'light': {
        'sha': 'a91a7ddac80c0e1b02db9b01e8004884468fb878468a769547b014d8ca1a51ec',
        'size': (1446, 1087),
        'outline': [(10,31),(13,23),(19,16),(27,11),(36,8),(188,8),(196,11),(201,18),(204,27),(204,109),(199,117),(192,123),(32,123),(24,118),(17,113),(11,105),(10,99)],
        'fade': (196, 205),
    },
}

def derive(data, theme):
    spec = SPECS[theme]
    if sha256(data).hexdigest() != spec['sha']:
        raise ValueError('Original concept SHA-256 mismatch')
    with Image.open(io.BytesIO(data)) as original:
        if original.size != spec['size']:
            raise ValueError('Original concept dimensions differ')
        art = original.crop(CROP).convert('RGBA')
    mask = Image.new('L', art.size, 0)
    ImageDraw.Draw(mask).polygon(spec['outline'], fill=255)
    left, right = spec['fade']
    for x in range(left, right + 1):
        for y in range(art.height):
            mask.putpixel((x, y), round(mask.getpixel((x, y)) * (right-x)/(right-left)))
    art.putalpha(mask.filter(ImageFilter.GaussianBlur(0.55)))
    output = Image.new('RGBA', SIZE)
    output.paste(art, (0, 1))
    buffer = io.BytesIO()
    output.save(buffer, 'WEBP', quality=92, method=6, alpha_quality=100)
    return buffer.getvalue()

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
