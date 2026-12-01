#!/usr/bin/env python3
"""Rebuild the approved MAXIMUS export carriers from the immutable poster.
Optional authoring tool; no Pillow dependency for the portal or standard CI.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, features, __version__ as pillow_version
import argparse, hashlib, tempfile

PORTAL=Path(__file__).resolve().parents[1]/'docs/portal'
POSTER_SHA='ccfecd8e2def213f84af5da26f51966b31159f6f20f17240460d126b6ae446e3'
FONT_SHA={'DejaVuSans.ttf':'57f73e11f51999432bf7ab22ce55b6f945d5eca1bf824404cfa9ec2e3718c84e','DejaVuSans-Bold.ttf':'a4c5bc453ca281d90ea079e596da7ae0dfeb5777497c29ec254e76d97ff6f890'}
EXPORTS={'maximus-avatar.png':'beb1d5779a6d12be428dc35be75b19c026c7ba0c9596e5a113c12522c0a137c4','maximus-icon.webp':'e10bbf5fd47cff0082e5f919a1e39c43e315ed8c9d37c1a598cd6fc1c356f262','maximus-welcome.png':'e8b69912d4759b33ca160d69948034d8218efbd11af23f5ca42a6a2b86d3ca58'}
DARK=(11,16,22)
LIME=(181,255,61)
WHITE=(245,247,250)
SIZES={'maximus-poster.webp':(704,883),'maximus-avatar.png':(512,512),'maximus-icon.webp':(128,128),'maximus-welcome.png':(640,360)}

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def build(source, out, font_dir):
    if sha(source)!=POSTER_SHA: raise ValueError('Original poster SHA-256 mismatch')
    with Image.open(source) as img:
        art=img.convert('RGB')
    if art.size!=SIZES['maximus-poster.webp']:
        raise ValueError('Unexpected original dimensions')
    # Original head and shoulders, with a circular-safe margin for Telegram.
    avatar=Image.new('RGB',(512,512),DARK)
    face=art.crop((190,29,530,369)).resize((414,414),Image.Resampling.LANCZOS)
    avatar.paste(face,(49,49))
    # Feather only the outer edge of the square crop (not the character).
    mask=Image.new('L',(414,414)); pix=mask.load()
    for y in range(414):
        for x in range(414):
            pix[x,y]=min(255,round(min(x,y,413-x,413-y)/18*255))
    avatar=Image.new('RGB',(512,512),DARK); avatar.paste(face,(49,49),mask)
    avatar.save(out/'maximus-avatar.png',optimize=True)
    avatar.resize((128,128),Image.Resampling.LANCZOS).save(out/'maximus-icon.webp',quality=84,method=6)
    # Use original figure and scene at right; no redrawing or changed character pose.
    banner=Image.new('RGB',(640,360),DARK)
    section=art.crop((96,24,608,700)).resize((273,360),Image.Resampling.LANCZOS)
    # Smooth join, keep the full height of the chosen source frame.
    alpha=Image.new('L',(273,360),255); p=alpha.load()
    for y in range(360):
        for x in range(36): p[x,y]=round(x/35*255)
    banner.paste(section,(367,0),alpha)
    d=ImageDraw.Draw(banner)
    # Original terminal wordmark expressed on the same modular 28x7 grid.
    glyphs=[(0,LIME,['1000','1100','0110','0011','0110','1100','1000']), (5,WHITE,['01110','10001','00001','00110','01000','10000','11111']), (12,WHITE,['010','110','010','010','010','010','111']), (17,WHITE,['1100001','1100010','0000100','0001000','0010000','0100011','1000011']), (25,LIME,['000','000','000','000','000','000','111'])]
    for gx,color,rows in glyphs:
        for y,row in enumerate(rows):
            for x,ch in enumerate(row):
                if ch=='1': d.rectangle((34+(gx+x)*5,40+y*5,38+(gx+x)*5,44+y*5),fill=color)
    font=str(font_dir/'DejaVuSans.ttf'); bold=str(font_dir/'DejaVuSans-Bold.ttf')
    d.text((32,115),'MAXIMUS',font=ImageFont.truetype(bold,38),fill=WHITE)
    d.text((34,170),'SIGNAL ROOM',font=ImageFont.truetype(bold,20),fill=LIME)
    d.text((34,215),'Помощник финансового',font=ImageFont.truetype(font,15),fill=(191,204,215))
    d.text((34,237),'клуба 21%',font=ImageFont.truetype(font,15),fill=(191,204,215))
    for i,c in enumerate([(169,112,255),(33,212,219),LIME]):
        d.rectangle((34+i*12,307-i*8,43+i*12,316-i*8),fill=c)
    banner.save(out/'maximus-welcome.png',optimize=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font-dir',type=Path,default=Path('/usr/share/fonts/truetype/dejavu'))
    parser.add_argument('--write',action='store_true',help='Replace export carriers only after exact digest verification')
    args=parser.parse_args()
    if pillow_version!='12.3.0' or any(features.version(k)!=v for k,v in {'webp':'1.6.0','zlib':'1.3.1','freetype2':'2.14.3'}.items()):
        raise ValueError('Reference encoder environment differs; do not overwrite approved exports')
    for name,digest in FONT_SHA.items():
        if sha(args.font_dir/name)!=digest: raise ValueError('Font mismatch: '+name)
    with tempfile.TemporaryDirectory(prefix='maximus-exports-') as tmp:
        out=Path(tmp)
        build(PORTAL/'maximus-poster.webp',out,args.font_dir)
        for name,digest in EXPORTS.items():
            if sha(out/name)!=digest: raise ValueError('Reproduction mismatch: '+name)
            if not args.write and sha(PORTAL/name)!=digest: raise ValueError('Tracked export mismatch: '+name)
        if args.write:
            for name in EXPORTS: (PORTAL/name).write_bytes((out/name).read_bytes())
    print('PASS: exact reproduction of three MAXIMUS exports')

if __name__=='__main__': main()
