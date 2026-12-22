"""Render the model selector and pose keys using the same WebGL viewer as the site."""
from pathlib import Path
import base64
import io
import subprocess
import sys
from PIL import Image
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
assets = root.parent/'docs'/'assets'
(root/'.work').mkdir(exist_ok=True)
for code in ('BK35','GC35'):
    im = Image.open(root.parent/code/(code+'.png')).convert('RGBA')
    im = im.crop((0,0,im.width,int(im.height*.8)))
    im.putalpha(im.convert('L').point(lambda v: min(255,(255-v)*4)))
    im = im.crop(im.getbbox())
    im.thumbnail((256,100),Image.Resampling.LANCZOS)
    im.save(assets/(code+'.webp'),quality=95)
if '--gear' in sys.argv:
    sys.exit()
subprocess.run(['node_modules/.bin/esbuild','viewer.js','--bundle','--format=iife',
                '--global-name=ARC','--outfile=.work/view.js'],cwd=root,check=True)

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={'width':768,'height':768})
    page.goto('http://127.0.0.1:8652/assets/')
    page.set_content('<canvas style="width:768px;height:768px"></canvas>')
    page.evaluate("document.head.innerHTML='<base href=\"/\">'")
    page.add_script_tag(path=root/'.work'/'view.js')
    page.evaluate("window.v = new ARC.Viewer(document.querySelector('canvas'),()=>{},()=>{});void 0")
    for look in ['base','field','rest']:
        page.evaluate('look=>v.show(look)',look)
        for pose in range(7 if look=='base' else 1):
            data = page.evaluate("""async n=>{
                v.yaw=n===3||n===4?-52:n===5||n===6?-6:-22;
                v.pitch=n===6?5:10;
                v.setPose(v.rig.poses[n||1],+(n===6),false,true);
                await new Promise(requestAnimationFrame);
                v.shadows.forEach(o=>o.visible=false);
                return v.snapshot();
            }""",pose)
            im = Image.open(io.BytesIO(base64.b64decode(data.split(',')[1]))).convert('RGBA')
            im = im.crop(im.getbbox())
            if not pose:
                im.save(root/'.work'/(look+'.png'))
                w,h = im.size
                size = int(h*.58)
                im = im.crop(((w-size)//2,0,(w+size)//2,int(h*.43)))
            im.thumbnail((260,230),Image.Resampling.LANCZOS)
            im.save(assets/((f'pose{pose}' if pose else look)+'.webp'),quality=94)
    browser.close()
