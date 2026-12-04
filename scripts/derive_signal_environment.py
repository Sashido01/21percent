#!/usr/bin/env python3
"""Extract only decorative terrain fragments, never the full SIGNAL ROOM screenshot.
Authoring: Pillow 12.3.0 / libwebp 1.6.0; no runtime dependency.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import io
from PIL import Image, ImageDraw, ImageFilter

CROP = (880, 100, 1446, 580)
SIZE = (566, 480)
SPECS = {
    'dark': {
        'sha': '2ad5c197467fb762ec305b2e8890a0cb7c45c8d36f3492c7ee5cb0dabff81b26',
        'size': (1447, 1087),
        'polygons': [
            [(950,167),(961,147),(978,134),(993,123),(1014,118),(1037,111),(1060,108),(1091,102),(1120,105),(1150,115),(1179,119),(1202,130),(1223,137),(1240,143),(1261,150),(1286,156),(1308,165),(1318,175),(1267,175),(1245,165),(1215,158),(1192,154),(1165,146),(1141,144),(1117,141),(1086,139),(1053,141),(1025,146),(1000,152),(974,169),(960,171)],
            [(1362,185),(1377,193),(1387,208),(1401,220),(1414,240),(1425,254),(1425,271),(1414,266),(1405,254),(1394,241),(1385,229),(1362,214)],
            [(896,575),(923,565),(948,548),(969,543),(989,536),(1006,530),(1021,531),(1037,534),(1046,540),(1037,545),(1018,549),(999,557),(982,560),(964,569),(939,575)],
            [(1380,420),(1393,414),(1407,417),(1422,432),(1445,441),(1445,530),(1430,545),(1413,558),(1391,567),(1369,572),(1332,574),(1320,569),(1343,556),(1366,550),(1385,538),(1400,523),(1405,502),(1409,482),(1413,464),(1404,447),(1380,434)]
        ],
    },
    'light': {
        'sha': 'a91a7ddac80c0e1b02db9b01e8004884468fb878468a769547b014d8ca1a51ec',
        'size': (1446, 1087),
        'polygons': [
            [(950,167),(962,147),(979,133),(996,122),(1021,114),(1040,108),(1067,107),(1088,102),(1120,102),(1149,113),(1177,117),(1201,130),(1227,137),(1248,143),(1268,150),(1289,156),(1308,164),(1322,175),(1267,175),(1245,165),(1218,158),(1191,153),(1162,145),(1138,141),(1110,139),(1082,140),(1050,144),(1022,150),(996,156),(975,169),(959,172)],
            [(1362,185),(1378,193),(1390,209),(1404,225),(1415,241),(1422,255),(1424,277),(1413,271),(1406,261),(1392,243),(1384,229),(1362,214)],
            [(900,573),(925,562),(949,550),(969,543),(989,536),(1005,531),(1022,530),(1041,536),(1050,543),(1040,550),(1021,553),(1001,560),(979,566),(960,574),(930,579)],
            [(1382,421),(1396,414),(1410,418),(1426,432),(1445,443),(1445,526),(1431,544),(1412,557),(1392,569),(1367,574),(1334,574),(1320,568),(1344,555),(1366,549),(1387,539),(1400,523),(1405,502),(1410,480),(1412,462),(1403,445),(1382,434)]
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
    mask = Image.new('L', SIZE, 0)
    draw = ImageDraw.Draw(mask)
    for outline in spec['polygons']:
        draw.polygon([(x-CROP[0], y-CROP[1]) for x,y in outline], fill=255)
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
