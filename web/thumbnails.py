"""Render the model selector and pose keys using the same WebGL viewer as the site."""
from pathlib import Path
import base64
import io
import json
import subprocess
import sys
from PIL import Image
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
assets = root.parent/'docs'/'assets'
(root/'.work').mkdir(exist_ok=True)
catalog = json.loads((root.parent/'design/gear.json').read_text())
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
    page.evaluate("""async ()=>{
        await v.show('base');
        await v.mountProps();
        v.setPose(v.rig.poses[1],0,false,true);
        await new Promise(requestAnimationFrame);
        v.shadows.forEach(o=>o.visible=false);
        v.rig.frames.Figure.visible=false;
    }""")
    for code, info in catalog.items():
        data = page.evaluate("""([code,tilt])=>{
            const prop=v.rig.parts.find(p=>p.userData.mode===code).clone();
            prop.rotation.set(-Math.PI/2,0,tilt*Math.PI/180);
            prop.visible=true;
            const geo=prop.geometry.clone();
            geo.applyQuaternion(prop.quaternion);
            geo.computeBoundingBox();
            const center=geo.boundingBox.getCenter(prop.position).negate();
            center.z+=20;
            v.scene.add(prop);
            v.camera.position.set(17,-140,49);
            v.camera.lookAt(0,0,20);
            const width=Number(code.slice(2))*.57;
            Object.assign(v.camera,{top:width,left:-width,right:width,bottom:-width});
            v.camera.updateProjectionMatrix();
            v.renderer.shadowMap.needsUpdate=true;
            const uri=v.snapshot();
            v.scene.remove(prop);
            return uri;
        }""",[code,info['tilt']])
        im = Image.open(io.BytesIO(base64.b64decode(data.split(',')[1]))).convert('RGBA')
        im = im.crop(im.getbbox())
        im.thumbnail((384,176),Image.Resampling.LANCZOS)
        im.save(assets/(code+'.webp'),quality=96)
    page.evaluate("v.rig.frames.Figure.visible=true")
    for look in ([] if '--gear' in sys.argv else ['base','field','rest']):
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
