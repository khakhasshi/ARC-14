"""Geometry build and machine-readable dimensional record. FreeCAD Python."""
from tool import *
import json
import hashlib
from math import atan, degrees, radians

import numpy as np
import MeshPart
from PIL import Image, ImageDraw

COLORS={'clamp':'78909F','plateA':'B1C5CF','plateB':'688A9B','support':'4C677A',
        'retainer':'97ACB6','bolt':'34424D','ring':'BBC8CD','guide':'DCE5EA',
        'bush':'9A7651','brass':'CB9763','epin':'F2BC5D','dieA':'B3C8D2',
        'dieB':'779DAF','core':'D88A43'}


def contours(shape,axis=Z,d=0):
    lines=[]
    for w in shape.slice(axis,d):
        line=w.discretize(Deflection=.007)
        if len(line)>1:
            lines.append([[round(q.x,5),round(q.y if axis==Z else q.z,5)] for q in line])
    return lines


def surface(shape):
    v,f=shape.tessellate(.010)
    return np.asarray([(p.x,p.y,p.z) for p in v],dtype=float)[np.asarray(f)]


def area_fractions(s,n):
    # Area on product faces near tangent to the proposed opening direction.
    tri=surface(moved(s,rot=axes(n)[0]))
    cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); area=np.linalg.norm(cross,axis=1)
    nz=np.abs(cross[:,2]); total=area.sum()
    return [round(float(area[nz<area*sin(radians(a))].sum()/total*100),2) for a in (.25,1)]


def footprint(shape,ppm=100):
    tri=surface(shape)[:,:,:2]
    low,high=tri.min(axis=(0,1)),tri.max(axis=(0,1))
    im=Image.new('L',tuple((np.ceil((high-low)*ppm)+3).astype(int)))
    pen=ImageDraw.Draw(im)
    for q in np.rint((tri-low)*ppm).astype(np.int32):
        pen.polygon(q.reshape(-1).tolist(),fill=1)
    raster=np.asarray(im,dtype='uint8')
    nx,ny=raster.sum(axis=0),raster.sum(axis=1)
    cen=lambda ns:float(np.dot(ns,np.arange(len(ns)))/ns.sum()/ppm)
    return [round(float(nx.sum())/ppm**2,3), round(float(low[0])+cen(nx),3),round(float(low[1])+cen(ny),3)]


def stash(key,sh,render=True):
    sh.exportBrep(str(WORK/(key+'.brep')))
    if render:
        mesh=MeshPart.meshFromShape(Shape=sh.cleaned(),LinearDeflection=.018,
                                    AngularDeflection=.205,Relative=False)
        mesh.write(str(WORK/(key+'.stl')))


def record(i):
    stash(i.code,i.shape)
    return {**{k:v for k,v in vars(i).items() if k!='shape'},
            'volume':i.shape.Volume,'rgb':COLORS.get(i.color,i.color)}


def load():
    return json.loads((WORK/'tool.json').read_text(encoding='utf-8'))


def fetch(key):
    return Part.read(str(WORK/(key+'.brep')))


def read_group(data):
    return [Item(**{k:v for k,v in obj.items() if k not in ('volume','rgb')},shape=fetch(obj['code'])) for obj in data]


def prepare():
    WORK.mkdir(exist_ok=True,parents=True)
    OUT.mkdir(exist_ok=True)
    src=original()
    b,s=products(src)
    summary={'version':REV,'source':hashlib.sha256((ROOT/'ARC14.FCStd').read_bytes()).hexdigest(),
             'base':[], 'groups':[], 'parts':[], 'relief':all_ep()}
    count={n:0 for n in QTY}
    for n,q in sorted(b.items()):
        q.check(True)
        f=next(f for f in SETS if any(site.n==n for site in f.sites))
        bb=q.optimalBoundingBox()
        stash(f'P{n:02d}',q)
        # Centred sections relate the DFM changes to the original figure axes.
        summary['parts'].append(dict(n=n,kind=KINDS[n],title=NAMES[n],qty=QTY[n],tool=f.key,
            resin=f.resin[0],color=f.color,rgb=f.rgb,vol=q.Volume,src=src[n].Volume,
            bounds=[bb.XLength,bb.YLength,bb.ZLength],risk=RISK[n],draft=area_fractions(q,n),
            section=contours(q,Y),source_section=contours(src[n],Y)))
    common=base_tool()
    summary['base']=[record(i) for i in common]
    summary['base_cut']={i.code:contours(i.shape,Y,.5) for i in common}
    log('Prepared',len(common),'base solids')
    for f in SETS:
        items,data=cassette(f,b,s)
        data.update(name=f.name,material=f.resin[0],shrink=f.resin[1],density=f.resin[2],color=f.color,
                    rgb=f.rgb,main=f.runner,branch=f.leg,records=[record(i) for i in items])
        tree=items[-1].shape
        data['cut']={i.code:contours(i.shape,Y,.5) for i in items}
        data['tree']=contours(tree,Z,.0005)
        data['slips']=[line for i in items if i.layer=='SK' for line in contours(i.shape,Z,.0005)]
        data['area'],data['cx'],data['cy']=footprint(tree)
        for row,site in zip(data['stations'],f.sites):
            count[site.n]+=1
            obj,loose,eps=station(site,f,b,s)
            row.update(xy=contours(obj,Z,.0005),projected=footprint(obj)[0])
        data['net']=sum(b[site.n].Volume for site in f.sites)
        data['resin_mass']=data['net']*data['density']/1000
        data['cold_mass']=data['feed']*(1-f.resin[1])**3*data['density']/1000
        log(f.key, len(items),'items · P/L',data['area'],'mm² · part/runner',
            round(data['resin_mass'],3),round(data['cold_mass'],3),'g')
        summary['groups'].append(data)
    assert count==QTY
    (WORK/'tool.json').write_text(json.dumps(summary,ensure_ascii=False),encoding='utf-8')


if __name__=='__main__':
    prepare()
