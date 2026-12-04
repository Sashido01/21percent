#!/usr/bin/env python3
"""Extract only the small decorative horizon below the hero actions."""
from pathlib import Path
from hashlib import sha256
import argparse
import io
from PIL import Image, ImageDraw, ImageFilter

CROP = (0, 470, 350, 550)
SIZE = (350, 80)
SPECS = {
    'dark': {
        'sha': '2ad5c197467fb762ec305b2e8890a0cb7c45c8d36f3492c7ee5cb0dabff81b26',
        'size': (1447, 1087),
        'outline': [(0,475),(52,475),(95,478),(138,481),(180,486),(220,492),(252,499),(285,510),(318,520),(337,526),(340,530),(316,532),(279,524),(244,520),(210,516),(177,514),(132,511),(91,512),(44,515),(0,520)],
    },
    'light': {
        'sha': 'a91a7ddac80c0e1b02db9b01e8004884468fb878468a769547b014d8ca1a51ec',
        'size': (1446, 1087),
        'outline': [(0,483),(25,478),(55,478),(85,479),(120,479),(155,481),(190,483),(230,489),(265,494),(294,505),(321,514),(329,521),(309,527),(286,525),(255,522),(224,518),(200,519),(175,521),(154,519),(130,518),(108,518),(86,521),(60,525),(50,535),(47,546),(25,548),(0,543)],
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
    mask = Image.new('L', SIZE, 0)
    ImageDraw.Draw(mask).polygon([(x-CROP[0],y-CROP[1]) for x,y in spec['outline']], fill=255)
    art.putalpha(mask.filter(ImageFilter.GaussianBlur(1.0)))
    buffer = io.BytesIO()
    art.save(buffer, 'WEBP', quality=89, method=6, alpha_quality=100)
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
