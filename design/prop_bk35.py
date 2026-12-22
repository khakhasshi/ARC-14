"""BK-35: a fixed, solid black plastic figurine accessory for ARC-14.

The silhouette is modelled as a single miniature at 35 mm. All dark reliefs
are shallow surface textures with material behind them.
"""
from arc_document import preset
import arc_parts as m
from arc_parts import V, O, Y, cyl, fillet, join
from prop_gc35 import BAR_D, Edition, band, dot, relief, tile, publish

RAKE = 18.0
TINTS = {'coal':'303235','graphite':'424548','rubber':'202225',
         'shadow':'17191C','ash':'515357','print':'D1C8B0'}


def stamp(base, outlines, floor):
    """Recess the same artwork into both cheeks, keeping a solid web."""
    cuts = []
    for line in outlines:
        for side in (-1,1):
            p = m.across_y(line,1)
            p.translate(V(0,side*(floor+.5),0))
            cuts.append(p)
    return m.minus(base,*cuts)


def rounded_mark(x, z, w, h):
    k = min(w,h)*.28
    return [(x+k,z),(x+w-k,z),(x+w,z+k),(x+w,z+h-k),
            (x+w-k,z+h),(x+k,z+h),(x,z+h-k),(x,z+k)]


def tail():
    grooves = [rounded_mark(-7.17+j*1.04,3.51+k*.295,.887,.168)
               for k in range(3) for j in range(5)]
    top = stamp(tile(-7.61,-1.66,3.11,5.71,2.41,.255),grooves,1.055)
    return join(
        top,
        relief([(-7.75,5.37),(-7.50,5.83),(-7.15,5.76),(-6.59,.03),
                (-6.91,-.43),(-7.11,-.12),(-7.75,4.04)],2.70,.097),
        relief([(-7.36,3.40),(-6.99,.07),(-6.42,.15),(-4.43,2.02),
                (-2.52,2.12),(-2.35,3.33)],1.67,.108),
        relief([(-6.90,1.22),(-4.60,2.92),(-2.97,2.92),(-2.58,2.15),
                (-4.34,2.11),(-6.48,.23)],2.024,.084),
        tile(-6.98,-5.62,-.56,-.16,1.36,.095),
        band(-1.95,-.61,.937,4.47,.08),band(-1.53,-1.23,1.048,4.47,.062),
    )


def palm():
    pin = fillet(cyl(BAR_D/2,5.83,(0,0,-2.66)),.18,m.horizontal)
    pin.rotate(O,Y,RAKE)
    return join(
        pin, tile(-.37,2.30,2.16,3.23,3.255,.105),
        relief([(-1.10,3.27),(-.44,2.91),(.18,2.25),(3.55,2.25),
                (4.13,1.98),(6.06,2.03),(6.63,3.08),(6.63,5.79),
                (-.51,5.79),(-1.10,5.04)],2.96,.125),
        tile(-.94,6.57,3.32,3.57,3.115,.059),
        relief([(-.77,4.56),(-.59,4.13),(1.63,4.04),(1.91,4.36),
                (1.68,4.85),(-.57,4.87)],3.34,.126),
        relief([(2.77,4.04),(5.80,4.04),(6.02,4.30),(6.02,5.21),
                (5.78,5.44),(2.83,5.44),(2.58,5.12),(2.58,4.28)],3.14,.076),
        tile(2.77,5.84,4.22,5.25,3.265,.075),
        relief([(3.74,4.58),(3.93,5.23),(4.46,5.23),(4.29,4.58)],3.443,.064),
        tile(3.66,4.33,4.26,4.44,3.407,.042),
        dot(.32,2.99,.19,3.445),dot(1.24,2.81,.254,3.495),dot(3.09,2.99,.195,3.17),
    )


def crown():
    dimples = [tile(2.67+.413*j,2.96+.413*j,5.959,6.194,1.913,.054) for j in range(9)]
    return join(
        tile(-.72,6.52,5.56,6.064,2.29,.116),*dimples,
        relief([(-.48,5.88),(-.13,6.59),(.60,6.59),(.75,6.98),
                (1.80,6.98),(2.55,6.42),(2.55,5.93)],2.01,.096),
        tile(.37,2.04,6.61,7.33,1.70,.135),
        tile(.92,1.38,7.04,8.14,.965,.09),
        dot(1.15,8.12,.29,1.20),dot(.64,6.85,.41,2.38),dot(1.74,6.53,.18,2.18),
    )


def pendant():
    # Long, slightly swept outline. The dark parallel stripes are blind relief.
    lower = relief([(3.59,1.61),(3.82,-1.01),(4.43,-4.86),(7.36,-4.31),
                    (6.68,-.77),(6.47,1.72)],2.334,.096)
    lines = []
    for dx in (.0,.755,1.51):
        z = -4.23+dx*.18
        if dx == .755:
            z += .69
        lines.append([(4.09+dx,1.38),(4.25+dx,-.91),(4.78+dx,z),
                      (4.94+dx,z+.035),(4.426+dx,-.93),(4.26+dx,1.38)])
    lower = stamp(lower,lines,1.044)
    return join(
        lower,
        relief([(4.31,-4.68),(4.36,-4.98),(7.47,-4.40),(7.42,-4.10)],2.435,.046),
        relief([(3.35,1.03),(6.62,1.40),(6.57,3.52),(3.35,3.52)],3.045,.11),
        relief([(3.25,.96),(6.73,1.32),(6.72,1.54),(3.25,1.21)],3.22,.053),
        tile(3.57,6.33,1.88,3.18,3.151,.084),
        # A small off-white maker's mark, not a reproduction of any branding.
        tile(4.00,5.03,2.68,2.78,3.207,.020),
        tile(4.00,5.25,2.49,2.59,3.207,.020),
        tile(4.00,4.78,2.30,2.40,3.207,.020),
        tile(5.49,5.82,2.29,2.77,3.207,.024),
        tile(5.904,6.02,2.36,2.77,3.207,.022),
    )


def hanging_tab():
    # A single moulded surface with a round, blunt end and rolled relief.
    profile = [(0,-3.51),(.665,-3.51),(.751,-3.38),(.751,-2.93),(.857,-2.86)]
    for i in range(4):
        h = -2.82 + i*.291
        profile.extend([(.911,h),(.911,h+.135),(.852,h+.187),(.852,h+.235)])
    profile.extend([(.88,-1.597),(.743,1.655),(.824,1.921),(1.03,2.097),
                    (1.05,2.425),(.88,2.60),(0,2.60)])
    block = m.turned(profile)
    block.translate(V(13.63,0,0))
    return join(block,tile(12.39,14.91,2.12,2.96,2.612,.132),
                dot(12.944,2.484,.136,2.71))


def texture():
    ridges = [band(7.58+.586*j,8.059+.586*j,1.925-.009*j,4.55,.071) for j in range(13)]
    raised = [tile(7.69+.586*j,8.165+.586*j,6.30,6.706,1.87,.075) for j in range(12)]
    return join(
        band(6.43,15.54,1.576,4.55,.12),band(6.58,7.20,1.706,4.55,.079),
        band(7.265,7.55,1.746,4.55,.054),*ridges,
        tile(7.53,15.056,5.54,6.509,2.307,.117),*raised,
        tile(7.54,15.056,2.47,3.52,2.258,.121),
        band(15.13,15.57,1.66,4.55,.08),
    )


def crest():
    tri = relief([(15.42,4.23),(15.43,5.72),(17.08,8.24),(17.58,8.21),
                  (17.69,4.24)],1.374,.102)
    tri = stamp(tri,[[(15.84,5.53),(17.01,7.37),(17.19,7.39),
                      (17.22,5.25),(15.87,5.25)]],.475)
    return join(tri,
                tile(15.33,15.98,3.23,5.428,2.055,.122),
                tile(17.16,17.84,3.37,5.082,1.974,.117),
                relief([(15.25,5.68),(15.64,5.63),(17.41,8.04),
                        (17.31,8.303),(17.032,8.303)],1.693,.074),
                tile(17.24,17.69,5.03,8.287,1.67,.101),
                tile(15.26,17.65,4.92,5.325,1.69,.079))


def endcap():
    # Closed plastic at the very end as well. Painted stripes are raised.
    dots = [tile(25.82,26.94,z,z+.113,1.682,.036) for z in (4.22,4.767)]
    return join(
        band(15.21,25.47,.618,4.55,.079),
        band(17.73,18.17,.836,4.55,.071),
        band(18.06,20.08,.743,4.55,.093),band(21.17,23.77,.714,4.55,.076),
        band(24.72,25.02,.765,4.55,.062),band(25.115,25.48,.782,4.55,.062),
        band(25.36,27.25,.799,4.55,.086),band(25.48,25.713,.849,4.55,.047),
        band(27.028,27.25,.836,4.55,.05),*dots,
    )


def casting():
    shape = join(palm(),tail(),crown(),pendant(),texture(),hanging_tab(),crest(),endcap())
    if len(shape.Solids)!=1 or len(shape.Shells)!=1 or not shape.isValid():
        raise ValueError('Expected a single closed miniature')
    return shape.Solids[0]


def finish(face):
    x,y,z = face.CenterOfMass
    bb = face.BoundBox
    side = abs(y)
    if -7.2<x<-2 and 3.50<z<4.30 and abs(side-1.055)<.01:
        return 'shadow'
    if 3.9<x<6.91 and z<1.25 and abs(side-1.044)<.01:
        return 'shadow'
    if 15.7<x<17.32 and z>5.24 and side<.5:
        return 'shadow'
    if 3.96<x<6.04 and 2.27<z<2.80 and side>1.584:
        return 'print'
    if x< -1.56:
        if x< -7.43 or z<0 or (side<.94 and z<3.11):
            return 'rubber'
        return 'graphite' if 1.0<side<1.05 else 'coal'
    if x>25.35:
        return 'shadow' if 25.78<x<27.02 and side>.699 else 'rubber'
    if x>17.84:
        return 'ash' if 18.015<x<24.77 else 'coal'
    if x>15.25:
        return 'graphite' if z<4.8 else 'coal'
    if 12.3<x<15.12 and z<2.55:
        return 'rubber' if z< -1.61 or side>1.32 else 'coal'
    if x>6.56:
        if z>6.51 and 7.66<x<14.68 and side<.96:
            return 'graphite'
        if abs(z-4.55)>1.73 and abs(y)<1.16 and bb.XLength>2.5:
            return 'rubber'
        return 'graphite' if 7.57<x<15.105 else 'rubber'
    if 3.2<x and z<1.47:
        return 'coal' if z< -4.2 else 'graphite'
    if z<2.17 or z>5.8 or side>1.635:
        return 'coal'
    if 2.7<x<5.85 and 4.12<z<5.28 and side>1.605:
        return 'ash'
    return 'graphite'


BK35 = Edition('BK35',casting,finish,TINTS,RAKE,
               preset(14,-6,(-6,10,22,6),(14,4,72,49)),(9.75,0,2.0),(.39,-1,.21))


if __name__ == '__main__':
    publish(BK35)
