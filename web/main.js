// SPDX-License-Identifier: GPL-3.0-only
// ARC-14 · JIANGJINGZHE 江景哲
import { createElement, Share2, Github, Download, Orbit, Minus, Plus, Rotate3d, Scan,
  Camera, Maximize, Minimize, Shirt, RotateCcw, PersonStanding, SlidersHorizontal,
  ChevronRight, ChevronLeft, LayoutGrid, X, Dices, ArrowUpRight, Check, Pause, Hand } from 'lucide';
import { Viewer,clamp } from './viewer.js';
import catalog from '../design/gear.json';

const $ = id=>document.getElementById(id);
const icons = {Share2,Github,Download,Orbit,Minus,Plus,Rotate3d,Scan,Camera,Maximize,
  Shirt,RotateCcw,PersonStanding,SlidersHorizontal,ChevronRight,ChevronLeft,LayoutGrid,X,Dices,ArrowUpRight,Hand};
function icon(data) {
  const el = createElement(data);
  el.setAttribute('aria-hidden','true');
  return el;
}
for (const el of document.querySelectorAll('[data-icon]')) el.replaceWith(icon(icons[el.dataset.icon]));
if (matchMedia('(pointer:coarse)').matches) $('zoomHint').textContent = '双指缩放';
const looks = [
  ['base','经典素体',['#edede7','#238787','#294954']],
  ['field','沙漠迷彩',['#dec397','#96936c','#75482f']],
  ['rest','包扎休养',['#dec397','#96936c','#75482f']],
];
const names = ['站立','挥手','坐姿','迈步','平举','分解'];
const gearCodes = ['', ...Object.keys(catalog)];
let gear = '';
const groups = ['躯干','左臂','右臂','左腿','右腿'];
const arm = [['肩前摆',-70,120],['肩外展',0,90],['肘屈曲',0,90],['腕旋转',-180,180]];
const leg = [['髋前摆',-45,90],['髋外展',0,12],['膝屈曲',0,90],['踝上勾',-20,20]];
const joints = [[['转头',-120,120],['转腰',-90,90]],arm,arm,leg,leg];
const ranges = joints.flat();
const canvas = document.querySelector('canvas');
let viewer, look=1, pose=1, angles, group=0, editing=false, toastTimer, sequence=0;
let colors = [...looks[look][2]];
const status = text=>{
  $('toast').textContent = text;
  $('toast').hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(()=>$('toast').hidden=true,2200);
};
function pressed(parent,i) {
  [...$(parent).children].forEach((el,j)=>el.setAttribute('aria-pressed',String(i===j)));
}
function tile(parent,image,label,action) {
  const button = document.createElement('button');
  const img = new Image();
  img.src = `assets/${image}.webp`;
  img.alt = '';
  const span = document.createElement('span');
  span.textContent = label;
  button.append(img,span,icon(Check));
  button.onclick = action;
  $(parent).append(button);
}
looks.forEach(([key,label],i)=>tile('looks',key,label,()=>changeLook(i)));
names.forEach((name,i)=>tile('poses','pose'+(i+1),name,()=>preset(i+1)));
function picture(code) {
  if (!code) {
    const hand = icon(Hand);
    hand.classList.add('palm');
    return hand;
  }
  const img = new Image();
  img.src = `assets/${code}.webp?v=3`;
  img.alt = '';
  return img;
}
const modelName = code=>code?code.slice(0,2)+'-'+code.slice(2):'空手';
for (const code of gearCodes) {
  const btn = document.createElement('button');
  const label = document.createElement('b');
  const caption = document.createElement('small');
  const item = catalog[code];
  label.textContent = item ? item.name+item.type : '空手';
  caption.textContent = item ? modelName(code) : '卸下道具';
  btn.dataset.code = code;
  btn.append(picture(code),label,caption,icon(Check));
  btn.onclick = ()=>equip(code);
  $('gear').append(btn);
}
$('count').textContent = `${gearCodes.length-1} 款`;
function showLibrary(open,moveFocus=true) {
  $('controls').hidden = open;
  $('library').hidden = !open;
  if (!moveFocus) return;
  const focus = open ? $('gear').children[gearCodes.indexOf(gear)] : $('browse');
  focus.focus({preventScroll:true});
}
function gearInfo() {
  pressed('gear',gearCodes.indexOf(gear));
  $('current').replaceChildren(picture(gear),modelName(gear));
}
function stepGear(delta) {
  equip(gearCodes[(gearCodes.indexOf(gear)+delta+gearCodes.length)%gearCodes.length]);
}
$('previous').onclick = ()=>stepGear(-1);
$('next').onclick = ()=>stepGear(1);
$('browse').onclick = $('current').onclick = ()=>showLibrary(true);
$('done').onclick = $('close').onclick = ()=>showLibrary(false);
$('roll').onclick = ()=>{
  const options = gearCodes.filter(k=>k && k!==gear);
  equip(options[Math.floor(Math.random()*options.length)]);
};
groups.forEach((name,i)=>{
  const btn = document.createElement('button');
  btn.textContent = name;
  btn.onclick = ()=>edit(true,i);
  $('tabs').append(btn);
});

function showInfo() {
  $('index').textContent = `FIG. 0${look+1}`;
  $('name').textContent = looks[look][1];
  $('swatches').replaceChildren(...colors.map((color,i)=>{
    const swatch = document.createElement('label');
    const input = document.createElement('input');
    input.type = 'color';
    input.value = color;
    input.setAttribute('aria-label',`修改第 ${i+1} 种配色`);
    swatch.title = '点击修改颜色';
    swatch.style.background = color;
    input.oninput = ()=>{
      swatch.style.background = colors[i] = input.value;
      viewer.palette(looks[look][2],colors);
    };
    swatch.append(input);
    return swatch;
  }));
  pressed('looks',look);
  pressed('poses',pose-1);
}
function render(snap=false) {
  const seated = angles.slice(10).every((a,i)=>a===viewer.rig.poses[3][10+i]);
  if (viewer.gear!==gear) gearInfo();
  viewer.gear = gear;
  viewer.setPose(angles,Number(pose===6),seated,snap);
  pressed('poses',pose-1);
}
function poseAngles(i) {
  const a = [...viewer.rig.poses[i]];
  if (!gear || i===6) return a;
  const hold = viewer.rig.holds[gear];
  if (i===1) return [...hold];
  if (i===5) a[9] = hold[9];
  else a.splice(6,4,...hold.slice(6,10));
  if (i===3 && catalog[gear].seated) a.splice(6,4,...catalog[gear].seated);
  return a;
}
async function equip(code) {
  if (code===gear) return;
  const id = ++sequence;
  busy(true);
  try {
    if (code) await viewer.mountProps();
    if (id!==sequence) return;
    gear = code;
    if (pose) preset(pose);
    else {
      angles.splice(6,4,...poseAngles(1).slice(6,10));
      render();
    }
    if (editing) edit(true);
  } catch (err) {
    console.error(err);
    status('道具加载失败，请重试');
  } finally {
    if (id===sequence) busy(false);
  }
}
function preset(i,snap=false) {
  pose = i;
  angles = poseAngles(i);
  viewer.pan = [0,0];
  viewer.zoom = 1;
  render(snap);
}
function edit(flag,i=group) {
  editing = flag;
  $('manual').hidden = !flag;
  $('presets').hidden = flag;
  $('adjust').replaceChildren(icon(flag?PersonStanding:SlidersHorizontal),flag?'动作预设':'关节微调',icon(ChevronRight));
  if (!flag) return;
  if (pose===6) preset(1);
  group = i;
  pressed('tabs',i);
  $('sliders').replaceChildren(...joints[i].map(([name,min,max],j)=>{
    const idx = (i===0 ? 0 : 2+(i-1)*4)+j;
    const row = document.createElement('label');
    const input = document.createElement('input');
    const value = document.createElement('output');
    Object.assign(input,{type:'range',min,max,value:angles[idx]});
    input.setAttribute('aria-label',name);
    value.textContent = angles[idx]+'°';
    input.oninput = ()=>{
      pose = 0;
      angles[idx] = input.valueAsNumber;
      value.textContent = angles[idx]+'°';
      render(true);
    };
    row.append(name,input,value);
    return row;
  }));
}
function pick(frame) {
  if (!$('library').hidden) showLibrary(false);
  if (document.body.classList.contains('expanded')) expand();
  const side = frame.endsWith('R')?1:0;
  const index = /^(Shoulder|Elbow|Wrist)/.test(frame)?1+side:/^(Knee|Hip|Ankle)/.test(frame)?3+side:0;
  edit(true,index);
  if (innerWidth<=800) $('manual').scrollIntoView({block:'nearest',behavior:'smooth'});
}
function spin(on) {
  viewer.spin = on;
  viewer.invalidate();
  $('spin').setAttribute('aria-pressed',String(on));
  $('spin').replaceChildren(icon(on?Pause:Rotate3d));
  $('spin').title = on?'暂停旋转':'自动旋转';
}
function expand() {
  const full = document.body.classList.toggle('expanded');
  $('expand').replaceChildren(icon(full?Minimize:Maximize));
  $('expand').title = full?'退出放大':'放大工作区';
  $('expand').setAttribute('aria-label',$('expand').title);
  viewer.resize();
}
window.addEventListener('keydown',e=>{
  if (e.key==='Escape' && document.body.classList.contains('expanded')) expand();
  else if (e.key==='Escape' && !$('library').hidden) showLibrary(false);
});
$('adjust').onclick = ()=>edit(!editing);
$('zero').onclick = ()=>{
  for (const input of $('sliders').querySelectorAll('input')) {
    input.value = 0;
    input.oninput();
  }
};
$('shuffle').onclick = ()=>{
  const random = (a,b)=>Math.round(a+Math.random()*(b-a));
  const hand = ()=>[random(-45,100),random(8,84),random(0,90),random(-85,85)];
  const foot = ()=>[random(-22,42),random(0,12),random(0,42),random(-12,12)];
  angles = [random(-50,50),random(-24,24),...hand(),...hand(),...foot(),...foot()];
  if (gear) angles.splice(6,4,...viewer.rig.holds[gear].slice(6,10));
  pose = 0;
  viewer.pan = [0,0];
  viewer.zoom = 1;
  render();
  if (editing) edit(true);
};
$('home').onclick = ()=>{spin(false); viewer.home();};
$('spin').onclick = ()=>spin(!viewer.spin);
$('plus').onclick = ()=>viewer.magnify(1.2);
$('minus').onclick = ()=>viewer.magnify(1/1.2);
$('expand').onclick = expand;
$('reset').onclick = ()=>{
  spin(false);
  viewer.home();
  edit(false,0);
  group = 0;
  gear = '';
  colors = [...looks[look][2]];
  viewer.palette(looks[look][2],colors);
  showInfo();
  preset(look===2?3:1);
  history.replaceState(null,'',location.pathname);
};
$('photo').onclick = ()=>{
  const link = document.createElement('a');
  link.href = viewer.snapshot();
  link.download = `ARC-14-${looks[look][0]}-${pose||'custom'}${gear?'-'+gear:''}.png`;
  link.click();
};
$('share').onclick = async()=>{
  const url = new URL(location.href);
  const state = [look,pose,...angles,viewer.yaw,viewer.pitch,viewer.zoom,...viewer.pan];
  url.hash = state.map(x=>+x.toFixed(3)).join(',')+'~'+colors.map(c=>c.slice(1)).join('')+(gear?'~'+gear:'');
  try {
    await navigator.clipboard.writeText(url.href);
    status('已复制链接，打开即可还原造型、道具和姿势');
  } catch {
    prompt('复制下方链接分享当前姿势',url.href);
  }
};
function restore() {
  const [state,palette,code] = location.hash.slice(1).split('~');
  if (state==='arsenal') return changeLook(1,null,null,'SL16').then(()=>{
    if (location.hash==='#arsenal' && $('loading').hidden) showLibrary(true,false);
  });
  if (!$('library').hidden) showLibrary(false);
  if (gearCodes.includes(state)) return changeLook(1,null,null,state);
  const v = state.split(',').map(Number);
  if (v.length!==25 || !v.every(Number.isFinite) || !looks[v[0]] ||
      !Number.isInteger(v[1]) || v[1]<0 || v[1]>6) return changeLook(1,null,null,'');
  changeLook(v[0],v,palette,gearCodes.includes(code)?code:'');
}
function busy(on) {
  for (const b of document.querySelectorAll('button:not(#retry)')) b.disabled = on;
  $('loading').hidden = !on;
  canvas.inert = on;
}
function failure(text) {
  busy(true);
  const retry = document.createElement('button');
  retry.id = 'retry';
  retry.textContent = '重新载入';
  retry.onclick = ()=>location.reload();
  $('loading').replaceChildren(text,retry);
}
async function changeLook(index,state,palette,code=gear) {
  const id = ++sequence;
  busy(true);
  try {
    if (!await viewer.show(looks[index][0]) || id!==sequence) return;
    if (code) await viewer.mountProps();
    if (id!==sequence) return;
    gear = code;
    look = index;
    colors = /^[a-f0-9]{18}$/i.test(palette) ? palette.match(/.{6}/g).map(hex=>'#'+hex) : [...looks[look][2]];
    viewer.palette(looks[look][2],colors);
    edit(false);
    group = 0;
    spin(false);
    viewer.home();
    if (state) {
      pose = state[1];
      angles = pose ? poseAngles(pose) : ranges.map(([,min,max],j)=>clamp(state[2+j],min,max));
      viewer.yaw = state[20]%360;
      viewer.pitch = clamp(state[21],-86,86);
      viewer.zoom = clamp(state[22],.52,3.8);
      viewer.pan = state.slice(23).map(x=>clamp(x,-4,4));
      render(true);
    } else preset(index===2?3:1,true);
    showInfo();
    busy(false);
    document.body.dataset.ready = 'true';
  } catch (err) {
    console.error(err);
    failure('模型加载失败，请检查网络或更新浏览器。');
  }
}
showInfo();
gearInfo();
try {
  viewer = new Viewer(canvas,pick,()=>{if(viewer.spin) spin(false);});
  window.addEventListener('hashchange',restore);
  restore();
} catch (err) {
  console.error(err);
  failure('请使用支持 WebGL 2 的浏览器并开启硬件加速。');
}
