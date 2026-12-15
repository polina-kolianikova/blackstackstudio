from pathlib import Path
import json
from PIL import Image, ImageOps, ImageDraw, ImageFont

root = Path('visual-artifacts')
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 12)
checks = json.loads((root/'checks.json').read_text(encoding='utf8'))

def sheet(target, stems, size=(384, 260), columns=3, batch=18):
    stems = [stem for stem in stems if (root/(stem[0]+'.png')).is_file()]
    for start in range(0, len(stems), batch):
        rows = stems[start:start+batch]
        w,h=size
        canvas = Image.new('RGB',(w*columns,(h+32)*((len(rows)+columns-1)//columns)),(24,24,24))
        draw=ImageDraw.Draw(canvas)
        for i,(stem,label) in enumerate(rows):
            with Image.open(root/(stem+'.png')) as src:
                x,y= (i%columns)*w, (i//columns)*(h+32)
                thumb=ImageOps.contain(src.convert('RGB'),(w-8,h-8))
                canvas.paste(thumb,(x+(w-thumb.width)//2,y+(h-thumb.height)//2))
                draw.text((x+4,y+h),label[:67],fill='white',font=font)
        canvas.save(root/(target+f'-{start//batch+1}.jpg'),quality=88,optimize=True)

for width in (390,1440):
    for lang in ('ru','en','uk','ka'):
        selected=[item for item in checks if item['lang']==lang and item['width']==width]
        sheet(f'contact-{lang}-{width}',[(item['stem'],item['path']+(' [fallback]' if item['reduced'] and '-reduced' in item['stem'] else '')) for item in selected], size=(366,252) if width==1440 else (158,320),columns=4 if width==390 else 3)
    focus = []
    for item in checks:
        if item['width']!=width or item['path'] not in ('/','/en/','/ka/','/uk/'): continue
        for suffix in ('','-projects','-projects-advance','-team','-services','-footer'):
            focus.append((item['stem']+suffix,item['lang']+' '+(suffix[1:] or 'hero')+(' reduced' if item['reduced'] else '')))
    sheet(f'focus-{width}',focus,size=(500,330) if width==1440 else (190,380),columns=3 if width==1440 else 5,batch=24)
