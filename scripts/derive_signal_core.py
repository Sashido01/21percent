#!/usr/bin/env python3
"""Derive the isolated core from the approved immutable dark concept.
Optional authoring: Pillow 12.3.0 and libwebp 1.6.0 produced the checked-in bytes.
No Pillow dependency for the portal or standard CI.
"""
from pathlib import Path
from hashlib import sha256
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import argparse
import io

SOURCE_SHA = '2ad5c197467fb762ec305b2e8890a0cb7c45c8d36f3492c7ee5cb0dabff81b26'
CROP = (710, 125, 1025, 550)
# Coordinates relative to the crop: only vessel and cables, no page UI.
BODY = [(104,36),(112,31),(130,28),(139,37),(170,37),(178,31),(196,31),(206,44),(224,48),(241,62),(247,77),(260,89),(268,105),(271,120),(268,133),(261,145),(254,153),(254,292),(268,299),(281,310),(290,323),(294,336),(293,349),(284,363),(266,372),(244,379),(207,386),(154,390),(104,386),(65,379),(39,368),(26,357),(20,344),(24,328),(37,312),(49,303),(58,292),(57,153),(49,145),(43,132),(40,120),(42,103),(50,87),(59,77),(65,64),(80,53),(97,46)]
CABLES = [
 [(49,151),(43,173),(32,191),(23,207),(19,222),(18,237),(23,253),(34,274),(51,298),(58,295),(43,275),(32,254),(27,239),(26,224),(31,209),(41,192),(50,174),(56,157)],
 [(263,150),(270,169),(281,190),(290,205),(296,221),(299,236),(294,254),(284,273),(269,296),(261,294),(277,271),(287,251),(291,235),(288,222),(282,206),(272,189),(265,174),(255,155)],
 [(54,164),(47,193),(42,222),(43,250),(51,274),(62,291),(67,289),(57,271),(50,248),(49,224),(54,194),(60,166)],
 [(252,166),(262,194),(271,221),(272,245),(264,271),(253,288),(259,291),(271,273),(279,246),(279,220),(270,191),(260,163)]
]


def derive(data):
    if sha256(data).hexdigest() != SOURCE_SHA:
        raise ValueError('Original concept SHA-256 mismatch')
    with Image.open(io.BytesIO(data)) as original:
        if original.size != (1447, 1087):
            raise ValueError('Original concept dimensions differ')
        art = original.crop(CROP).convert('RGBA')
    raw_body = Image.new('L', art.size, 0)
    ImageDraw.Draw(raw_body).polygon(BODY, fill=255)
    # Trim the dark background fringe, without disconnecting the cables.
    mask = raw_body.filter(ImageFilter.MinFilter(5))
    for box in [(35,137,68,170),(246,137,280,170),(36,280,74,313),(244,280,280,313)]:
        mask.paste(raw_body.crop(box), box)
    cables = Image.new('L', art.size, 0)
    for outline in CABLES:
        ImageDraw.Draw(cables).polygon(outline, fill=255)
    mask = ImageChops.lighter(mask, cables).filter(ImageFilter.GaussianBlur(0.50))
    art.putalpha(mask)
    result = Image.new('RGBA', (320,400))
    result.paste(art.crop((0,15,315,408)), (2,3))
    out = io.BytesIO()
    result.save(out, 'WEBP', quality=92, method=6, alpha_quality=100)
    return out.getvalue()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    data = derive(args.source.read_bytes())
    if args.check:
        if args.output.read_bytes() != data:
            raise SystemExit('Derived asset differs')
    else:
        with args.output.open('xb') as out:
            out.write(data)
    print(f'{len(data)} bytes; SHA256 {sha256(data).hexdigest()}')
