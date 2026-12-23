// SPDX-License-Identifier: GPL-3.0-only
// ARC-14 · JIANGJINGZHE 江景哲
import * as T from 'three';
import catalog from '../design/gear.json';

const rad = Math.PI / 180;
export const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const mix = T.MathUtils.lerp;
const material = new T.MeshStandardMaterial({vertexColors:true, roughness:.43, metalness:.035});
const cache = new Map();
function asset(key) {
  if (!cache.has(key)) cache.set(key,load(key).catch(e=>{cache.delete(key);throw e;}));
  return cache.get(key);
}

async function load(name) {
  const response = await fetch(`assets/${name}.bin${name==='gear'?'?v=3':''}`);
  if (!response.ok) throw Error(`HTTP ${response.status}`);
  const raw = await response.arrayBuffer();
  const buffer = new Uint8Array(raw)[0] === 31
    ? await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
    : raw;
  const length = new DataView(buffer).getUint32(0,true);
  const meta = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,4,length)));
  let offset = 4 + length;
  const read = (type, count) => {
    const stream = new type(buffer,offset,count);
    offset += stream.byteLength;
    return stream;
  };
  const frames = {};
  for (const [key,[parent,p,q]] of Object.entries(meta.frames)) {
    const node = frames[key] = new T.Group();
    node.name = key;
    node.userData = {p:new T.Vector3(...p),q:new T.Vector3(...q)};
    if (parent) frames[parent].add(node);
  }
  const linear = Float32Array.from({length:256}, (_,v) => T.ColorManagement.colorSpaceToWorking(
    new T.Color(v/255,0,0),T.SRGBColorSpace).r);
  const parts = meta.parts.map(([id,frame,mode,n,m]) => {
    const geo = new T.BufferGeometry();
    geo.setAttribute('position',new T.BufferAttribute(Float32Array.from(read(Int16Array,3*n),x=>x/1024),3));
    geo.setAttribute('normal',new T.BufferAttribute(read(Int8Array,3*n),3,true));
    const rgb = read(Uint8Array,3*n);
    geo.setAttribute('color',new T.BufferAttribute(Float32Array.from(rgb,x=>linear[x]),3));
    geo.setIndex(new T.BufferAttribute(read(Uint16Array,m),1));
    geo.computeBoundingBox();
    const mesh = new T.Mesh(geo,material);
    mesh.name = id;
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.userData = {mode, rgb, shift:/Pin[LR]$/.test(id) ? (id.endsWith('L') ? 8 : -8) : 0};
    frames[frame].add(mesh);
    return mesh;
  });
  if (offset !== buffer.byteLength) throw Error('模型数据异常');
  return {frames,parts,poses:meta.poses};
}

// Local axes and rotation order match design/arc_document.py. Z is up.
function articulate(rig, a, explode, look, seat, gear) {
  const {frames,parts} = rig;
  for (const frame of Object.values(frames)) {
    frame.position.lerpVectors(frame.userData.p,frame.userData.q,explode);
  }
  frames.NeckPivot.rotation.z = a[0]*rad;
  frames.WaistPivot.rotation.z = a[1]*rad;
  for (const [i,s] of ['L','R'].entries()) {
    const sign = i ? 1 : -1, j = 2+i*4, k = 10+i*4;
    frames['Shoulder'+s].rotation.set(-a[j]*rad,sign*a[j+1]*rad,0);
    frames['Elbow'+s].rotation.x = -a[j+2]*rad;
    frames['Wrist'+s].rotation.z = a[j+3]*rad;
    frames['Hip'+s].rotation.set(-a[k]*rad,sign*a[k+1]*rad,0);
    frames['Knee'+s].rotation.x = a[k+2]*rad;
    frames['Ankle'+s].rotation.x = -a[k+3]*rad;
  }
  for (const mesh of parts) {
    const {mode,shift} = mesh.userData;
    mesh.visible = mode==='all' || mode===look || (mode==='seat' && seat) || mode===gear;
    mesh.position.x = shift*explode;
    if (mode===gear) {
      // Stand the loose prop beside the parts, clear of the detached pins.
      mesh.position.x = -19*explode;
      mesh.rotation.set(0,-Math.PI/2*explode,catalog[mode].tilt*rad*explode);
    }
  }
  frames.Figure.updateMatrixWorld(true);
}

function shadow(width,depth,opacity) {
  const c = document.createElement('canvas');
  c.width = c.height = 128;
  const ctx = c.getContext('2d');
  const grad = ctx.createRadialGradient(64,64,2,64,64,63);
  grad.addColorStop(0,'#37250f');
  grad.addColorStop(.45,'#37250f88');
  grad.addColorStop(1,'#37250f00');
  ctx.fillStyle = grad;
  ctx.fillRect(0,0,128,128);
  const texture = new T.CanvasTexture(c);
  texture.colorSpace = T.SRGBColorSpace;
  return new T.Mesh(new T.PlaneGeometry(width,depth),new T.MeshBasicMaterial({
    map:texture,transparent:true,opacity,depthWrite:false
  }));
}

export class Viewer {
  constructor(canvas,onPick,onMove) {
    this.canvas = canvas;
    this.renderer = new T.WebGLRenderer({canvas,alpha:true,antialias:true});
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = T.PCFSoftShadowMap;
    this.renderer.shadowMap.autoUpdate = false;
    this.scene = new T.Scene();
    this.camera = new T.OrthographicCamera(-1,1,1,-1,.5,500);
    this.camera.up.set(0,0,1);
    const sky = new T.HemisphereLight(0xfffaf4,0xeee1d4,1.64);
    sky.position.set(0,0,1);
    const key = new T.DirectionalLight(0xfff3e3,2.24);
    key.position.set(-35,-52,89);
    key.target.position.set(0,0,20);
    key.castShadow = true;
    Object.assign(key.shadow.camera,{left:-40,right:40,top:40,bottom:-40,near:5,far:170});
    key.shadow.mapSize.set(1536,1536);
    key.shadow.normalBias = .045;
    key.shadow.bias = -.00015;
    const rim = new T.DirectionalLight(0xfff7e8,2.65);
    rim.position.set(18,26,36);
    const fill = new T.DirectionalLight(0xe3edff,1.05);
    fill.position.set(42,-25,19);
    this.shadows = [shadow(38,23,.21),shadow(13,14,.48),shadow(13,14,.48)];
    this.scene.add(sky,key,key.target,rim,fill,...this.shadows);
    this.home();
    this.bindPointers(onPick,onMove);
    new ResizeObserver(()=>this.resize()).observe(canvas);
    this.resize();
  }

  async show(look) {
    const key = look==='base' ? 'base' : 'dcu';
    this.request = look;
    const rig = await asset(key);
    if (this.request!==look) return false;
    if (this.rig) this.scene.remove(this.rig.frames.Figure);
    this.look = look;
    this.rig = rig;
    this.scene.add(rig.frames.Figure);
    return true;
  }

  async mountProps() {
    const rig = this.rig;
    if (rig.holds) return;
    const props = await asset('gear');
    if (rig.holds) return;
    rig.holds = props.poses;
    for (const source of props.parts) {
      const mesh = new T.Mesh(source.geometry,material);
      mesh.name = source.name;
      mesh.userData = source.userData;
      mesh.castShadow = mesh.receiveShadow = true;
      mesh.visible = false;
      rig.frames.WristR.add(mesh);
      rig.parts.push(mesh);
    }
  }

  palette(original,colors) {
    const replacements = new Map(original.map((hex,i)=>[parseInt(hex.slice(1),16),new T.Color(colors[i])]));
    for (const mesh of this.rig.parts) {
      const rgb = mesh.userData.rgb;
      const attr = mesh.geometry.attributes.color;
      for (let i=0; i<rgb.length; i+=3) {
        const key = (rgb[i]<<16)+(rgb[i+1]<<8)+rgb[i+2];
        const col = replacements.get(key);
        if (col) col.toArray(attr.array,i);
      }
      attr.needsUpdate = true;
    }
    this.invalidate();
  }

  home() {
    this.yaw = -25;
    this.pitch = 11;
    this.zoom = 1;
    this.pan = [0,0];
    this.invalidate();
  }

  resize() {
    const w = this.canvas.clientWidth, h = this.canvas.clientHeight;
    if (!(w*h)) return;
    this.renderer.setPixelRatio(Math.min(devicePixelRatio,2));
    this.renderer.setSize(w,h,false);
    this.aspect = w/h;
    this.invalidate();
  }

  setPose(angles,explode,seat,snap=false) {
    this.from = this.current || [...angles,explode];
    this.to = [...angles,explode];
    this.seat = seat;
    this.start = performance.now();
    this.duration = (snap || matchMedia('(prefers-reduced-motion: reduce)').matches) ? 0 : 480;
    this.dirty = true;
    this.invalidate();
  }

  updateBody() {
    const {rig,current} = this;
    const explode = current[18];
    articulate(rig,current,explode,this.look,this.seat,this.gear);
    const box = new T.Box3(), temp = new T.Box3();
    const feet = [];
    for (const part of rig.parts) {
      if (!part.visible) continue;
      temp.copy(part.geometry.boundingBox).applyMatrix4(part.matrixWorld);
      box.union(temp);
      if (/^Foot[LR]$/.test(part.name)) {
        const foot = temp.clone();
        const p = part.geometry.attributes.position.array;
        const m = part.matrixWorld.elements;
        foot.min.z = Infinity;
        for (let i=0; i<p.length; i+=3) {
          foot.min.z = Math.min(foot.min.z,m[2]*p[i]+m[6]*p[i+1]+m[10]*p[i+2]+m[14]);
        }
        feet.push(foot);
      }
    }
    const width = box.max.x-box.min.x;
    this.center = new T.Vector3(this.gear?(box.max.x+box.min.x)*.3:0,
      (box.max.y+box.min.y)*.26,(box.max.z+box.min.z)*.5);
    this.height = Math.max(39,box.max.z-box.min.z);
    this.width = Math.max(width,box.max.y-box.min.y);
    const floor = Math.min(...feet.map(b=>b.min.z));
    this.shadows[0].position.set(0,0,floor-.08);
    this.shadows[0].material.opacity = .22*(1-explode);
    feet.forEach((foot,i)=>{
      const s = this.shadows[i+1];
      foot.getCenter(s.position);
      s.position.z = floor-.06;
      s.material.opacity = .48*Math.exp((floor-foot.min.z)*.45)*(1-explode);
    });
    this.renderer.shadowMap.needsUpdate = true;
  }

  invalidate() {
    if (!this.pending) this.pending = requestAnimationFrame(t=>this.draw(t));
  }

  draw(time) {
    this.pending = null;
    if (!this.rig || !this.to) return;
    if (this.dirty) {
      const t = this.duration ? clamp((time-this.start)/this.duration,0,1) : 1;
      this.current = this.to.map((v,i)=>mix(this.from[i],v,t*t*(3-2*t)));
      this.updateBody();
      this.dirty = t<1;
    }
    if (this.spin) this.yaw = (this.yaw+Math.min(45,time-(this.last||time))*.032)%360;
    this.last = time;
    const camera = this.camera;
    const half = Math.max(this.height*.607,this.width*.63/this.aspect)/this.zoom;
    const pitch = this.pitch*rad, yaw = this.yaw*rad;
    const target = this.center.clone();
    target.z -= this.height*.012;
    camera.position.set(Math.sin(yaw)*Math.cos(pitch),-Math.cos(yaw)*Math.cos(pitch),Math.sin(pitch));
    camera.position.multiplyScalar(155).add(target);
    camera.lookAt(target);
    const dx = this.pan[0]*half*2, dy = this.pan[1]*half*2;
    camera.left = -half*this.aspect+dx;
    camera.right = half*this.aspect+dx;
    camera.top = half+dy;
    camera.bottom = -half+dy;
    camera.updateProjectionMatrix();
    this.renderer.render(this.scene,camera);
    if (this.spin || this.dirty) this.invalidate();
  }

  magnify(factor) {
    const next = clamp(this.zoom*factor,.52,3.8);
    this.pan = this.pan.map(x=>x*next/this.zoom);
    this.zoom = next;
    this.invalidate();
  }

  bindPointers(onPick,onMove) {
    const el = this.canvas, points = new Map();
    let start, dragged;
    const distance = ([a,b])=>Math.hypot(a.x-b.x,a.y-b.y);
    const point = e=>({x:e.clientX,y:e.clientY});
    el.onpointerdown = e=>{
      el.setPointerCapture(e.pointerId);
      points.set(e.pointerId,point(e));
      start = point(e);
      dragged = points.size>1;
    };
    el.onpointermove = e=>{
      const prev = points.get(e.pointerId);
      if (!prev) return;
      const next = point(e), dx = next.x-prev.x, dy = next.y-prev.y;
      const before = [...points.values()];
      points.set(e.pointerId,next);
      if (!dragged && distance([next,start])<4) return;
      dragged = true;
      onMove();
      if (before.length===2) this.magnify(distance([...points.values()])/Math.max(distance(before),1));
      if (before.length>1 || e.shiftKey || e.buttons===2) {
        this.pan[0] -= dx/el.clientHeight/before.length;
        this.pan[1] += dy/el.clientHeight/before.length;
      } else {
        this.yaw = (this.yaw-dx*.55)%360;
        this.pitch = clamp(this.pitch+dy*.46,-86,86);
      }
      this.invalidate();
    };
    el.onpointercancel = e=>points.delete(e.pointerId);
    el.onpointerup = e=>{
      points.delete(e.pointerId);
      if (dragged || !this.rig) return;
      const rect = el.getBoundingClientRect();
      const ray = new T.Raycaster();
      ray.setFromCamera({x:(e.clientX-rect.left)/rect.width*2-1,y:1-(e.clientY-rect.top)/rect.height*2},this.camera);
      const hit = ray.intersectObjects(this.rig.parts.filter(o=>o.visible && o.userData.mode!=='seat'),false)[0];
      if (hit) onPick(hit.object.parent.name);
    };
    el.oncontextmenu = e=>e.preventDefault();
    el.addEventListener('wheel', e=>{
      e.preventDefault();
      this.magnify(Math.exp(-clamp(e.deltaY,-150,150)*.0018));
    },{passive:false});
    el.onkeydown = e=>{
      if (!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','+','-','Home'].includes(e.key)) return;
      e.preventDefault();
      onMove();
      if (e.key==='Home') this.home();
      else if (e.key==='+' || e.key==='-') this.magnify(e.key==='+'?1.2:1/1.2);
      else {
        this.yaw += ({ArrowLeft:-10,ArrowRight:10})[e.key]||0;
        this.pitch = clamp(this.pitch+(({ArrowUp:8,ArrowDown:-8})[e.key]||0),-86,86);
      }
      this.invalidate();
    };
  }

  snapshot() {
    this.renderer.render(this.scene,this.camera);
    return this.canvas.toDataURL('image/png');
  }
}
