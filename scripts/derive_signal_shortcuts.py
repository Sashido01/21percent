#!/usr/bin/env python3
"""Extract three separate shortcut illustrations into a compact transparent sprite.
Authoring only; exact approved source, no flattened UI and no runtime dependencies.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import io
from PIL import Image, ImageDraw, ImageFilter

CELL = 144
SIZE = (3*CELL, CELL)
CROPS = [(55,595,195,735), (380,595,520,735), (695,595,835,735)]
SPECS = {
    'dark': {
        'sha': '2ad5c197467fb762ec305b2e8890a0cb7c45c8d36f3492c7ee5cb0dabff81b26',
        'size': (1447,1087),
        'polygons': [
            [(58,635),(159,602),(166,603),(168,609),(178,607),(184,610),(184,686),(180,699),(92,729),(80,725),(64,721),(59,710)],
            [(397,631),(452,610),(504,629),(505,637),(482,650),(494,655),(494,664),(480,672),(506,682),(506,690),(455,713),(396,692),(396,682),(415,672),(405,663),(405,656),(420,650),(397,638)],
            [(706,641),(797,606),(820,614),(824,623),(824,686),(819,696),(725,723),(705,709)]
        ],
    },
    'light': {
        'sha': 'a91a7ddac80c0e1b02db9b01e8004884468fb878468a769547b014d8ca1a51ec',
        'size': (1446,1087),
        'polygons': [
            [(58,636),(157,600),(165,601),(166,608),(178,606),(183,608),(183,686),(179,697),(94,731),(81,727),(65,724),(59,711)],
            [(395,632),(451,609),(504,627),(506,641),(485,652),(501,660),(502,670),(483,679),(508,688),(508,700),(454,724),(396,701),(395,688),(417,676),(405,666),(405,657),(418,652),(396,641)],
            [(705,641),(797,606),(822,615),(824,625),(824,690),(817,703),(727,729),(704,716)]
        ],
    },
}

def derive(data, theme):
    spec = SPECS[theme]
    if sha256(data).hexdigest() != spec['sha']:
        raise ValueError('Original concept SHA-256 mismatch')
    canvas = Image.new('RGBA', SIZE)
    with Image.open(io.BytesIO(data)) as original:
        if original.size != spec['size']:
            raise ValueError('Original concept dimensions differ')
        for idx,(box,outline) in enumerate(zip(CROPS,spec['polygons'],strict=True)):
            art=original.crop(box).convert('RGBA')
            mask=Image.new('L',art.size,0)
            ImageDraw.Draw(mask).polygon([(x-box[0],y-box[1]) for x,y in outline], fill=255)
            art.putalpha(mask.filter(ImageFilter.GaussianBlur(1.25)))
            canvas.paste(art,(idx*CELL+2,2))
    out=io.BytesIO()
    canvas.save(out,'WEBP',quality=92,method=6,alpha_quality=100)
    return out.getvalue()

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('theme',choices=tuple(SPECS))
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    data=derive(args.source.read_bytes(),args.theme)
    if args.check:
        if args.output.read_bytes()!=data:
            raise SystemExit('Derived asset differs')
    else:
        with args.output.open('xb') as out:
            out.write(data)
    print(f'{len(data)} bytes; SHA256 {sha256(data).hexdigest()}')
