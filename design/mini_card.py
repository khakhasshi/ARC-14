"""Create the product card and FreeCAD thumbnails from the two studio renders."""
from io import BytesIO
import os
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
WORK = Path(os.environ.get('ARC_WORK', ROOT/'.arc_work'))
RESIZE = Image.Resampling.LANCZOS


def thumbnail(path, image):
    buf = BytesIO()
    image.resize((256,256),RESIZE).save(buf,'PNG',optimize=True)
    name = 'thumbnails/Thumbnail.png'
    with ZipFile(path,'a',compression=ZIP_DEFLATED) as archive:
        if name not in archive.namelist():
            archive.writestr(name,buf.getvalue())
        assert archive.testzip() is None


def generate():
    import json
    info = json.loads((WORK/'poses.json').read_text(encoding='utf-8'))
    code = info['parts'][info['prop']]
    out = ROOT/code
    cast = Image.open(WORK/'cast.png').convert('RGBA')
    worn = Image.open(WORK/'fitted.png').convert('RGB')
    sheet = Image.new('RGB',(2320,1220),'white')
    mask = Image.new('L',sheet.size)
    ImageDraw.Draw(mask).ellipse((185,1040,2135,1084),fill=58)
    sheet.paste((71,65,60),(0,0,*sheet.size),mask.filter(ImageFilter.GaussianBlur(21)))
    art = ImageOps.contain(cast,(2320,1035),RESIZE)
    sheet.paste(art,((2320-art.width)//2,14),art)
    sheet.save(out/(code+'.png'))
    worn.save(out/('ARC14_'+code+'.png'))
    thumbnail(out/(code+'.FCStd'),ImageOps.pad(sheet,(2320,2320),color='white'))
    thumbnail(out/('ARC14_'+code+'.FCStd'),ImageOps.fit(worn,(1300,1300)))
    card = Image.new('RGB',(2180,1000),'white')
    card.paste(worn.resize((878,1000),RESIZE),(0,0))
    card.paste(sheet.resize((1302,685),RESIZE),(878,165))
    d = ImageDraw.Draw(card)
    cn = '/System/Library/Fonts/Hiragino Sans GB.ttc'
    en = '/System/Library/Fonts/Avenir Next.ttc'
    d.rectangle((956,100,965,162),fill='#178883')
    d.text((986,93),code[:-2]+'-'+code[-2:],font=ImageFont.truetype(en,57),fill='#19373e')
    d.text((1212,110),'微型实心塑胶道具',font=ImageFont.truetype(cn,33,index=2),fill='#425e65')
    d.line((956,864,2107,864),fill='#bfd0d0',width=2)
    d.text((956,890),'ARC-14   /   35.0 mm',font=ImageFont.truetype(en,33,index=2),fill='#206c70')
    d.text((2107,909),'单件成型   ·   握柱直径 3.18 mm',font=ImageFont.truetype(cn,30),fill='#425e65',anchor='rm')
    card.save(out/'Preview.png')
    card.resize((1090,500),RESIZE).save(WORK/'preview.png')


if __name__=='__main__':
    generate()
