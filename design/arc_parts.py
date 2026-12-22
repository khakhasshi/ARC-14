"""ARC-14 — original 40.2 mm articulated blank. Modelled with the FreeCAD Part kernel.

All dimensions in mm. +X is the figure's left, -Y is the front, Z up.
All components are made in their own joint frame, looking forward at rest.
The radii below are *design* fits, not compensation for a particular process.
"""
from math import acos, asin, atan2, cos, hypot, sin

import FreeCAD as App
import Part

V = App.Vector
X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)
O = V(0, 0, 0)

# Kinematic datum planes
PITCH = 8.0
ANKLE, KNEE, HIP = 4.55, 9.82, 15.32
WAIST, SHOULDER, NECK = 20.04, 26.10, 29.55
WRIST, ELBOW = 15.44, 20.60
SHOULDER_X = 9.78
CROWN, STUD_H = 38.40, 1.80

# Ball, mouth and stem radii. The entry is narrower than the ball.
BALL_PLAY = 0.025
HIP_BALL, HIP_THROAT, HIP_STEM = 2.08, 1.94, 1.10
ARM_BALL, ARM_THROAT, ARM_STEM = 1.91, 1.77, 1.035
ARM_WIDTH, THIGH_WIDTH, SHIN_WIDTH = 5.28, 5.96, 5.64
PIN_R = 0.80
# radius, bead height (radial), peg length, flexure slot width
NECK_POST = (2.40, 0.135, 4.64, 0.58)
BELT_POST = (2.07, 0.145, 3.92, 0.54)
WRIST_POST = (1.105, 0.105, 2.27, 0.395)
TURN_PLAY = 0.035

# These diameters can also be modified natively in the FreeCAD file.
FITS = {
    '足底孔径': (4.86, '脚底的两个插孔。中心距固定为 8 mm。'),
    '头顶柱径': (4.80, '头顶空心凸点的外径。'),
    '握杆孔径': (3.20, '双手及头顶通用的 3.18 mm 杆孔，开口喉宽固定。'),
    '铰链孔径': (1.66, '肘、膝、踝共用的销孔。随附销杆直径 1.60 mm。'),
}
FOOT_D, STUD_D, GRIP_D, BORE_D = FITS.keys()


def box(x, y, z, dx, dy, dz):
    return Part.makeBox(dx, dy, dz, V(x, y, z))


def cyl(r, h, p, axis=Z):
    return Part.makeCylinder(r, h, V(*p), axis)


def cone(r1, r2, h, p, axis=Z):
    return Part.makeCone(r1, r2, h, V(*p), axis)


def sphere(r, p=(0, 0, 0)):
    return Part.makeSphere(r, V(*p))


def join(*shapes):
    return shapes[0].fuse(list(shapes[1:])).removeSplitter()


def minus(shape, *tools):
    return shape.cut(list(tools)).removeSplitter()


def fillet(shape, r, selector=None):
    if not r:
        return shape
    edges = [e for e in shape.Edges if selector is None or selector(e)]
    if not edges:
        raise ValueError('Empty fillet edge list')
    return shape.makeFillet(r, edges)


def planar_end(axis, value):
    return lambda e: (getattr(e.BoundBox, axis + 'Length') < 1e-5 and
                      abs(getattr(e.BoundBox, axis + 'Min') - value) < 1e-5)


def horizontal(e):
    return e.BoundBox.ZLength < 1e-5


def slab(w, d, bottom, top, r, rim=0.0, y=0.0, x=0.0):
    b = box(x - w / 2, y - d / 2, bottom, w, d, top - bottom)
    b = fillet(b, r, lambda e: not horizontal(e))
    return fillet(b, rim, horizontal)


def outline(w, d, z, r, y=0):
    """Rounded rectangle section with the same seam for each loft station."""
    a, b, t = w / 2, d / 2, r * 0.7071067811865476
    P = lambda i, j: V(i, j + y, z)
    corners = [
        (P(a - r, -b), P(a - r + t, -b + r - t), P(a, -b + r)),
        (P(a, b - r), P(a - r + t, b - r + t), P(a - r, b)),
        (P(-a + r, b), P(-a + r - t, b - r + t), P(-a, b - r)),
        (P(-a, -b + r), P(-a + r - t, -b + r - t), P(-a + r, -b)),
    ]
    edges = []
    for i, corner in enumerate(corners):
        edges.append(Part.makeLine(corners[i - 1][-1], corner[0]))
        edges.append(Part.Arc(*corner).toShape())
    return Part.Wire(edges)


def shell(stations, rim):
    out = Part.makeLoft([outline(*s) for s in stations], True, False, False, 3)
    return fillet(out, rim, horizontal)


def poly_face(points):
    ps = [V(*p) for p in points]
    return Part.Face(Part.makePolygon(ps + [ps[0]]))


def turned(profile):
    return poly_face([(r, 0, z) for r, z in profile]).revolve(O, Z, 360)


def across_x(points, width):
    return poly_face([(-width/2, y, z) for y, z in points]).extrude(V(width, 0, 0))


def across_y(points, depth):
    return poly_face([(x, -depth/2, z) for x, z in points]).extrude(V(0, depth, 0))


def split_post(spec, z):
    """Split collar snaps into the enlarged end of a blind socket."""
    r, bump, h, slit = spec
    lip = 0.34 if h > 3 else 0.23
    post = turned([(0, -0.32), (r, -0.32), (r, h - 3 * lip),
                   (r + bump, h - 1.7 * lip), (r + bump, h - lip),
                   (r - 0.11, h), (0, h)])
    start = 0.38 if h > 3 else 0.19
    slot = box(-slit/2, -r - 1, start, slit, 2*r + 2, h + 1)
    end = cyl(slit/2, 2*r + 2, (0, -r - 1, start), Y)
    p = minus(post, slot, end)
    p.translate(V(0, 0, z))
    return p


def post_socket(spec, z=0):
    r, bump, h, _ = spec
    r += TURN_PLAY
    lip = 0.34 if h > 3 else 0.23
    b = turned([(0, -0.46), (r+0.16, -0.46), (r+0.16, 0), (r, 0.16),
                (r, h - 3*lip - 0.10), (r + bump, h - 1.7*lip - 0.10),
                (r + bump, h + 0.10), (0, h + 0.10)])
    b.translate(V(0, 0, z))
    return b


def fork_blank(length, rt, rb, width, rounding):
    """Two circular ends with common external tangents, filleted cheeks."""
    a = asin((rb - rt) / length)
    y1, z1 = rt * cos(a), rt * sin(a)
    y2, z2 = rb * cos(a), rb * sin(a) - length
    P = lambda y, z: V(-width/2, y, z)
    edge = [Part.Arc(P(y1, z1), P(0, rt), P(-y1, z1)).toShape(),
            Part.makeLine(P(-y1, z1), P(-y2, z2)),
            Part.Arc(P(-y2, z2), P(0, -length-rb), P(y2, z2)).toShape(),
            Part.makeLine(P(y2, z2), P(y1, z1))]
    s = Part.Face(Part.Wire(edge)).extrude(V(width, 0, 0))
    return fillet(s, rounding, lambda e: e.BoundBox.XLength < 1e-6)


def yoke_slot(half_width, top):
    # Small root radius to avoid a sharp corner above the moving tongue.
    slot = box(-half_width, -6, -12, 2*half_width, 12, 12+top)
    return fillet(slot, 0.10, lambda e: e.BoundBox.YLength > 1 and abs(e.CenterOfMass.z-top) < 1e-5)


def knuckle(width, radius, tail, tail_width, tip=0):
    """Single rounded hinge eye; tail points into the distal component."""
    t = tail_width/2
    a = acos(radius / hypot(t, tail)) - atan2(tail, t)
    p, q = radius*cos(a), radius*sin(a)
    P = lambda y, z: V(-width/2, y, z + tip)
    profile = [Part.Arc(P(p, q), P(0, radius), P(-p, q)).toShape(),
               Part.makeLine(P(-p, q), P(-t, -tail)),
               Part.makeLine(P(-t, -tail), P(t, -tail)),
               Part.makeLine(P(t, -tail), P(p, q))]
    eye = Part.Face(Part.Wire(profile)).extrude(V(width, 0, 0))
    return fillet(eye, 0.15, lambda e: e.BoundBox.XLength < 1e-6 and e.CenterOfMass.z > tip)


def ball_socket(blank, radius, throat, is_arm):
    # Split cup: the stem enters from the medial side. The shoulder has a
    # second, rounded slot over the top so the arm can also lift sideways.
    core = sphere(radius + BALL_PLAY)
    seat = cyl(throat, 4.60, (-4.60, 0, 0), X)
    if is_arm:
        clear = ARM_STEM + 0.14
        vents = [box(-5, -clear, 0, 5, 2*clear, 5), cyl(clear, 5, (0, 0, 0))]
    else:
        vents = [box(-5, -0.25, 0, 5.02, 0.50, 5), cyl(0.25, 5, (0.02, 0, 0))]
    return minus(blank, core, seat, *vents)


def hinge_pin(width):
    """1.6 mm pin, radiused thumb flange, split return barb at the inboard end."""
    w = width/2 + 0.065
    p = turned([(0, -w-0.49), (0.70, -w-0.49), (0.935, -w-0.17),
                (0.935, -w-0.07), (PIN_R, -w), (PIN_R, w),
                (1.16, w), (1.16, w+0.30), (1.04, w+0.43), (0, w+0.43)])
    gap = box(-0.18, -2, -w-0.65, 0.36, 4, 3.12)
    root = cyl(0.18, 4, (0, -2, -w+2.47), Y)
    dimple = cone(0.46, 0.59, 0.18, (0, 0, w+0.325))
    p = minus(p, gap, root, dimple)
    p.rotate(O, Y, 90)
    return p


def head():
    # Soft square crown, wider across the temples than from chin to nape.
    h = CROWN - NECK
    body = shell([(10.84, 9.53, 0, 3.70, -0.06),
                  (11.88, 10.31, 2.60, 3.96, -0.10),
                  (12.02, 10.45, 6.18, 4.03, 0.0),
                  (11.60, 10.01, h, 3.84, 0.05)], 1.48)
    return minus(body, post_socket(NECK_POST))


def torso(neck_mount=None):
    sh = SHOULDER - WAIST
    ht = NECK - WAIST
    b = shell([(10.58, 6.85, 0, 2.20), (10.98, 7.30, 2.43, 2.05, -0.04),
               (12.64, 7.97, 5.92, 2.17, -0.15),
               (12.53, 7.56, 7.30, 2.31, -0.10),
               (10.20, 6.60, ht - 0.72, 2.41)], 0.52)
    if neck_mount is None:
        neck = fillet(cyl(3.05, 0.88, (0, 0, ht-0.96)), 0.13, horizontal)
        neck_mount = join(neck, split_post(NECK_POST, ht))
    shoulders = [cyl(ARM_STEM, SHOULDER_X*2, (-SHOULDER_X, 0, sh), X)]
    shoulders.extend(sphere(ARM_BALL, (s*SHOULDER_X, 0, sh)) for s in (-1, 1))
    b = join(b, neck_mount, *shoulders)
    return minus(b, post_socket(BELT_POST))


def pelvis(post_spec=BELT_POST):
    belt = slab(12.42, 7.21, 18.90, WAIST - 0.19, 2.32, 0.24)
    seat = cyl(3.07, 0.40, (0, 0, WAIST - 0.48))
    mid = slab(1.89, 4.35, HIP-1.73, 19.25, 0.69, 0.39)
    bar = cyl(HIP_STEM, PITCH, (-PITCH/2, 0, HIP), X)
    balls = [sphere(HIP_BALL, (s*PITCH/2, 0, HIP)) for s in (-1, 1)]
    return join(belt, mid, seat, split_post(post_spec, WAIST), bar, *balls)


def upper_arm():
    b = fork_blank(SHOULDER - ELBOW, 2.81, 1.96, ARM_WIDTH, 0.79)
    b = minus(b, yoke_slot(1.265, ELBOW - SHOULDER + 2.025))
    return ball_socket(b, ARM_BALL, ARM_THROAT, True)


def forearm():
    wrist = WRIST - ELBOW
    cuff = slab(4.62, 4.20, wrist, -2.37, 1.50, 0.36)
    tongue = knuckle(2.30, 1.80, 2.75, 3.20)
    return minus(join(cuff, tongue), post_socket(WRIST_POST, wrist))


HAND_Y = 3.32
GRIP_Z = -2.94


def hand(post_spec=WRIST_POST):
    grip = cyl(2.46, HAND_Y, (0, -HAND_Y/2, GRIP_Z), Y)
    stub = fillet(cyl(1.54, 1.28, (0, 0, -1.36)), 0.12, horizontal)
    # Entry ramp and curved tips for the C-clip. Its bore is cut later so
    # the user can tune the bar fit in the saved document.
    mouth = across_y([(-2.25, -6.0), (2.25, -6.0), (1.415, -4.12),
                      (1.415, -2.94), (-1.415, -2.94), (-1.415, -4.12)], 6)
    grip = minus(grip, mouth)
    grip = fillet(grip, 0.26, lambda e: e.BoundBox.YLength > 2 and e.CenterOfMass.z < -4.0)
    return join(grip, stub, split_post(post_spec, 0))


def thigh():
    knee = KNEE - HIP
    b = fork_blank(-knee, 3.02, 2.25, THIGH_WIDTH, 1.07)
    # Inner bevel leaves room for leg abduction without widening the stance.
    bevel = across_y([(-5, -5), (-3.37, -5), (-1.75, 4), (-5, 4)], 10)
    b = minus(b, bevel, yoke_slot(1.44, knee + 2.24))
    return ball_socket(b, HIP_BALL, HIP_THROAT, False)


def shin():
    ankle = ANKLE - KNEE
    w, rt, rb = SHIN_WIDTH, 2.36, 1.72
    height = -2.62 - ankle
    angle = atan2(height, rt) - acos(rb / hypot(rt, height))
    y, z = rb * cos(angle), rb * sin(angle) + ankle
    P = lambda a, b: V(-w/2, a, b)
    section = [Part.Arc(P(-y, z), P(0, ankle-rb), P(y, z)).toShape(),
               Part.makeLine(P(y, z), P(rt, -2.62)),
               Part.makeLine(P(rt, -2.62), P(-rt, -2.62)),
               Part.makeLine(P(-rt, -2.62), P(-y, z))]
    calf = Part.Face(Part.Wire(section)).extrude(V(w, 0, 0))
    calf = fillet(calf, 0.43, lambda e: (e.BoundBox.XLength < 1e-6 or
                                        abs(e.CenterOfMass.z + 2.62) < 1e-6))
    eye = knuckle(2.64, 2.035, 3.02, 3.74)
    return minus(join(calf, eye), yoke_slot(1.425, ankle + 1.845))


def foot():
    bottom = -ANKLE
    sole = slab(7.02, 8.42, bottom, bottom + 0.76, 1.44, 0.16, -0.58)
    instep = slab(6.81, 8.12, bottom + 0.52, bottom + 2.68, 1.33, 0.49, -0.58)
    tongue = knuckle(2.60, 1.62, 2.22, 3.04)
    lead = cone(2.65, 2.35, 0.30, (0, 0, bottom-0.035))
    return minus(join(sole, instep, tongue), lead)


# Stock solids and their dynamic cylinder operations. Each printable part is
# a single solid. Pin placement is handled by the joint frames, not by the STL.
def bore(z):
    return ('cut', BORE_D, (-4.0, 0, z), X, 8.0)


def recipes():
    return {
        'Head': (head, [('add', STUD_D, (0, 0, CROWN-NECK-0.22), Z, STUD_H+0.22),
                        ('cut', GRIP_D, (0, 0, CROWN-NECK-2.25), Z, 4.5)]),
        'Torso': (torso, []),
        'Pelvis': (pelvis, []),
        'UpperArm': (upper_arm, [bore(ELBOW-SHOULDER)]),
        'Forearm': (forearm, [bore(0)]),
        'Hand': (hand, [('cut', GRIP_D, (0, -3, GRIP_Z), Y, 6.0)]),
        'Thigh': (thigh, [bore(KNEE-HIP)]),
        'Shin': (shin, [bore(0), bore(ANKLE-KNEE)]),
        'Foot': (foot, [bore(0), ('cut', FOOT_D, (0, 0, -ANKLE-0.2), Z, 2.18)]),
        'ElbowPin': (lambda: hinge_pin(ARM_WIDTH), []),
        'KneePin': (lambda: hinge_pin(THIGH_WIDTH), []),
        'AnklePin': (lambda: hinge_pin(SHIN_WIDTH), []),
    }


def fit_card():
    """A notched 3-column test coupon. The small column is at the bevel."""
    base = slab(23.80, 14.0, 0, 3.20, 1.45, 0.18)
    notch = poly_face([(-16, -9, -1), (-7.0, -9, -1), (-16, 0, -1)]).extrude(V(0,0,6))
    holes, bosses = [notch], []
    for i in (-1, 0, 1):
        x = i*PITCH
        bosses.append(cyl((4.8 + i*0.05)/2, 2.0, (x, 2.95, 3.0)))
        holes.append(cyl((4.86 + i*0.06)/2, 2.18, (x, 2.95, -0.2)))
        holes.append(cyl((3.20 + i*0.06)/2, 4, (x-1.36, -3.35, -0.34)))
        holes.append(cyl((1.66 + i*0.06)/2, 4, (x+1.89, -3.35, -0.34)))
    return minus(join(base, *bosses), *holes)
