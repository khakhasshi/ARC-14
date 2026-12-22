"""Metal and feed geometry for a Taiwanese series-1515 pilot family tool.

World origin: sprue centre at the parting plane; +Z fixed/cavity side.
All dimensions mm. Fastener threads are represented by nominal envelopes.
"""
from products import *
from math import hypot,cos,sin,pi
from dataclasses import dataclass
from edition import ejector_id

# CM, large-gate A1515, A40/B40/C60. The insert package is project-specific.
W,H,D = 84,86,17
GP = [(-57,-57),(-57,57),(57,57),(57,-55)]
RP = [(x,y) for x in (-28,28) for y in (-57,57)]
TIE = [(x,y) for x in (-60,60) for y in (-28,28)]
E_BOLT = [(x,y) for x in (-36,36) for y in (-68,68)]
HOLD = [(x,y) for x in (-35,35) for y in (-35,35)]
DOWEL = [(-35,4),(35,-5)]
WATER = [-14.5,14.5]
STROKE = 12
OPEN = 84


@dataclass
class Item:
    code: str
    title: str
    layer: str
    shape: object
    mat: str
    color: str
    spec: str
    make: str = '自製'


def log(*a):
    print(*a,file=sys.__stdout__,flush=True)


def add(items,code,title,layer,shape,mat,color,spec,make='自製'):
    try:
        shape=single(shape)
    except Exception as exc:
        raise ValueError('Invalid tool component '+code) from exc
    items.append(Item(code,title,layer,shape,mat,color,spec,make))


def hole(x,y,d,z0,z1):
    return cyl(d/2,abs(z1-z0),(x,y,min(z0,z1)))


def plate(width,height,z0,z1,ch=1.3,cx=0):
    s=box(cx-width/2,-height/2,min(z0,z1),width,height,abs(z1-z0))
    if ch:
        s=s.makeChamfer(ch,[e for e in s.Edges if e.BoundBox.ZLength>0.1])
    return s


def insert_block(z0,z1):
    return p.slab(W,H,min(z0,z1),max(z0,z1),3.5)


def cut(base,tools):
    return base.cut(list(tools)).removeSplitter() if tools else base.copy()


def zbolt(d,x,y,top,length,sgn=1):
    # Signed axis: +1 for access from fixed end, -1 for access from moving end.
    cap,key={6:(10,5),10:(16,8)}[d]
    shank=hole(x,y,d,-d-length,-d+.22)
    head=hole(x,y,cap,-d,0)
    head=head.makeChamfer(.42,[e for e in head.Edges if p.planar_end('Z',0)(e)])
    rr=key/(3**.5)
    recess=p.poly_face([(x+rr*cos(i*pi/3),y+rr*sin(i*pi/3),1) for i in range(6)]).extrude(V(0,0,-1-.58*d))
    obj=minus(join(shank,head),recess)
    if sgn<0:
        obj.rotate(V(x,y,0),X,180)
    obj.translate(V(0,0,top))
    return obj


def all_ep():
    # A common carrier has a relief bore for each pin pattern; merge neighbours
    # before machining so no slivers remain. Product pin fits live in B inserts.
    pts=[]
    for f in CARRIER_PATTERN:
        for site in f.sites:
            rot,pl,g,w,h,c=axes(site.n)
            sign=-1 if site.x>0 and site.n not in (1,2,3) else 1
            scale=1/(1-f.resin[1])
            for a,b,d in c:
                pts.append((site.x+sign*a*scale,site.y+(b-g)*scale,d/2+.34))
    pts += [(0,0,2.38),(0,24.15,.98),(0,-24.15,.98)]
    while True:
        done=True
        for i,(x,y,r) in enumerate(pts):
            for j in range(i+1,len(pts)):
                u,v,t = pts[j]
                dist=hypot(x-u,y-v)
                if dist >= r+t+1.23: continue
                new=max(r,t,(dist+r+t)/2)
                a=0 if dist==0 else (new-r)/dist
                pts[i]=(x+a*(u-x),y+a*(v-y),new)
                pts.pop(j)
                done=False
                break
            if not done:break
        if done:break
    return [(round(x,5),round(y,5),round(2*r+.002,4)) for x,y,r in pts]


def cooling(sign):
    paths=[]
    for y in WATER:
        z=27*sign
        paths.append(cyl(3,152,(-76,y,z),X))
        for s in (-1,1):
            paths.append(cyl(4.4,11.0,(s*76,y,z),X*(-s)))
    return paths


def feed():
    # Injection machine interface for review. Final radius/seat per press.
    sprue=cone(2.25,1.27,55,(0,0,0))
    seat=p.sphere(15,(0,0,67.2))
    sprue=minus(sprue,seat)
    bush=minus(join(hole(0,0,16,17,50),hole(0,0,30,49,55)),sprue,seat)
    return sprue,bush


def base_tool():
    parts=[]
    fixed, moving = [],[]
    portcuts=[hole(x,y,d,-71,-16.6) for x,y,d in all_ep()]
    for sign,k,z in [(1,'A',0),(-1,'B',-40)]:
        fixed_side=sign==1
        upper=plate(150,150,z,z+40)
        cutters=[insert_block(-.2*sign,D*sign),*cooling(sign)]
        for s in [-1,1]:
            cutters.append(cyl(6,23,(0,s*76,sign*23),Y*(-s)))
        for idx,(x,y) in enumerate(GP,1):
            if fixed_side:
                cutters.extend([hole(x,y,24,-1,41),hole(x,y,28.2,34.98,41)])
                outside=join(hole(x,y,24,0,36),hole(x,y,28,35,40))
                bush=minus(outside,hole(x,y,16.04,-1,41),cone(8.72,8.02,.70,(x,y,0)))
                add(parts,'GBA'+str(idx),'導套','A',bush,'SUJ2','bush','16/24×40 頭28','標準')
            else:
                cutters.extend([hole(x,y,16.01,-41,1),hole(x,y,22.2,-41,-34.98)])
                pole=join(hole(x,y,22,-40,-35),hole(x,y,16,-35.2,28),cone(8,6.4,2.6,(x,y,28)))
                add(parts,'GPB'+str(idx),'導銷','B',pole,'SCM21','guide','Ø16 ×70.6 含頭','標準')
        for x,y in TIE:
            cutters.append(hole(x,y,10,sign*16,sign*41))
        for idx,(x,y) in enumerate(HOLD,1):
            cutters.extend([hole(x,y,6.6,sign*16,sign*41),hole(x,y,11.4,sign*33.5,sign*41)])
            add(parts,f'{k}H{idx}',k+' 模仁固定螺絲',k,zbolt(6,x,y,sign*39.5,25,sign),
                'SCM435','bolt','M6×25','標準')
        for idx,(x,y) in enumerate(DOWEL,1):
            cutters.append(hole(x,y,5,sign*16,sign*29))
            add(parts,f'{k}D{idx}',k+' 模仁定位銷',k,hole(x,y,5,sign*9,sign*28),
                'SUJ2','guide','Ø5×19','標準')
        if fixed_side:
            cutters.append(hole(0,0,16.01,16,41))
        else:
            cutters.extend(portcuts)
            cutters.extend(hole(x,y,12.06,-41,1) for x,y in RP)
            # Shallow collector outside the replaceable block, open to both sides.
            cutters.extend([p.slab(90,92,-.34,.15,6.5),box(-76,-2.2,-.34,152,4.4,.50)])
        add(parts,k+'40',('母' if fixed_side else '公')+'模板',k,cut(upper,cutters),
            'S50C','plateA' if fixed_side else 'plateB','150×150×40','模座改')
    # Backing and spacers. Dimensions from the A1515 stack.
    support_cuts=portcuts+[hole(x,y,12.24,-71,-39) for x,y in RP]
    support_cuts += [hole(x,y,11,-71,-39) for x,y in TIE]
    support_cuts += [cyl(6,23,(0,s*76,-55),Y*(-s)) for s in [-1,1]]
    add(parts,'BT','承板','BT',cut(plate(150,150,-70,-40),support_cuts),'S50C','support','150×150×30','模座改')
    for side in [-1,1]:
        spacer=plate(30,150,-130,-70,.95,side*60)
        add(parts,'SP'+('L' if side<0 else 'R'),'間隔塊','SP',cut(spacer,[hole(side*60,y,11,-131,-69) for y in [-28,28]]),
            'S50C','support','30×150×60','模座')
    fixed.extend([hole(0,0,100,55,61),hole(0,0,30.12,49,61),hole(0,0,16.1,39,50)])
    moving.append(hole(0,0,35,-151,-129))
    ringtools=[hole(0,0,24,54,71)]
    for idx,x in enumerate([-37.5,37.5],1):
        fixed.append(hole(x,0,6,42,56))
        ringtools.extend([hole(x,0,6.6,54,71),hole(x,0,11.2,63.5,71)])
        add(parts,'LR'+str(idx),'定位環固定螺絲','TC',zbolt(6,x,0,69.5,20),'SCM435','bolt','M6×20','標準')
    ring=hole(0,0,99.7,55,70)
    ring=ring.makeChamfer(1.5,[e for e in ring.Edges if p.planar_end('Z',70)(e)])
    add(parts,'LR','定位環','TC',cut(ring,ringtools),'S50C','ring','Ø99.70 / PCD75 ×15','待機台')
    add(parts,'SB','豎澆道襯套','A',feed()[1],'SKD61','brass','Ø16 頭30 SR15','待機台')
    for idx,(x,y) in enumerate(TIE,1):
        fixed.extend([hole(x,y,11,39,61),hole(x,y,18,49,61)])
        moving.extend([hole(x,y,11,-151,-129),hole(x,y,18,-151,-139)])
        add(parts,'FT'+str(idx),'上固定螺絲','TC',zbolt(10,x,y,59,30),'SCM435','bolt','M10×30','模座')
        add(parts,'MT'+str(idx),'下固定螺絲','BC',zbolt(10,x,y,-149,120,-1),'SCM435','bolt','M10×120','模座')
    add(parts,'TC','上固定板','TC',cut(plate(200,150,40,60,2.4),fixed),'S50C','clamp','200×150×20','模座改')
    add(parts,'BC','下固定板','BC',cut(plate(200,150,-150,-130,2.4),moving),'S50C','clamp','200×150×20／KO35','模座')
    lowercuts=[]
    for i,(x,y) in enumerate(E_BOLT,1):
        lowercuts.extend([hole(x,y,6.6,-131,-114),hole(x,y,11,-131,-123.5)])
        add(parts,'ES'+str(i),'頂板螺絲','EB',zbolt(6,x,y,-129.5,20,-1),'SCM435','bolt','M6×20','模座')
    for i,(x,y) in enumerate(RP,1):
        pole=join(hole(x,y,16,-115,-109),hole(x,y,12,-110,0))
        add(parts,'RP'+str(i),'回位梢','EP',pole,'SCM21','guide','Ø12×115 含頭','模座')
    add(parts,'EB','下頂出板','EB',cut(plate(86,150,-130,-115),lowercuts),'S50C','retainer','86×150×15','模座')
    return parts


def section_limit(s,x,y,axis,positive):
    origin=V(x,y,0)
    span=Part.makeLine(origin-axis*25,origin+axis*25).common(s)
    if not span.Edges:
        raise ValueError(f'No section at {origin} {s.optimalBoundingBox()}')
    coords=[v.Point.dot(axis) for v in span.Vertexes]
    return max(coords) if positive else min(coords)


def feed_leg(site,obj,f):
    x,y=site.x,site.y
    sg=1 if x>0 else -1
    *_,width,thickness,_=axes(site.n)
    contact=section_limit(obj,x,y,X,x<0)
    land=.45 if site.n<10 else .30
    end=abs(contact)-land
    start=end-(1.54 if site.n<10 else 1.02)
    r=f.leg*.5
    def profile(t,w,h):
        vs=[V(sg*t,y+a*w/2,b*h/2) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1),(-1,-1)]]
        return Part.makePolygon(vs)
    neck=Part.makeLoft([profile(start-.1,r*1.47,r*1.08),profile(end,width,thickness),
                        profile(abs(contact)+.26,width,thickness)],True,True)
    branch=cyl(r,start,(0,y,0),X*sg)
    if obj.common(branch).Volume>1e-6 or obj.common(neck).Volume<1e-5:
        raise ValueError('Check gate '+str(site))
    return join(branch,neck),(contact,y,width,thickness,land)


def vents(site,obj,f):
    # The first millimetre is shallow at PL; a larger relief leads to the
    # perimeter collector. Pilot depths must be tuned with the actual resin.
    x,y,n=site.x,site.y,site.n
    side=1 if x>0 else -1
    dep=.020 if f.resin==ABS else .012
    width=.74 if n>=10 else 1.20
    def path(x1,y1,x2,y2,w,d):
        if abs(x1-x2)<1e-5:
            return box(x1-w/2,min(y1,y2),-d,w,abs(y2-y1),d+.05)
        return box(min(x1,x2),y1-w/2,-d,abs(x2-x1),w,d+.05)
    if n in (4,7,8):
        a=x-side*(1.60 if n!=8 else .1)
        b=section_limit(obj,a,y,Y,True)
        end=10.2 if n==7 else H/2+1
        paths=[path(a,b-.18,a,b+1.04,width,dep),path(a,b+1,a,end,2.25,.24)]
        if n==7:
            paths.append(path(a,end-.4,side*(W/2+1),end-.4,2.25,.24))
    else:
        b=y if n<10 else obj.optimalBoundingBox().YMin+.34
        a=section_limit(obj,x,b,X,x>0)
        paths=[path(a-.15*side,b,a+1.04*side,b,width,dep),
               path(a+side,b,side*(W/2+1),b,2.1,.24)]
    return paths,(a,b,width,dep)


def sprue_and_well():
    # Z-puller impression below PL, detached from the runner off the mould.
    tail=p.across_y([(-3,-4.35),(.84,-4.35),(-.20,-2.5),(-3,-2.5)],5)
    tail=tail.common(hole(0,0,4,-5,-2))
    return join(feed()[0],hole(0,0,4,-2.60,.04),tail)


def chrome(items,key,ejectors,lower,feed_shape):
    ep_tools=[hole(x,y,6,-116,-101) for x,y in E_BOLT]
    for x,y in RP:
        ep_tools.extend([hole(x,y,12.20,-116,-99),hole(x,y,16.2,-116,-109)])
    bores=[]
    for j,(x,y,d,target,desc) in enumerate(ejectors):
        hd,hh=(8,4) if desc=='抓料' else ((5,3) if d>=1.5 else (3.3,2.5))
        ep_tools.extend([hole(x,y,d+.23,-116,-99),hole(x,y,hd+.16,-116,-115+hh)])
        bores.append(hole(x,y,d+.012,-D-.25,.12))
        blank=hole(x,y,d,-115+hh-.2,0)
        contact=blank.cut(target)
        if len(contact.Solids)!=1 or contact.Volume > blank.Volume-1.e-5:
            raise ValueError(f'{key} ejector {j} not trimmed at {(x,y)}')
        pin=join(hole(x,y,hd,-115,-115+hh),contact)
        add(items,ejector_id(key,j),desc+'頂銷','EP',pin,'SKH51','epin',
            f'Ø{d:g} 頭{hd:g}×{hh:g} 配磨','修配')
    add(items,key+'ET','上頂出板','ET',cut(plate(86,150,-115,-100),ep_tools),'S50C','retainer','86×150×15','模座改')
    return cut(lower,bores)


def cassette(f,b,s):
    items=[]
    products, loose,legs,air, stations, pins=[],[],[],[],[],[]
    for j,site in enumerate(f.sites,2 if DIRECT and f.key=='M01' else 1):
        part,slip,eps=station(site,f,b,s)
        products.append(part)
        letter=f.key+f'C{j:02d}'
        if slip:
            loose.append(slip)
            add(items,letter,'手置入子 '+NAMES[site.n],'SK',slip,'SKD61','core','隨件取出／模外退芯')
        for i,(x,y,d) in enumerate(eps):
            on_core=slip is not None and i==len(eps)-1
            pins.append((x,y,d,slip if on_core else part,'入子' if on_core else '製品'))
        leg,gate=feed_leg(site,part,f)
        legs.append(leg)
        ways,air_pt=vents(site,part,f)
        air.extend(ways)
        stations.append(dict(id=letter,n=site.n,x=site.x,y=site.y,gate=gate,vent=air_pt,ep=eps,
                             v=part.Volume,loose=slip is not None))
    if len(f.sites)>2:
        legs.append(cyl(f.runner/2,52,(0,-26,0),Y))
    feed_shape=single(join(sprue_and_well(),*legs))
    pins.append((0,0,4,feed_shape,'抓料'))
    if len(f.sites)>2:
        pins.extend([(0,d*24.15,1.20,feed_shape,'流道') for d in (-1,1)])
    tree=single(join(feed_shape,*products))
    voids=[tree,*loose]
    a=insert_block(0,D).cut(voids)
    bot=insert_block(0,-D).cut(voids)
    # Deep rear/underside pockets can cross PL. The isolated positive cores
    # belong to B, not to A. Transfer and join them at the parting face.
    top,*islands=sorted(a.Solids,key=lambda s:-s.Volume)
    if islands:
        bot=join(bot,*islands)
    bot=chrome(items,f.key,pins,bot,feed_shape)
    for side,z,layer,label,color in [(top,1,'AI','母模仁','dieA'),(bot,-1,'BI','公模仁','dieB')]:
        cuts=[hole(x,y,6,6*z,(D+1)*z) for x,y in HOLD]
        cuts.extend([hole(x,y,5.015,8*z,(D+1)*z) for x,y in DOWEL])
        if z<0:cuts.extend(air)
        add(items,f.key+layer,label,layer,cut(side,cuts),'P20','dieA' if z>0 else 'dieB',f'{W}×{H}×{D} 基板')
    add(items,f.key+'SHOT','製品連料樹','SHOT',tree,f.resin[0],f.rgb,f.name,'試射參考')
    meta=dict(key=f.key,stations=stations,feed=tree.Volume-sum(q.Volume for q in products),
              total=tree.Volume,islands=len(islands),pins=[(x,y,d,t) for x,y,d,_,t in pins])
    return items,meta
