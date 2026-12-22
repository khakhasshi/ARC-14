"""ARC-14 TW/P0. Injection-study revision, at room-temperature part size.

This module operates on the figure only. Never scale the assembly, its pitch,
or the mould base to apply shrinkage: each site has its own local datum.
"""
import FreeCAD as App
import Part

import os
import sys
from dataclasses import dataclass
from math import sin,tan
from edition import ROOT, OUT, WORK, REV, DIRECT, TOOL_NAME, BODY_NAME, SEAT, WIDTH, POST_H
sys.path.insert(0, str(ROOT/'design'))
import arc_parts as p
import arc_document as rig
from arc_parts import V, O, X, Y, Z, box, cyl, cone, join, minus, fillet, horizontal

R, P = App.Rotation, App.Placement
ABS = ('ABS', .005, 1.04)
POM = ('POM', .020, 1.41)
IDENT = R()
FRONT = R(X,-90)                      # (product X,Z,-Y) -> tool X,Y,Z
SIDE = R(Z,X,Y,'XYZ')                 # (product Y,Z,X) -> tool X,Y,Z
AXLE = R(Z,90)*FRONT


@dataclass(frozen=True)
class Site:
    n: int
    x: float
    y: float


def pair(n, x, y=0):
    return (Site(n,-x,y),Site(n,x,y))


@dataclass(frozen=True)
class Set:
    key: str
    name: str
    resin: tuple
    color: str
    rgb: str
    sites: tuple
    runner: float                     # main runner diameter
    leg: float                        # branch diameter


CARRIER_PATTERN = (
    Set('M01','頭部與胸腔',ABS,'暖白','F2EADC',(Site(1,-14,0),Site(2,15,0)),3.0,2.70),
    Set('M02','上臂、大腿與腳掌',POM,'暖白','F2EADC',pair(4,14,23)+pair(7,14)+pair(9,14,-23),2.70,2.05),
    Set('M03','前臂與小腿',POM,'湖綠','288F90',pair(8,13,23)+pair(5,13,-23),2.45,1.85),
    Set('M04','骨盆',POM,'深藍','314E61',(Site(3,11,0),),2.6,2.18),
    Set('M05','手夾',POM,'深藍','314E61',pair(6,8.0),2.2,1.70),
    Set('M06','肘、膝、踝銷',POM,'橙黃','F09A38',pair(10,8,23)+pair(11,8)+pair(12,8,-23),2.15,1.58),
)
SETS = CARRIER_PATTERN
if DIRECT:
    import direct_head
    # Retain the P0 base drilling and the right torso station, delete the
    # head cavity, branch, vent and two dedicated ejectors from the cassette.
    SETS = (Set('M01','直裝胸腔',ABS,'暖白','F2EADC',(Site(2,15,0),),3.0,2.70),*CARRIER_PATTERN[1:])

NAMES = ['','頭殼','胸腔','骨盆','上臂','前臂','手夾','大腿','小腿','腳掌','肘銷','膝銷','踝銷']
KINDS = {int(v[0]):k for k,v in rig.NAMES.items() if not DIRECT or k!='Head'}
QTY = {n:(1 if n<=3 else 2) for n in KINDS}
PIN_W = {10:p.ARM_WIDTH,11:p.THIGH_WIDTH,12:p.SHIN_WIDTH}
RISK = {1:'頸孔直芯；環槽鋼薄，試縮痕',2:'腰孔活芯；背面三窗減肉',3:'腰柱分叉，球面禁毛邊',
        4:'球芯連肘孔銷；離模後彈脫',5:'腕孔直芯；肘孔主向靠破',6:'手夾孔主向；喉口試疲勞',
        7:'球芯連膝孔銷；窄槽鋼強度',8:'膝踝雙梢連座；量同軸度',9:'底孔活芯；踝孔主向靠破',
        10:'平銷帽；分叉鋼薄',11:'平銷帽；分叉鋼薄',12:'平銷帽；分叉鋼薄'}
if DIRECT:
    RISK[2]='原版頭直裝；彈性柱跨寬與轉動保持力待試'


def single(s):
    if s.isNull() or len(s.Solids)!=1 or not s.isValid() or s.Volume<=0:
        raise ValueError('Expected a valid connected solid: '+str(s.BoundBox))
    return s.Solids[0]


def moved(s, xyz=(0,0,0), rot=None, factor=1):
    result = s.copy()
    if factor!=1:
        result.scale(factor,O)
    result.Placement = P(V(*xyz), rot or IDENT)*result.Placement
    return result


def original():
    doc = App.openDocument(str(ROOT/'ARC14.FCStd'))
    doc.Pose.姿势 = 1
    doc.recompute()
    solids = {n:single(doc.getObject(k+('L' if n>=4 else '')).Shape.copy()) for n,k in KINDS.items()}
    App.closeDocument(doc.Name)
    return solids


def post(spec,z):
    # Split peg on a shallow friction land instead of a closed internal groove.
    r,_,h,w = spec
    return p.split_post((r,p.TURN_PLAY,h,w),z)


def blind_core(spec,z,tail):
    r,_,h,_ = spec
    r += p.TURN_PLAY
    shank = cyl(r+.15,tail+.04,(0,0,z-tail))
    lead = cone(r+.15,r+.012,.15,(0,0,z))
    tip = cone(r+.012,r,h+.08,(0,0,z+.15))
    return join(shank,lead,tip)


def head():
    h = p.CROWN - p.NECK
    sections = [p.outline(11.04,9.70,0,3.71),p.outline(12.06,10.54,4.35,4.02),
                p.outline(11.43,9.97,h,3.86)]
    block = Part.makeLoft(sections,True,True)
    block = fillet(block,1.24,lambda e: horizontal(e) and abs(e.CenterOfMass.z-4.35)>2)
    boss = fillet(cyl(2.4,2.05,(0,0,h-.25)),.11,p.planar_end('Z',h+p.STUD_H))
    hole = cyl(1.6,4.4,(0,0,h-2.25))
    # Withdrawable annular coring from the underside. Keep a centre sleeve.
    annulus = cone(4.41,4.265,6.66,(0,0,-.22)).cut(cone(3.315,3.458,6.88,(0,0,-.25)))
    annulus = fillet(annulus,.16,p.planar_end('Z',6.44))
    return minus(join(block,boss),annulus,blind_core(p.NECK_POST,0,1),hole)


def rear_window(x,z,w,h,depth):
    wires = []
    for ofs,d in [(0,depth),(.23,4.7)]:
        wire = p.outline(w+ofs,h+ofs,-d,.37+ofs/2,z)
        wire.rotate(O,X,90)
        wire.translate(V(x,0,0))
        wires.append(wire)
    cut = Part.makeLoft(wires,True,True)
    return fillet(cut,.18,p.planar_end('Y',depth))


def drafted_chest():
    # Build sections normal to draw. A longitudinal side made by simply
    # duplicating the printed loft is tangent to travel at the waist fillets.
    section=[(5.22,0),(5.49,2.52),(6.37,6.21),(6.18,7.48),(5.08,8.79)]
    profile=section+[(-x,z) for x,z in reversed(section)]
    def loop(y):
        k=abs(y)*.0058
        points=[V(x*(1-k),y,4.4+(z-4.4)*(1-k)) for x,z in profile]
        corners=[]
        for i,pt in enumerate(points):
            a=(points[i-1]-pt).normalize()
            b=(points[(i+1)%len(points)]-pt).normalize()
            radius=1.37*(1-k)
            angle=a.getAngle(b)/2
            dt=radius/tan(angle)
            middle=pt+(a+b).normalize()*(radius/sin(angle)-radius)
            corners.append((pt+a*dt,middle,pt+b*dt))
        edges=[]
        for i,corner in enumerate(corners):
            edges.extend([Part.makeLine(corners[i-1][-1],corner[0]),Part.Arc(*corner).toShape()])
        return Part.Wire(edges)
    sh=Part.makeLoft([loop(v) for v in (-3.86,0,3.86)],True,True)
    return fillet(sh,1.06,lambda e: e.BoundBox.YLength<1.e-5 and abs(e.CenterOfMass.y)>3)


def torso(span=WIDTH):
    sh, ht = p.SHOULDER-p.WAIST, p.NECK-p.WAIST
    b = drafted_chest()
    if DIRECT:
        neck = direct_head.mounting(span)
    else:
        neck = join(fillet(cyl(3.05,.88,(0,0,ht-.96)),.13,horizontal),post(p.NECK_POST,ht))
    bar = cyl(p.ARM_STEM,p.SHOULDER_X*2,(-p.SHOULDER_X,0,sh),X)
    b = join(b,neck,bar,*[p.sphere(p.ARM_BALL,(s*p.SHOULDER_X,0,sh)) for s in (-1,1)])
    b = minus(b,rear_window(-3.67,3.97,1.48,5.21,-1.03),
              rear_window(3.67,3.97,1.48,5.21,-1.03),rear_window(0,6.32,4.27,2.04,-1.52))
    tool = join(blind_core(p.BELT_POST,0,4.4),tile_y(-9.0,-3.31,6.5))
    return minus(b,tool),tool


def tile_y(y0,y1,w):
    # In product space the long dimension is Z; the side core lifts with the shot.
    return box(-w/2,-3.0,y0,w,6.0,y1-y0)


def fork(n):
    arm = n==4
    gap = (p.ELBOW-p.SHOULDER) if arm else (p.KNEE-p.HIP)
    shape = p.fork_blank(-gap,2.81,1.96,p.ARM_WIDTH,.79) if arm else p.fork_blank(-gap,3.02,2.25,p.THIGH_WIDTH,1.07)
    if not arm:
        shape = minus(shape,p.across_y([(-5,-5),(-3.37,-5),(-1.75,4),(-5,4)],10))
    shape = minus(shape,p.yoke_slot(1.265 if arm else 1.44,gap+(2.025 if arm else 2.24)))
    ball,throat = (p.ARM_BALL,p.ARM_THROAT) if arm else (p.HIP_BALL,p.HIP_THROAT)
    r = p.ARM_STEM+.14 if arm else .25
    xc = 0 if arm else .02
    tool = join(box(-11,-3,-8.15,5.8,6,11.8),
                cyl(.83,10.4,(-6,0,gap),X),p.sphere(ball+p.BALL_PLAY),
                cyl(throat,6,(-6,0,0),X),box(-5.61,-r,0,5.61+xc,2*r,3.45),
                cyl(r,3.45,(xc,0,0)))
    return minus(shape,tool),tool


def products(src):
    b,s = {},{}
    if not DIRECT:
        b[1] = head()
    b[2],s[2] = torso()
    b[3] = p.pelvis((p.BELT_POST[0],p.TURN_PLAY,*p.BELT_POST[2:]))
    b[6] = minus(p.hand((p.WRIST_POST[0],p.TURN_PLAY,*p.WRIST_POST[2:])),cyl(1.60,6,(0,-3,p.GRIP_Z),Y))
    for no in [4,7]:
        b[no],s[no] = fork(no)
    wrist = p.WRIST-p.ELBOW
    cuff = p.slab(4.62,4.20,wrist,-2.37,1.50,.36)
    s[5] = join(blind_core(p.WRIST_POST,wrist,3.15),tile_y(wrist-8.2,wrist-2.65,5.5))
    b[5] = minus(join(cuff,p.knuckle(2.30,1.80,2.75,3.20)),cyl(.83,8,(-4,0,0),X),s[5])
    b[8] = src[8].copy()
    s[8] = join(box(-10.70,-3,-7.5,5.6,6,9.6),cyl(.83,10.4,(-6,0,0),X),
                cyl(.83,10.4,(-6,0,p.ANKLE-p.KNEE),X))
    base = -p.ANKLE
    s[9] = join(tile_y(base-9.2,base-3,6.6),cyl(2.615,3.5,(0,0,base-3.5)),
                cone(2.615,2.43,.185,(0,0,base)),cyl(2.43,1.98,(0,0,base)))
    b[9] = src[9].copy()
    for no,w in PIN_W.items():
        # Flat outboard head: the printed pin's small end recess locks the split.
        b[no] = join(src[no],cyl(.68,.20,(w/2+.295,0,0),X))
    return {n:single(obj) for n,obj in b.items()}, {n:single(obj) for n,obj in s.items()}


# Rotation to tool axes, drop of PL, gate centre in the projected product,
# gate width x thickness, ejector contact positions (tool XY before site offset).
# The last ejector of a loose-core station bears directly on the loose block.
def axes(n):
    if n in PIN_W:
        return (AXLE,0,PIN_W[n]/2+.22,.24,.25,[(0,.85,.72)])
    return {
        1:(IDENT,4.35,0,1.43,.91,[(-4.94,0,.8),(4.94,0,.8)]),
        2:(FRONT,0,2.2,1.45,.94,[(2.52,3.85,.72),(-2.52,3.85,.72),(0,-5.02,2.15)]),
        3:(FRONT,0,19.36,.65,.55,[(0,15.32,1.18)]),
        4:(FRONT,0,-2.60,.82,.53,[(0,-2.70,.88),(-8.1,-2.42,2.25)]),
        5:(SIDE,0,-3.8,.65,.43,[(0,-1.81,.90),(0,-10.15,2.14)]),
        6:(FRONT,0,-1.10,.48,.34,[(0,-1.012,.68)]),
        7:(FRONT,0,-2.58,.87,.55,[(0,-2.69,.86),(-8.1,-2.42,2.25)]),
        8:(FRONT,0,-3.26,.73,.47,[(0,-2.18,1.05),(-8.0,-2.66,2.25)]),
        9:(SIDE,0,-3.26,.82,.52,[(-3.31,-3.28,1.18),(0,-10.52,2.28)]),
    }[n]


def station(site,family,parts,slips):
    n,x,y = site.n,site.x,site.y
    rot,pl,g,w,h,contacts = axes(n)
    scale = 1/(1-family.resin[1])
    # Turn mirrored stations about tool Y; the plug is always outboard.
    sign = -1 if x>0 and n not in (1,2,3) else 1
    if sign<0:
        rot=R(Y,180)*rot
    pos=(x,y-g*scale,-pl*scale)
    eject=[(x+sign*a*scale, y+(b-g)*scale,d) for a,b,d in contacts]
    return (moved(parts[n],pos,rot,scale),
            moved(slips[n],pos,rot,scale) if n in slips else None,eject)
