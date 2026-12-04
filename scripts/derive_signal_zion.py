#!/usr/bin/env python3
"""Derive isolated ZION city platforms from the approved immutable WebP concepts.
Authoring only: Pillow 12.3.0 / libwebp 1.6.0; no runtime dependency.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import io
from PIL import Image, ImageDraw, ImageFilter

CROP = (450, 410, 615, 565)
SIZE = (168, 160)
SPECS = {
    'dark': {
        'sha': '2ad5c197467fb762ec305b2e8890a0cb7c45c8d36f3492c7ee5cb0dabff81b26',
        'size': (1447, 1087),
        'polygons': [
            # Discrete towers: preserve transparent gaps between spires.
            [(22,91),(22,83),(24,80),(24,77),(26,78),(26,87),(29,85),(29,91)],
            [(30,87),(30,70),(32,64),(34,64),(34,56),(36,55),(36,63),(38,66),(38,85)],
            [(40,85),(40,71),(43,69),(43,63),(45,62),(46,70),(49,72),(49,84)],
            [(51,85),(51,53),(54,50),(56,48),(56,37),(59,36),(60,48),(65,50),(65,60),(70,60),(70,86)],
            [(67,86),(67,42),(72,39),(72,18),(79,15),(87,17),(88,55),(89,55),(90,86)],
            [(89,87),(89,40),(94,37),(99,37),(102,39),(103,59),(106,62),(108,73),(109,87)],
            [(107,83),(107,54),(111,51),(111,46),(113,43),(113,32),(115,25),(117,26),(117,43),(120,45),(120,53),(123,54),(123,83)],
            [(126,82),(126,66),(129,59),(130,51),(130,42),(132,40),(133,44),(133,51),(135,58),(136,81)],
            # Front of the city, stepped floating rock, and overhangs.
            [(16,91),(22,89),(34,88),(36,84),(48,82),(52,82),(60,81),(64,78),(66,77),(70,68),(79,68),(80,57),(87,55),(92,57),(93,61),(104,62),(108,66),(109,76),(121,79),(128,80),(139,81),(140,91),(143,93),(150,98),(154,102),(154,106),(148,107),(147,111),(140,113),(139,117),(133,120),(130,124),(123,125),(119,129),(114,131),(112,135),(106,135),(105,140),(100,144),(90,144),(86,141),(82,138),(78,138),(76,135),(71,134),(65,132),(64,128),(58,127),(54,124),(53,119),(47,119),(44,116),(40,115),(38,110),(36,106),(29,104),(27,101),(22,100),(19,98),(18,94)]
        ],
    },
    'light': {
        'sha': 'a91a7ddac80c0e1b02db9b01e8004884468fb878468a769547b014d8ca1a51ec',
        'size': (1446, 1087),
        'polygons': [
            [(14,91),(14,77),(19,76),(20,79),(21,73),(23,71),(26,73),(28,77),(28,90)],
            [(29,86),(29,61),(31,58),(31,52),(34,51),(36,53),(37,60),(39,64),(39,84)],
            [(40,85),(40,63),(43,60),(46,60),(48,63),(48,85)],
            [(50,84),(50,51),(53,49),(54,44),(54,36),(57,35),(60,35),(61,44),(62,49),(65,50),(65,43),(66,41),(68,41),(68,84)],
            [(68,85),(68,19),(76,14),(82,14),(88,17),(88,51),(91,56),(92,85)],
            [(94,86),(94,41),(99,38),(102,38),(106,40),(106,54),(108,55),(108,84)],
            [(108,84),(108,54),(110,50),(110,46),(111,44),(111,33),(113,25),(116,25),(118,28),(118,44),(120,46),(121,43),(123,43),(125,45),(125,57),(127,60),(127,82)],
            [(128,82),(128,69),(131,67),(133,67),(136,70),(136,81)],
            [(15,91),(22,89),(32,87),(35,84),(44,84),(49,83),(53,82),(59,83),(63,79),(67,80),(69,68),(78,68),(80,58),(87,54),(91,56),(93,62),(103,62),(108,65),(108,78),(121,80),(126,79),(136,80),(142,80),(143,90),(147,94),(147,98),(148,104),(142,106),(141,110),(137,112),(136,116),(130,120),(128,124),(124,125),(121,129),(116,130),(113,134),(105,136),(100,142),(97,144),(88,145),(85,141),(80,140),(79,137),(74,136),(72,132),(66,131),(64,128),(57,126),(53,124),(51,120),(46,119),(44,115),(40,114),(36,110),(35,106),(28,105),(26,101),(21,100),(18,98),(16,95)]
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
    output = Image.new('RGBA', SIZE)
    output.paste(art, (1, 2))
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
