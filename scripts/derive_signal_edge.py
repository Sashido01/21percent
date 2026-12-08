#!/usr/bin/env python3
"""Extract the lower-right decorative ridge without copying the interface."""
from pathlib import Path
from hashlib import sha256
import argparse
import io
from PIL import Image, ImageDraw, ImageFilter

CROP = (1304, 758, 1446, 837)
SIZE = (142, 79)
SPECS = {
    'dark': ('2ad5c197467fb762ec305b2e8890a0cb7c45c8d36f3492c7ee5cb0dabff81b26', (1447, 1087), [(1338,819),(1356,810),(1368,805),(1377,797),(1386,795),(1394,788),(1401,783),(1408,779),(1411,774),(1423,779),(1430,772),(1435,763),(1441,763),(1445,766),(1445,833),(1425,833),(1416,829),(1409,825),(1387,823),(1370,820),(1346,822)]),
    'light': ('a91a7ddac80c0e1b02db9b01e8004884468fb878468a769547b014d8ca1a51ec', (1446, 1087), [(1308,830),(1309,826),(1319,825),(1320,819),(1329,818),(1330,809),(1340,808),(1340,802),(1350,801),(1350,794),(1360,793),(1360,788),(1374,788),(1374,783),(1394,783),(1394,787),(1403,783),(1404,775),(1414,776),(1415,773),(1425,772),(1430,767),(1445,767),(1445,807),(1436,808),(1436,820),(1426,821),(1425,831),(1416,832),(1407,827),(1398,827),(1386,823),(1361,823),(1346,830)])
}

def derive(data, theme):
    digest, dims, outline = SPECS[theme]
    if sha256(data).hexdigest() != digest:
        raise ValueError('Original concept SHA-256 mismatch')
    with Image.open(io.BytesIO(data)) as original:
        if original.size != dims:
            raise ValueError('Original concept dimensions differ')
        art = original.crop(CROP).convert('RGBA')
    mask = Image.new('L', SIZE, 0)
    ImageDraw.Draw(mask).polygon([(x-CROP[0], y-CROP[1]) for x,y in outline], fill=255)
    art.putalpha(mask.filter(ImageFilter.GaussianBlur(0.7)))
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
