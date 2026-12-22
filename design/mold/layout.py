"""1:1 millimetre coordination drawings; PL contours from the BReps."""
import ezdxf
from ezdxf.enums import TextEntityAlignment as TA
from ezdxf import zoom
from project import *

folder=OUT/'DXF'
folder.mkdir(exist_ok=True)
colors={'FRAME':7,'DIMS':2,'AXIS':8,'INSERT':151,'EP':1,'CORE':30,'SHOT':3,'VENT':6,'WATER':4,
        'LETTER':7,'GD':5,'CLAMP':9,'SECT':140,'BORE':124}


def start():
    global doc,ms
    doc=ezdxf.new('R2010',setup=True,units=ezdxf.units.MM)
    doc.header['$MEASUREMENT']=1
    ms=doc.modelspace()
    for name,k in colors.items():
        doc.layers.add(name,color=k,linetype='DASHED' if name=='WATER' else 'CENTER' if name=='AXIS' else 'CONTINUOUS')


def done(name):
    zoom.extents(ms,factor=1.09)
    path=folder/(name+'.dxf');doc.saveas(path)
    test=ezdxf.readfile(path)
    audit=test.audit()
    assert not audit.errors and test.units==ezdxf.units.MM
    print(path.name,len(test.modelspace()),'entities')


def line(a,b,l='AXIS'):
    ms.add_line(a,b,dxfattribs={'layer':l})


def rect(x,y,w,h,l='FRAME'):
    ms.add_lwpolyline([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],close=True,dxfattribs={'layer':l})


def circle(x,y,d,l='GD'):
    ms.add_circle((x,y),d/2,dxfattribs={'layer':l})


def caption(x,y,text,h=1.5,l='LETTER'):
    ms.add_text(text,height=h,dxfattribs={'layer':l}).set_placement((x,y),align=TA.MIDDLE_LEFT)


def traces(paths,l,dx=0,dy=0):
    for wire in paths:
        pts=[(x+dx,y+dy) for x,y in wire]
        ms.add_lwpolyline(pts[:-1] if pts[0]==pts[-1] else pts,close=pts[0]==pts[-1],dxfattribs={'layer':l})


def dim(x,y,x2,y2,distance,vertical=False,scale=1.0):
    base=(x+distance,y) if vertical else (x,y+distance)
    ms.add_linear_dim(base=base,p1=(x,y),p2=(x2,y2),angle=90 if vertical else 0,
        override={'dimtxt':1.65*scale,'dimasz':1.1*scale,'dimdec':2,'dimexe':.75*scale,
                  'dimgap':.4*scale,'dimexo':.4*scale,'dimtad':1,'dimlfac':1.},
        dxfattribs={'layer':'DIMS'}).render()


def insert():
    for sx in (-1,1):line((42*sx,-39.5),(42*sx,39.5),'INSERT')
    for sy in (-1,1):line((-38.5,43*sy),(38.5,43*sy),'INSERT')
    for a,x,y in [(0,38.5,39.5),(90,-38.5,39.5),(180,-38.5,-39.5),(270,38.5,-39.5)]:
        ms.add_arc((x,y),3.5,a,a+90,dxfattribs={'layer':'INSERT'})
    for x,y in xy_grid(35,35):circle(x,y,6,'CLAMP')
    for x,y in ((-35,4),(35,-5)):circle(x,y,5.015,'GD')


def set_plan(g):
    start();key=g['key']
    insert();line((-48,0),(48,0));line((0,-48),(0,48))
    traces(g['tree'],'SHOT');traces(g['slips'],'CORE')
    dim(-42,43,42,43,6);dim(-42,-43,-42,43,-6,True)
    for a in g['stations']:
        x,y=a['x'],a['y'];s=1 if x>0 else -1
        for u,v,t,z,d in vent_segments(a):
            if abs(u-t)<.0001:rect(u-d/2,min(v,z),d,abs(z-v),'VENT')
            else:rect(min(u,t),v-d/2,abs(t-u),d,'VENT')
        circle(a['gate'][0],y,.51,'DIMS')
        ty=y+6.1 if a['n'] not in (1,2,3) else y+14
        tx=x+11*s
        line((x,y+1.0),(tx,ty),'DIMS');caption(tx-2.1,ty+1.8,a['id'][-3:],1.45,'DIMS')
    dx=113
    rect(dx-43,-75,86,150);line((dx-46,0),(dx+46,0));line((dx,-78),(dx,78))
    for x,y in xy_grid(28,57):
        circle(x+dx,y,12.20);circle(x+dx,y,16.20,'CLAMP')
    for x,y in xy_grid(36,68):circle(x+dx,y,6,'CLAMP')
    for j,(x,y,d,kind) in enumerate(g['pins']):
        tag=ejector_id(key,j)
        circle(x,y,d+.012,'EP');circle(x+dx,y,d+.23,'EP');circle(x+dx,y,SIZES[tag][0]+.16,'CLAMP')
        caption(dx+x+1.01,y+2.25,tag[-3:],1.22,'EP')
    dim(dx-43,75,dx+43,75,6);dim(dx+43,-75,dx+43,75,6,True)
    caption(-43,62,key+'  /  PL   +0.0005    -    VIEW FROM A',2.5)
    caption(-43,56,'84 x 86   R3.5    |    BASE t17    |    4-M6 REAR    |    2 DOWELS')
    caption(dx-43,88,key+'  /  UPPER EJECTOR RETAINER     t15',2.48)
    caption(-43,-50,'SITE     PX       PY        GX      W x T      LAND   VENT-Z')
    for i,a in enumerate(g['stations']):
        x,y,w,h,ll=a['gate']
        for col,txt in zip([-43,-31,-19,-5,8,24,35],[a['id'],f"{a['x']:+.2f}",f'{y:+.2f}',f'{x:+.3f}',f'{w} x {h}',str(ll),str(a['vent'][3])]):
            caption(col,-54-4*i,txt,1.22)
    caption(-43,-86,f'ARC-14    /    {key}    /    {REV}      1:1 mm      REVIEW ONLY    -    VERIFY STEP / TOOL BOOK BEFORE DETAILING',2.03,'DIMS')
    caption(-43,-92,f'PL contour deflection 0.007 mm  |  CORE = loose inserts  |  EP = bores  |  VENT = routing  |  Pin XY: ARC14_{REV}.xlsx / 05',1.63)
    done(key+'_PL')


def base_plan():
    start();rect(-100,-75,200,150,'CLAMP');rect(-75,-75,150,150);insert()
    line((-107,0),(107,0));line((0,-82),(0,82))
    for x,y in [(-57,-57),(-57,57),(57,57),(57,-55)]:
        circle(x,y,16);circle(x,y,24,'CLAMP')
    for x,y in xy_grid(28,57):circle(x,y,12,'EP')
    for x,y in xy_grid(60,28):circle(x,y,10,'CLAMP');circle(x,y,18,'CLAMP')
    for x,y,d in DATA['relief']:circle(x,y,d,'BORE')
    for y in (-14.5,14.5):
        line((-79,y),(79,y),'WATER');rect(-75,y-3,150,6,'WATER')
    circle(0,0,35,'CLAMP')
    for w,dy in [(150,9),(200,18)]:dim(-w/2,75,w/2,75,dy,scale=1.65)
    dim(-100,-75,-100,75,-9,True,1.65);dim(-57,-57,57,-55,-29,scale=1.65)
    dim(57,-55,57,0,28,True,1.4);dim(57,0,57,57,28,True,1.4)
    for i,(h,desc) in enumerate([('GP','4 x D16   /   KEYED  +57,-55'),('RP','4 x D12   /   +/-28, +/-57'),
            ('H2O','4 x D6 X THROUGH   Y +/-14.5   Z +/-27'),('BORE','COMMON EJECTOR CLEARANCE   -   SEE XLSX / 06')]):
        caption(-99,-99-i*6,h,2.4,'DIMS');caption(-80,-99-i*6,desc,2.24)
    caption(-99,106,'A1515     /     PARTING VIEW    -    MOVING HALF',3.8)
    for shapes in [DATA['base_cut'],GROUPS[1]['cut']]:
        for name,lines in shapes.items():
            layer='SHOT' if 'SHOT' in name else 'INSERT' if name.endswith(('AI','BI')) else 'SECT'
            traces(lines,layer,254,33)
    line((143,33),(368,33),'DIMS');caption(149,38,'PL   0',2.4,'DIMS')
    dim(354,-117,354,93,11,True,1.6)
    for z,next_z in [(-150,-130),(-130,-70),(-70,-40),(-40,0),(0,40),(40,60)]:
        dim(154,z+33,154,next_z+33,-10,True,1.32)
    caption(152,117,'M02   /   XZ SECTION,  Y +0.5',3.9)
    caption(-100,-135,f'ARC-14     /     {REV}    -    1:1  mm     -     A1515  40-40-60     -     FOR REVIEW ONLY',3.7,'DIMS')
    done('A1515_BASE')


if __name__=='__main__':
    base_plan()
    for group in GROUPS:set_plan(group)
