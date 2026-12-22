"""Integral split friction connector. External head is supplied by the user."""
import FreeCAD as App
import Part
from math import pi
from edition import *
from arc_parts import V, X, Y, Z, O, box, cyl, join, minus, slab, horizontal, fillet


def sections(span=WIDTH):
    return [(-.24,ROOT_SPAN,MINOR), (2.20,ROOT_SPAN,MINOR),
            (LAND_LO,span,MINOR),(LAND_HI,span,MINOR),(POST_H,TIP,4.20)]


def mounting(span=WIDTH,seat=SEAT):
    """Outer lands move towards each other in X. The split is through in Y
    for the existing M01 draw direction. No shoulder to hook inside a head.
    """
    wires=[]
    for z,w,d in sections(span):
        ellipse=Part.Ellipse(V(0,0,z),w/2,d/2)
        # Put seams inside the slot, never on either working land.
        wires.append(Part.Wire([ellipse.toShape(-pi/2,pi/2),ellipse.toShape(pi/2,1.5*pi)]))
    pin=Part.makeLoft(wires,True,True)
    stop=cyl(PAD_D/2,.48,(0,0,-.48))
    top=fillet(stop,.08,lambda e:horizontal(e) and e.CenterOfMass.z>-.01)
    blade=join(box(-SLOT/2,-3,.70,SLOT,6,POST_H),cyl(SLOT/2,6,(0,-3,.70),Y))
    form=minus(join(pin,top),blade)
    form.translate(V(0,0,seat))
    return form


def witness():
    """Rotational clearance only; intentionally no commercial head geometry.
    The central relief excludes the elastic contact from rigid interference.
    """
    ext=join(cyl(3.25,1.35,(0,0,0)),cyl(5.20,10.55,(0,0,1.10)))
    return minus(ext,cyl(2.55,6.18,(0,0,-.10)))


def reference(doc,frame,pose):
    # A small witness mark on the top makes rotation of the gauge visible.
    pose.addProperty('App::PropertyEnumeration','头部参考','01  动作',
                     '原版头自备；半透明件只检查转动净空，未列入零件、模具或打印清单。')
    pose.头部参考=['裸颈 · 直接安装','旋转包络','接口剖视']
    pose.头部参考=0
    full=witness()
    face=minus(full,box(-6,-6,-1,12,6,14))
    marker=box(-.28,-4.7,11.65,.56,2.4,.04)
    for name,label,sh,mode in [('KeepOut','旋转空间',full,1),('SeatView','落座剖视',face,2),('IndexMark','转向标记',marker,1)]:
        ob=frame.newObject('Part::Feature',name)
        ob.Shape=sh
        ob.Label='REF  ·  '+label+'（不生产）'
        ob.setExpression('Visibility',f'Pose.头部参考 == {mode} ? 1 : 0')
        if App.GuiUp:
            ob.ViewObject.DisplayMode='Shaded'
            ob.ViewObject.ShapeColor=(.11,.65,.73) if name!='IndexMark' else (1.,.43,.09)
            ob.ViewObject.Transparency=62 if name!='IndexMark' else 0


def fit_strip():
    # An asymmetric end and one to six dots identify the increasing spans.
    pitch=13.8
    x0=-(len(STEPS)-1)*pitch/2
    body=slab(2*(abs(x0)+7.1),15.2,0,2.45,1.8,.20)
    body=minus(body,cyl(2,4,(x0-7.1,0,-.5)))
    cuts=[]
    for j,w in enumerate(STEPS):
        x=x0+j*pitch
        body=join(body,mounting(w,2.57).translated(V(x,.8,0)))
        cuts.extend(cyl(.48,.65,(x+(i-j/2)*1.58,-5.65,2.06)) for i in range(j+1))
    return minus(body,*cuts)
