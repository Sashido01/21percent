#!/usr/bin/env python3
"""Derive isolated OASIS artwork from the immutable approved concepts.
Authoring only: Pillow 12.3.0 / libwebp 1.6.0; no runtime dependency.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import io
from PIL import Image, ImageDraw, ImageFilter

CROP = (1000, 405, 1260, 550)
SIZE = (260, 145)
SPECS = {
    'dark': {
        'sha': '2ad5c197467fb762ec305b2e8890a0cb7c45c8d36f3492c7ee5cb0dabff81b26',
        'size': (1447, 1087),
        'polygons': [
            [(64,123),(65,119),(74,111),(87,104),(97,98),(103,92),(104,83),(99,80),(91,77),(85,72),(82,66),(82,55),(85,51),(90,49),(90,44),(98,36),(105,30),(116,24),(124,20),(140,20),(149,23),(155,27),(160,33),(162,39),(174,41),(180,44),(181,50),(181,64),(175,69),(163,73),(160,77),(158,85),(151,92),(143,97),(143,107),(151,111),(160,118),(161,123)],
            [(54,119),(55,68),(59,67),(60,59),(61,59),(61,67),(71,68),(73,71),(73,121)],
            [(76,121),(77,92),(83,88),(85,89),(86,120)],
            [(156,121),(157,104),(164,101),(165,95),(167,95),(167,101),(173,102),(175,121)],
            [(175,121),(178,90),(184,86),(187,86),(187,78),(189,78),(190,86),(195,88),(196,121)],
            [(197,121),(200,70),(205,67),(208,63),(208,45),(209,44),(210,62),(214,66),(218,70),(218,121)],
            [(218,121),(219,108),(222,105),(223,97),(225,97),(226,106),(228,107),(229,120),(236,121),(238,123),(235,125),(64,125),(57,122)]
        ],
    },
    'light': {
        'sha': 'a91a7ddac80c0e1b02db9b01e8004884468fb878468a769547b014d8ca1a51ec',
        'size': (1446, 1087),
        'polygons': [
            [(65,125),(72,116),(82,111),(96,103),(108,95),(109,87),(103,82),(94,77),(85,72),(79,67),(77,63),(77,48),(81,43),(86,42),(87,36),(95,27),(103,22),(114,17),(122,14),(137,14),(145,17),(151,20),(158,26),(162,34),(175,37),(181,40),(183,45),(183,62),(177,67),(162,72),(159,81),(155,86),(148,91),(140,97),(140,106),(150,111),(159,119),(161,125)],
            [(51,118),(52,61),(59,60),(60,44),(62,44),(62,60),(69,60),(71,63),(71,122)],
            [(47,112),(46,87),(48,83),(51,84),(51,118)],
            [(73,121),(73,87),(77,85),(83,86),(83,120)],
            [(85,117),(87,101),(90,99),(91,97),(93,98),(94,102),(94,119)],
            [(156,124),(157,103),(163,101),(164,94),(166,94),(166,101),(171,103),(173,124)],
            [(175,124),(175,88),(181,85),(184,85),(185,77),(187,77),(187,83),(192,86),(193,124)],
            [(194,124),(197,69),(202,65),(204,60),(204,42),(207,41),(208,59),(211,61),(215,67),(215,124)],
            [(216,124),(216,94),(221,89),(223,91),(225,95),(225,117),(232,117),(232,121),(236,121),(233,126),(59,127),(54,125)]
        ],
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
    draw = ImageDraw.Draw(mask)
    for outline in spec['polygons']:
        draw.polygon(outline, fill=255)
    art.putalpha(mask.filter(ImageFilter.GaussianBlur(0.55)))
    buffer = io.BytesIO()
    art.save(buffer, 'WEBP', quality=92, method=6, alpha_quality=100)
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
