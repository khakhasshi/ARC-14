"""Original three-ink desert textile projected onto the ARC-14 sample.

Inks are surface partitions, not replacement mechanical parts. The printing
coordinates are local to each moving joint so the pattern follows the pose.
"""
import FreeCAD as App
import MeshPart
import Part

from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import sys
from math import sin,cos
from random import Random

V=App.Vector
ROOT=Path(__file__).resolve().parents[2]
WORK=Path(os.environ.get('ARC_WORK',ROOT/'.dcu_build'))
OUT=ROOT/'DCU'
SOURCE=ROOT/'MOLD_TW_H1'/'ARC14_H1.FCStd'

# Irregular broad lobes and narrower curved overprints. All art is drawn in
# millimetres; these are not digitized swatches from a commercial texture.
LIGHT=[
 [(-3.73,-.41),(-3.24,.03),(-2.58,.12),(-2.24,.61),(-1.77,1.16),(-.91,1.32),(-.21,1.06),(.39,1.35),(1.17,1.27),(1.6,.77),(2.24,.31),(3.5,.16),(3.86,-.23),(3.18,-.65),(2.36,-.61),(1.71,-.79),(.93,-1.35),(-.09,-1.36),(-1.02,-1.04),(-1.58,-.47),(-2.46,-.48),(-3.08,-.62)],
 [(-3.99,.44),(-3.41,.76),(-2.1,.49),(-1.44,.67),(-.72,1.37),(.07,1.70),(.79,1.41),(.92,.74),(1.66,.36),(2.66,.52),(3.65,.02),(3.86,-.43),(3.06,-.57),(2.46,-.99),(1.51,-1.1),(.71,-.75),(.12,-.61),(-.51,-.84),(-1.46,-1.59),(-2.28,-1.37),(-2.7,-.64),(-3.26,-.32)],
 [(-3.87,-.44),(-3.06,.17),(-2.34,.99),(-1.33,.89),(-.77,1.02),(.37,1.60),(1.33,1.08),(2,.89),(2.94,1.01),(3.77,.59),(3.53,.07),(2.34,-.01),(1.82,-.36),(1.43,-1.14),(.83,-1.15),(-.48,-.72),(-1.27,-.79),(-2.28,-1.6),(-3.13,-1.41),(-3.3,-.8)]]
DARK=[
 [(-2.76,.25),(-2.19,.56),(-1.21,.61),(-.68,.91),(.04,.72),(.82,.11),(1.56,.06),(2.17,-.45),(2.84,-.30),(2.46,-.82),(1.49,-.89),(.84,-.49),(.31,-.58),(-.17,-.33),(-.81,.32),(-1.53,.25),(-2.28,.13)],
 [(-2.81,-.59),(-2.45,.14),(-1.71,.28),(-1.07,.83),(-.35,.77),(.10,.26),(.85,.31),(1.23,.65),(1.81,.51),(2.31,.02),(2.82,-.17),(2.09,-.31),(1.4,.03),(.52,-.29),(-.23,-.48),(-1.01,-.2),(-1.92,-.43)],
 [(-2.54,.34),(-1.86,.47),(-1.52,.06),(-.79,-.08),(-.15,.24),(.71,1.08),(1.63,1.09),(1.86,.59),(2.60,.23),(1.37,.41),(.86,.03),(.45,-.57),(-.36,-.84),(-1.65,-.48),(-2.02,.01)]]


def contours(seed,scale):
    rand=Random(seed)
    for row in range(-3,4):
        for col in range(-3,4):
            x=col*8.45+(row%2)*4.2+rand.uniform(-.50,.50)
            z=row*3.86+rand.uniform(-.44,.44)
            ang=rand.uniform(-.45,.45)
            flip=rand.choice((-1,1))
            for ink in ('sage','earth'):
                green=ink=='sage'
                paths=LIGHT if green else DARK
                u=x if green else x+rand.uniform(.75,2.97)
                v=z if green else z+rand.uniform(.66,1.65)*flip
                angle=ang if green else ang+rand.uniform(-.64,.64)
                sx=rand.uniform(.84,1.08)*rand.choice((-1,1))
                sy=rand.uniform(.85,1.104)*flip
                result=[]
                for x0,y0 in rand.choice(paths):
                    px,py=sx*x0,sy*y0
                    result.append(((u+px*cos(angle)-py*sin(angle))*scale,
                                   (v+px*sin(angle)+py*cos(angle))*scale))
                yield ink,result


def stamp(blank,seed,offset,scale=1.0,slant=(.67,.32)):
    if len(blank.Solids)!=1:raise ValueError('Imprint needs one solid')
    blank=blank.Solids[0]
    ax,az=slant;cx,cz=offset
    bb=blank.optimalBoundingBox()
    y0,y1=bb.YMin-.75,bb.YMax+.77
    uv=[(x+ax*y-cx,z+az*y-cz) for x in (bb.XMin,bb.XMax)
        for y in (bb.YMin,bb.YMax) for z in (bb.ZMin,bb.ZMax)]
    u,v=zip(*uv)
    masks=[];tints=[]
    for tone,pts in contours(seed,scale):
        xx,zz=zip(*pts)
        if min(xx)>max(u)+.1 or max(xx)<min(u)-.1 or min(zz)>max(v)+.1 or max(zz)<min(v)-.1:continue
        curve=Part.BSplineCurve()
        curve.interpolate([V(x-ax*y0+cx,y0,z-az*y0+cz) for x,z in pts],True)
        f=Part.Face(Part.Wire([curve.toShape()]))
        mask=f.extrude(V(-ax,1,-az)*(y1-y0))
        if mask.isValid():masks.append(mask);tints.append(tone)
    _,sources=blank.generalFuse(masks)
    # Restore the exterior shell only, cancelling faces shared by two inside
    # fragments. No extruded stencil or internal cutting surface survives.
    inside=defaultdict(set)
    for tint,frags in zip(tints,sources[1:]):
        inside[tint].update(f.hashCode() for f in frags)
    faces={};copies=Counter();colors={}
    for item in sources[0]:
        key=item.hashCode()
        color='earth' if key in inside['earth'] else 'sage' if key in inside['sage'] else 'sand'
        for f in item.Faces:
            h=f.hashCode();copies[h]+=1;faces[h]=f;colors[h]=color
    outside=[f for h,f in faces.items() if copies[h]==1]
    result=Part.makeSolid(Part.makeShell(outside))
    if not result.isValid() or abs(result.Volume-blank.Volume)>.003*blank.Volume:
        raise ValueError(f'Imprint failed: {seed}, {blank.Volume:.3f} -> {result.Volume:.3f}')
    return result,[colors[f.hashCode()] for f in result.Faces]


PRINTS={
    'Torso':(173,(-2.95,3.62),.87,(.70,.32)),
    'UpperArmL':(68,(-1.1,-2.11),.68,(.70,-.22)),
    'UpperArmR':(113,(-1.1,-2.57),.68,(-.64,.31)),
    'ForearmL':(99,(.55,-2.36),.68,(-.5,.34)),
    'ForearmR':(80,(.20,-2.67),.67,(.72,.24)),
    'ThighL':(9,(.43,-2.45),.75,(.54,-.29)),
    'ThighR':(66,(-.62,-2.49),.73,(-.72,.35)),
    'ShinL':(55,(-.25,-3.38),.70,(.64,.24)),
    'ShinR':(746,(.26,-4.73),.70,(-.67,.23)),
    'Cap':(322,(.73,8.54),1.13,(.49,.64)),
}


def varnish(name,blank,style=None):
    seed,offset,scale,slant=style or PRINTS[name]
    for retry in range(12):
        try:
            q,inks=stamp(blank,seed+retry,offset,scale,slant)
            if len(set(inks))<3:continue
            mesh=MeshPart.meshFromShape(Shape=q.cleaned(),LinearDeflection=.009,AngularDeflection=.158,Relative=False,Segments=True)
            if not mesh.isSolid() or mesh.hasNonManifolds():continue
            colors=Counter()
            for ink,face in zip(inks,q.Faces):colors[ink]+=face.Area
            coverage={k:round(v/q.Area*100,1) for k,v in colors.items()}
            if coverage['earth']<(3.5 if name=='Torso' else 5.7) or coverage['sage']<10 or coverage['sand']<21:continue
            print(name,seed+retry,coverage,len(q.Faces),'faces',mesh.CountFacets,'triangles',flush=True)
            return q,inks,seed+retry
        except (ValueError,Part.OCCError,KeyError):
            continue
    raise ValueError('Cannot imprint '+name)


def save_pattern(name,blank,style=None):
    q,inks,seed=varnish(name,blank,style)
    q.exportBrep(str(WORK/(name+'.brep')))
    (WORK/(name+'.json')).write_text(json.dumps({'seed':seed,'ink':inks}))


def load_pattern(name):
    q=Part.read(str(WORK/(name+'.brep')))
    data=json.loads((WORK/(name+'.json')).read_text())
    assert len(data['ink'])==len(q.Faces) and q.isValid()
    return q,data['ink']


if __name__=='__main__':
    WORK.mkdir(exist_ok=True,parents=True)
    doc=App.openDocument(str(SOURCE))
    for name in sys.argv[1:] or [k for k in PRINTS if k!='Cap']:
        save_pattern(name,doc.getObject(name).Shape)
