"""Local display surfaces for the ARC-14 desert-uniform colour study.

Clothing, printed expressions, head blank and seat are presentation models,
not mould inserts. Coordinates are local to the H1 joint frames.
"""
from camo import *
from math import pi, radians
sys.path.insert(0,str(ROOT/'design'))
import arc_parts as m
from arc_parts import box,cyl,cone,sphere,slab,minus,join,fillet,across_y,across_x,X,Y,Z,O

PALETTE={
    'sand':'DEC397','sage':'96936C','earth':'75482F',
    'khaki':'C8A76E','piping':'7E6645','thread':'E7CDA0','khakiDark':'A48350',
    'olive':'555137','canvas':'7E8057','webbing':'666344','webShade':'42432F',
    'boot':'BC8D56','sole':'694D33','brass':'BCA26C','leather':'805D40',
    'face':'E7A36B','ear':'D38D59','hair':'3C2920','ink':'241E1B',
    'glint':'FFF8E9','cheek':'BC6F4C','beard':'995D3C',
    'gauze':'FFF9EB','gauzeShade':'DBD9C8','gauzeEdge':'F2EDDB',
    'adhesive':'E0B487','patch':'F6D8AC','hospital':'208B97',
    'red':'AE4F3D','blue':'37495E','flag':'EDDAB5','metal':'697374',
    'lug':'3F4F4C','cot':'85936D','pad':'ABB797',
}


def turn(s,axis,deg,origin=(0,0,0)):
    s.rotate(V(*origin),axis,deg)
    return s


def shift(s,x=0,y=0,z=0):
    s.translate(V(x,y,z))
    return s


def roundbox(x,y,z,w,d,h,r=.06):
    return fillet(box(x-w/2,y-d/2,z-h/2,w,d,h),r)


def panel(points,front,depth=.08,edge=0):
    # A printed swatch on a plane facing -Y.
    return shift(fillet(across_y(points,depth),edge),y=front+depth/2)


def oval(x,y,z,w,h,thick=.04):
    e=Part.Ellipse(O,max(w,h)/2,min(w,h)/2).toShape()
    obj=Part.Face(Part.Wire([e])).extrude(V(0,0,thick))
    if h>w:turn(obj,Z,90)
    return shift(turn(obj,X,90),x,y+thick,z)


def printed_line(points,y,thick=.04):
    curve=Part.BSplineCurve()
    curve.interpolate([V(x,y,z) for x,z in points],True)
    return Part.Face(Part.Wire([curve.toShape()])).extrude(Y*thick)


def lettering(text,cx,y,z,w):
    letters=Part.makeWireString(text,'/System/Library/Fonts/Supplemental/Arial Bold.ttf',1.0)
    face=Part.makeFace([p for glyph in letters for p in glyph],'Part::FaceMakerBullseye')
    bb=face.optimalBoundingBox()
    face.translate(-bb.Center)
    face.scale(w/bb.XLength)
    return shift(turn(face.extrude(Z*.034),X,90),cx,y+.034,z)


def chamfered_cap():
    return m.shell([(10.91,10.06,7.53,3.35,.035),(11.82,10.76,8.93,3.53,.19),
                    (11.73,10.73,10.15,3.60,.26),(10.89,10.0,11.55,3.60,.22)],.39)


def peak():
    # Shallow arch across the front of the cloth cap.
    p=lambda x,z:V(x,-8.20,z)
    es=[Part.Arc(p(-5.47,7.31),p(0,8.37),p(5.47,7.31)).toShape(),
        Part.makeLine(p(5.47,7.31),p(5.47,6.84)),
        Part.Arc(p(5.47,6.84),p(0,7.90),p(-5.47,6.84)).toShape(),
        Part.makeLine(p(-5.47,6.84),p(-5.47,7.31))]
    face=Part.Face(Part.Wire(es)).extrude(Y*5.7)
    obj=face.common(slab(10.65,6.07,5,10,2.83,y=-4.72))
    obj=fillet(obj,.096)
    return turn(obj,X,5.5,(0,-4.8,8))


def shirt_patch(side):
    x=side*2.80
    return roundbox(x,-4.,3.12,3.54,.285,2.89,.105)


def flap(side):
    x=side*2.80
    return panel([(x-1.82,4.96),(x+1.82,4.96),(x+1.82,4.25),
                  (x,3.97),(x-1.82,4.25)],-4.288,.263,.071)


def thigh_pocket(side):
    return roundbox(side*3.04,.00,-1.21,.36,3.22,2.95,.119)


def patterns():
    save_pattern('Cap',chamfered_cap())
    save_pattern('Peak',peak(),(174,(-2.0,6.45),.83,(.46,.91)))
    for side,letter in ((-1,'R'),(1,'L')):
        save_pattern('Patch'+letter,shirt_patch(side),(95 if side<0 else 11,(side*2.8-1,1.4),.61,(.4,.55)))
        save_pattern('Flap'+letter,flap(side),(92 if side<0 else 453,(side*2.8-.3,2.64),.56,(.47,.24)))
        save_pattern('Bag'+letter,thigh_pocket(side),(86 if side<0 else 30,(side*2.6,-1.03),.69,(1.03,.28)))


def head(draw):
    def add(name,piece,tone,mode='all'):
        draw('NeckPivot',name,piece,tone,mode)
    # Original rounded-square display head and graphic face. The lower recess
    # clears the H1 post; the blank is only an illustration of the costume.
    shell=slab(10.18,9.34,1.10,9.88,2.51,1.32)
    land=cyl(3.20,1.85,(0,0,0))
    add('展示头 · 暖陶色',minus(join(shell,land),cyl(2.56,6.16,(0,0,-.05))),'face')
    add('短发',slab(10.41,9.52,7.56,10.16,2.76,1.08,.16),'hair')
    for s in (-1,1):
        add('鬓角',roundbox(s*5.03,.28,6.59,.31,4.22,2.83,.138),'hair')
        add('耳朵',roundbox(s*5.07,-.88,4.33,.83,1.33,1.66,.39),'face')
        add('耳窝',cyl(.344,.047,(s*5.47,-.89,4.33),X*s),'ear')
        # Upright and resting expressions share the same head blank.
        add('眉毛',printed_line([(s*x,z) for x,z in [(1.03,5.98),(1.4,6.17),(2.10,6.43),(2.58,6.35),
                         (2.51,6.16),(2.06,6.13),(1.4,5.88),(1.08,5.77)]],-4.706),'hair','field')
        add('眼睛',oval(s*1.83,-4.713,5.01,.88,1.18,.05),'ink','field')
        add('高光',oval(s*1.83-.128,-4.742,5.262,.246,.254,.04),'glint','field')
        add('眉毛',printed_line([(s*x,z) for x,z in [(.99,6.22),(1.11,6.36),(1.47,6.22),
                       (1.92,6.08),(2.49,6.02),(2.44,5.83),(1.85,5.83),(1.31,6.03)]],-4.705),'hair','rest')
        add('闭眼',printed_line([(s*x,z) for x,z in [(1.15,4.86),(1.44,4.78),(1.84,4.68),
                         (2.25,4.73),(2.56,4.80),(2.48,4.59),(2.13,4.40),(1.64,4.40),(1.28,4.59)]],-4.705),'ink','rest')
        for dx,dz in ((1.36,2.93),(1.78,3.04),(1.49,2.61),(.94,2.67),(.58,2.47)):
            add('胡茬',oval(s*dx,-4.702,dz,.097,.114,.042),'beard')
    add('微笑',printed_line([(-1.1,3.52),(-.83,3.47),(-.22,3.29),(.52,3.31),
                           (1.06,3.60),(1.18,3.57),(.92,3.19),(.33,3.005),(-.46,3.04),(-1.02,3.31)],-4.708),'ink','field')
    add('休息表情',printed_line([(-.74,3.15),(-.64,3.34),(-.21,3.44),(.52,3.38),(.74,3.23),
                           (.67,3.13),(.16,3.20),(-.41,3.19)],-4.707),'ink','rest')
    add('颊部贴布',turn(roundbox(1.90,-4.719,3.68,1.55,.123,.60,.057),Y,-23,(1.9,-4.72,3.68)),'adhesive','rest')
    add('贴布棉垫',turn(roundbox(1.90,-4.796,3.68,.54,.063,.51,.026),Y,-23,(1.9,-4.72,3.68)),'patch','rest')
    for s in (-1,1):
        for z in (-.1,.1):
            add('透气点',turn(oval(1.9+s*.5,-4.8,3.68+z,.086,.086,.04),Y,-23,(1.90,-4.72,3.68)),'leather','rest')

    add('迷彩巡逻帽',*load_pattern('Cap'),'field')
    add('弧形帽檐',*load_pattern('Peak'),'field')
    add('帽带下沿',slab(11.34,10.58,7.59,7.87,3.50,.078,.08),'piping','field')
    add('帽带滚边',slab(11.86,10.80,8.44,8.56,3.55,.046,.18),'khakiDark','field')
    add('帽徽底',roundbox(0,-5.192,9.63,2.16,.262,1.52,.086),'webbing','field')
    for j in (-1,1):
        add('帽徽绣条',roundbox(0,-5.347,9.63+j*.253,1.32,.115,.275,.035),'thread','field')
    for s in (-1,1):
        for y in (-1.28,1.2):
            add('帽侧绣孔',cyl(.211,.16,(s*5.817,y,9.98),X*s),'khakiDark','field')
            add('绣孔芯',cyl(.097,.05,(s*5.95,y,9.98),X*s),'webShade','field')
    # Gauze layers are clean, overlapping bands around the same blank.
    add('额头纱布',turn(slab(10.73,9.88,6.79,9.14,2.78,.175),Y,2.6,(0,0,8)),'gauzeEdge','rest')
    add('斜缠绷带',turn(slab(10.89,10.02,7.46,8.40,2.76,.126),Y,-3.9,(0,0,8)),'gauze','rest')
    add('绷带翻边',turn(slab(10.82,9.96,8.56,9.02,2.69,.118),Y,2.4,(0,0,8)),'gauzeShade','rest')
    add('纱布块',turn(roundbox(-1.60,-5.026,7.94,1.98,.23,1.55,.1),Y,7,(-1.60,0,7.94)),'gauze','rest')
    add('医用胶带',turn(roundbox(-1.88,-5.153,7.96,.68,.091,1.94,.044),Y,-11,(-1.88,0,7.96)),'adhesive','rest')


def jacket(draw):
    def put(label,sh,ink):draw('WaistPivot',label,sh,ink,'all')
    # Shirt opening, placket, two bellows pockets and cloth name tapes.
    put('内衫',panel([(-2.14,8.32),(2.14,8.32),(.04,5.24)],-3.965,.48,.052),'webShade')
    put('圆领内衫',panel([(-1.53,8.02),(1.53,8.02),(0,5.51)],-4.015,.15,.027),'canvas')
    put('前襟',roundbox(0,-3.921,3.1,.71,.18,5.24,.064),'piping')
    put('门襟织带',roundbox(.035,-4.033,3.155,.464,.087,5.14,.031),'khaki')
    for j in range(4):
        put('衣扣',oval(.04,-4.174,1.30+j*1.25,.23,.23,.116),'webbing')
    for s,letter in [(-1,'R'),(1,'L')]:
        collar=[(.09,5.32),(1.51,8.57),(3.41,7.88),(2.28,6.15),(1.73,6.55)]
        put('翻领背衬',panel([(s*x,z) for x,z in collar],-4.11,.72,.070),'piping')
        put('翻领',panel([(s*x,z+.07) for x,z in [(.22,5.49),(1.54,8.42),(3.25,7.77),
                       (2.30,6.28),(1.74,6.67)]],-4.251,.26,.049),'khaki')
        put('贴袋滚边',roundbox(s*2.8,-3.924,3.09,3.69,.173,3.02,.08),'piping')
        put('胸前贴袋',*load_pattern('Patch'+letter))
        put('迷彩袋盖',*load_pattern('Flap'+letter))
        put('袋扣',oval(s*2.80,-4.379,4.41,.32,.31,.099),'piping')
        put('袋扣亮面',oval(s*2.80,-4.395,4.41,.18,.18,.039),'khakiDark')
        put('口袋明线',roundbox(s*2.80,-4.149,1.89,3.11,.041,.061,.012),'thread')
        for j in range(8):
            put('明线针脚',roundbox(s*(1.33+j*.418),-4.298,4.80,.22,.034,.061,.009),'thread')
        put('布标边',roundbox(s*2.90,-3.956,5.565,3.943,.20,.96,.061),'piping')
        put('沙色布标',roundbox(s*2.90,-4.076,5.565,3.816,.087,.834,.033),'thread')
        put('刺绣字样',lettering('U.S. ARMY' if s==1 else 'ARC-14',s*2.90,-4.146,5.57,3.33 if s==1 else 2.58),'ink')
    # Low profile waist kit sits on the pelvis, not on the rotating shirt.
    for s in (-1,1):
        for x in (2.22,3.90):
            draw('Figure','腰袢',roundbox(x*s,-3.665,19.36,.48,.29,1.00,.085),'khakiDark','all')
    draw('Figure','腰扣',roundbox(0,-3.738,19.38,2.43,.34,1.13,.112),'webShade','all')
    draw('Figure','金属扣面',roundbox(0,-3.933,19.38,1.94,.146,.794,.059),'brass','all')
    draw('Figure','扣面内衬',roundbox(.09,-4.01,19.38,1.42,.079,.456,.033),'olive','all')
    draw('Figure','扣面闩',roundbox(-.42,-4.07,19.38,.184,.084,.76,.025),'brass','all')


def limbs(draw):
    for s,key in ((-1,'R'),(1,'L')):
        def arm(label,shape,tone,mode='all'):draw('Shoulder'+key,label,shape,tone,mode)
        def forearm(label,shape,tone,mode='all'):draw('Elbow'+key,label,shape,tone,mode)
        def leg(label,shape,tone):draw('Hip'+key,label,shape,tone,'all')
        def boot(label,shape,tone):draw('Ankle'+key,label,shape,tone,'all')
        if s<0:
            arm('右臂旗章边',roundbox(-2.682,0,-.36,.215,3.36,2.09,.097),'webShade')
            arm('旗章浅底',roundbox(-2.809,0,-.36,.091,3.13,1.76,.042),'flag')
            for i in range(7):
                arm('旗章绣纹',roundbox(-2.88,0,.443-i*.267,.056,3.075,.132,.023),'red')
            arm('旗章蓝底',roundbox(-2.927,-.875,.047,.054,1.34,.934,.023),'blue')
            for row in range(9):
                for col in range(6-row%2):
                    arm('星点',cyl(.030,.032,(-2.945,-1.43+.222*col+.111*(row%2),.435-row*.097),-X),'flag')
        else:
            arm('左臂章外框',cyl(1.22,.189,(2.57,0,-.41),X),'webShade')
            arm('左臂章底',cyl(1.03,.099,(2.71,0,-.41),X),'canvas')
            star=[]
            for i in range(10):
                r=.866 if i%2==0 else .357
                star.append((r*sin(i*pi/5),r*cos(i*pi/5)-.41))
            arm('星形织章',shift(across_x(star,.069),2.832),'thread')
        forearm('袖口',slab(4.813,4.38,-5.135,-4.61,1.49,.11),'khakiDark','field' if s==1 else 'all')
        if s==1:
            forearm('小臂护具',slab(4.876,4.50,-5.16,-2.39,1.51,.23),'gauzeEdge','rest')
            for j in range(3):
                band=slab(4.965,4.60,-4.79+j*.703,-4.15+j*.703,1.61,.082)
                forearm('臂部绷带',turn(band,Y,(-1)**j*3,(0,0,-3.43)),'gauze','rest')
            forearm('识别腕带',slab(5.08,4.69,-5.054,-4.53,1.61,.077),'hospital','rest')
            forearm('腕带标签',roundbox(0,-2.363,-4.805,1.29,.105,.4,.04),'gauze','rest')
        leg('裤袋边',roundbox(s*2.989,0,-1.214,.304,3.359,3.136,.117),'piping')
        leg('侧面风琴袋',*load_pattern('Bag'+key))
        leg('侧袋盖',roundbox(s*3.226,0,-.105,.212,3.187,.711,.084),'khaki')
        leg('按扣',cyl(.164,.13,(s*3.267,0,-.131),X*s),'piping')
        # Foot details ride on each ankle. The side of the boot has a dark welt.
        boot('靴口',slab(3.61,1.91,-2.09,-1.02,.58,.186,-2.45),'boot')
        boot('靴舌',roundbox(0,-3.347,-1.55,1.80,.215,.947,.08),'khakiDark')
        for x in (-1.09,1.09):
            boot('鞋带边',roundbox(x,-3.327,-1.562,.39,.28,1.08,.09),'leather')
        for j in range(3):
            boot('靴带',roundbox(0,-3.489,-1.218-.312*j,2.30,.20,.158,.067),'thread')
        for j in range(5):
            boot('底纹',roundbox(-2.07+1.037*j,-4.767,-4.117,.674,.128,.352,.041),'leather')


def seat(draw):
    def add(label,sh,ink):draw('Figure',label,sh,ink,'seat')
    add('折凳座垫',slab(19.93,9.77,11.27,12.29,1.31,.39,3.49),'cot')
    add('座垫底衬',slab(19.70,9.52,10.87,11.56,1.16,.21,3.49),'olive')
    for x in (-9.05,9.05):
        for sign in (-1,1):
            a=V(x+.38*sign,3.56+sign*4.41,6.15)
            b=V(x+.38*sign,3.56-sign*4.10,11.53)
            add('折凳支架',Part.makeCylinder(.414,(b-a).Length,a,(b-a).normalize()),'metal')
            add('折凳脚套',roundbox(a.x,a.y,6.035,1.16,1.69,1.07,.23),'lug')
        add('折凳合页',cyl(.64,2.08,(x-1.04,3.56,8.93),X),'lug')
        add('合页铆钉',cyl(.37,2.23,(x-1.115,3.56,8.93),X),'brass')
    for y in (-.72,7.85):
        add('横撑',cyl(.38,18.33,(-9.165,y,6.20),X),'metal')
    for x in (-7.9,7.9):
        add('帆布包边',roundbox(x,3.49,11.70,.64,9.805,1.19,.169),'webbing')


if __name__=='__main__':
    patterns()
