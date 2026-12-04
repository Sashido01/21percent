#!/usr/bin/env python3
"""Derive isolated ENDURANCE stations from the two immutable concept WebPs.
Optional authoring: Pillow 12.3.0/libwebp 1.6.0; no runtime dependency.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import io
from PIL import Image, ImageDraw, ImageFilter, ImageChops

specs = {
  'dark': {
    'sha':'2ad5c197467fb762ec305b2e8890a0cb7c45c8d36f3492c7ee5cb0dabff81b26', 'size':(1447,1087),
    'station':[(47,43),(52,36),(60,35),(65,29),(72,30),(78,35),(78,44),(87,34),(95,27),(102,25),(104,20),(114,17),(120,14),(129,15),(141,19),(148,28),(149,35),(151,40),(151,57),(147,67),(145,72),(151,68),(158,70),(161,74),(161,86),(160,90),(154,94),(151,97),(143,96),(136,92),(132,89),(128,99),(120,108),(111,114),(101,117),(90,117),(82,112),(75,108),(70,101),(70,94),(68,89),(68,76),(70,68),(64,65),(63,72),(57,74),(50,72),(46,68),(47,59),(50,55),(50,51),(47,48)],
    'holes':[[(110,34),(121,30),(129,31),(131,39),(130,52),(127,61),(120,65),(112,61),(110,56),(99,53),(97,50),(103,40)],[(88,71),(96,72),(105,76),(115,77),(114,83),(106,92),(99,98),(91,100),(87,94)],[(64,55),(71,57),(76,60),(73,66),(64,63)]],
    'base':[(20,110),(32,107),(53,105),(68,105),(87,108),(115,109),(136,112),(154,116),(166,120),(172,124),(168,128),(144,129),(120,131),(101,132),(91,134),(78,134),(70,137),(59,135),(48,132),(38,128),(29,121)]
  },
  'light': {
    'sha':'a91a7ddac80c0e1b02db9b01e8004884468fb878468a769547b014d8ca1a51ec', 'size':(1446,1087),
    'station':[(47,38),(53,32),(60,31),(62,28),(69,25),(76,27),(81,31),(80,43),(88,35),(96,28),(101,26),(102,21),(110,17),(119,14),(130,16),(143,21),(150,30),(152,36),(152,43),(150,59),(146,69),(148,73),(151,69),(158,71),(163,75),(163,85),(160,88),(162,91),(158,95),(150,98),(141,94),(133,91),(128,100),(119,110),(111,116),(101,119),(92,119),(82,114),(76,108),(70,101),(68,91),(66,88),(66,73),(70,66),(64,63),(63,69),(56,73),(49,72),(43,66),(44,57),(48,53),(49,49),(47,46)],
    'holes':[[(109,43),(119,33),(128,32),(131,39),(131,51),(128,63),(119,65),(113,60),(110,55),(101,54),(99,51)],[(95,72),(104,76),(116,78),(115,84),(107,94),(99,100),(91,101),(89,92)],[(65,55),(72,57),(75,60),(72,65),(64,61)]],
    'base':[(12,110),(25,106),(47,103),(69,102),(88,103),(111,105),(135,110),(153,115),(168,121),(176,126),(170,132),(147,133),(119,134),(96,134),(71,134),(49,134),(34,131),(23,125),(16,118)]
  }
}

def derive(data, theme):
    s = specs[theme]
    if sha256(data).hexdigest() != s['sha']:
        raise ValueError('Original concept SHA-256 mismatch')
    with Image.open(io.BytesIO(data)) as original:
        if original.size != s['size']:
            raise ValueError('Original concept dimensions differ')
        art = original.crop((355,275,565,425)).convert('RGBA')
    station = Image.new('L',art.size,0)
    ImageDraw.Draw(station).polygon(s['station'],fill=255)
    for hole in s['holes']:
        ImageDraw.Draw(station).polygon(hole,fill=0)
    base = Image.new('L',art.size,0)
    ImageDraw.Draw(base).polygon(s['base'],fill=255)
    # Soft taper at the planet edge, away from the adjacent text.
    for x in range(155,177):
        for y in range(100,141):
            base.putpixel((x,y),round(base.getpixel((x,y))*max(0,(177-x)/22)))
    mask = ImageChops.lighter(station,base).filter(ImageFilter.GaussianBlur(0.65))
    art.putalpha(mask)
    out = Image.new('RGBA',(192,144))
    out.paste(art.crop((0,8,192,152)),(0,0))
    buffer = io.BytesIO()
    out.save(buffer,'WEBP',quality=92,method=6,alpha_quality=100)
    return buffer.getvalue()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('theme', choices=tuple(specs))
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
