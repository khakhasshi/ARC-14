"""Native FreeCAD pose rig, feature history and assembly tree for ARC-14."""
from dataclasses import dataclass

import FreeCAD as App

import arc_parts as m
from arc_parts import V, X, Y, Z, O


@dataclass
class Item:
    code: str
    kind: str
    name: str
    frame: object
    obj: object

    def placement(self):
        # Shape already includes the feature's own placement. Only compose
        # the parent joint frames here (the assembly contains no App::Links).
        transform = App.Placement()
        parent = self.frame
        while parent is not None:
            transform = parent.Placement.multiply(transform)
            parent = parent.getParentGeoFeatureGroup()
        return transform

    def world(self):
        shape = self.obj.Shape.copy()
        shape.Placement = self.placement().multiply(shape.Placement)
        return shape


# compact pose table: neck / waist, then L and R arm (swing, spread, elbow,
# wrist) and L and R leg (swing, spread, knee, ankle). Angles are in degrees.
ARM = ('肩前摆', '肩外展', '肘屈曲', '腕旋转')
LEG = ('髋前摆', '髋外展', '膝屈曲', '踝上勾')
KEYS = ['转头', '转腰'] + [s+k for row in (ARM, LEG) for s in '左右' for k in row]


def preset(neck=0, waist=0, la=(0,)*4, ra=(0,)*4, ll=(0,)*4, rl=(0,)*4):
    return dict(zip(KEYS, [neck, waist, *la, *ra, *ll, *rl]))


POSES = {
    '自由调节': preset(15, -5, (-7, 9, 32, -12), (9, 7, 16, 12)),
    '标准站立': preset(),
    '挥手': preset(10, 6, (90, 65, 88, 44), (-10, 7, 21, 7)),
    '坐姿': preset(-10, 0, (12, 9, 39, 34), (12, 9, 39, -34),
                 (90, 0, 90, 0), (90, 0, 90, 0)),
    '迈步': preset(-7, 12, (-42, 9, 20, 24), (24, 9, 62, -33),
                 (47, 0, 36, 3), (-19, 0, 31, 9)),
    '侧平举': preset(0, 0, (0, 90, 0, 0), (0, 90, 0, 0),
                  (0, 12, 0, 0), (0, 12, 0, 0)),
    '装配分解': preset(),
}
EXPLODED = list(POSES).index('装配分解')

NAMES = {
    'Head':     ('01', '空白头壳'),
    'Torso':    ('02', '胸腔 · 双肩球头'),
    'Pelvis':   ('03', '骨盆 · 双髋球头'),
    'UpperArm': ('04', '上臂'),
    'Forearm':  ('05', '前臂'),
    'Hand':     ('06', '握手夹'),
    'Thigh':    ('07', '大腿'),
    'Shin':     ('08', '小腿'),
    'Foot':     ('09', '脚掌'),
    'ElbowPin': ('10', '肘销'),
    'KneePin':  ('11', '膝销'),
    'AnklePin': ('12', '踝销'),
}

PALETTE = {
    'shell': 'EDEDE7', 'core': '294954', 'sea': '238787',
    'ceramic': 'F8F5EB', 'pin': 'F3983D', 'sole': '36616C',
}
FINISH = {
    'Head': 'ceramic', 'Torso': 'shell', 'Pelvis': 'core', 'UpperArm': 'shell',
    'Forearm': 'sea', 'Hand': 'core', 'Thigh': 'shell', 'Shin': 'sea', 'Foot': 'shell',
    'ElbowPin': 'pin', 'KneePin': 'pin', 'AnklePin': 'pin',
}


def color(kind):
    return tuple(n/255.0 for n in bytes.fromhex(PALETTE[FINISH[kind]]))


def controls(doc):
    p = doc.addObject('App::VarSet', 'Pose')
    p.Label = '01  动作控制  ·  在「数据」中选姿势'
    p.addProperty('App::PropertyEnumeration', '姿势', '01  动作',
                  '自由调节可编辑下方的角度。切换预设会保留自定义值。分解或平举后按 V、F 适配视图。')
    p.姿势 = list(POSES)
    p.姿势 = 0
    hints = {
        '转头': '绕颈柱转动。正值向人仔左侧。', '转腰': '骨盆以上整体转动。',
        '肩前摆': '肩球沿前后方向摆动；负值向后。', '肩外展': '上臂向侧面抬起，建议 0° 至 90°。',
        '肘屈曲': '前臂向前屈曲，建议 0° 至 90°。', '腕旋转': '绕前臂长轴旋转手夹。',
        '髋前摆': '大腿向前摆动；负值向后，坐姿为 90°。', '髋外展': '向外分腿，建议 0° 至 12°。',
        '膝屈曲': '小腿向后弯曲，建议 0° 至 90°。', '踝上勾': '正值抬脚尖，负值压脚尖，建议 ±20° 以内。',
    }
    groups = ['02  头颈与腰', '03  左臂', '04  右臂', '05  左腿', '06  右腿']
    for i, key in enumerate(KEYS):
        group = groups[0 if i < 2 else 1 + (i-2)//4]
        p.addProperty('App::PropertyAngle', key, group, '「自由调节」下生效。'+hints[key if i < 2 else key[1:]])
        setattr(p, key, POSES['自由调节'][key])
    fit = doc.addObject('App::VarSet', 'Fit')
    fit.Label = '02  接口尺寸  ·  直径 mm'
    for key, (size, tooltip) in m.FITS.items():
        fit.addProperty('App::PropertyLength', key, '01  试配微调', tooltip)
        setattr(fit, key, size)
    return p, fit


def angle_expr(key):
    body = '0 deg'
    for i, pose in reversed(list(enumerate(POSES.values()))):
        if i and pose[key]:
            body = f'Pose.姿势 == {i} ? {pose[key]} deg : ({body})'
    return f'(Pose.姿势 == 0 ? Pose.{key} : ({body}))'


def frame(parent, key, label, offset, turns=(), pull=(0,0,0)):
    frame = parent.newObject('App::Part', key)
    frame.Label = label
    frame.Placement = App.Placement(V(*offset), App.Rotation())
    if turns:
        expr = ' * '.join(f'rotation(vector({axis[0]}; {axis[1]}; {axis[2]}); {angle_expr(prop)})'
                         for axis, prop in turns)
        frame.setExpression('Placement.Rotation', expr)
    for i, coord in enumerate('xyz'):
        if pull[i]:
            frame.setExpression('Placement.Base.' + coord,
                                f'Pose.姿势 == {EXPLODED} ? {offset[i]+pull[i]:.6f} mm : {offset[i]:.6f} mm')
    if App.GuiUp:
        frame.Origin.ViewObject.ShowInTree = False
    return frame


def paint(obj, kind):
    if not App.GuiUp:
        return
    view = obj.ViewObject
    view.DisplayMode = 'Shaded'
    view.Deviation = 0.14
    view.AngularDeflection = 8.5
    view.ShapeColor = color(kind)
    view.LineWidth = 1.0
    view.LineColor = (0.12, 0.19, 0.23)


def set_design_license(doc):
    doc.CreatedBy = 'JIANGJINGZHE 江景哲'
    doc.License = 'CERN-OHL-S-2.0'
    doc.LicenseURL = 'https://spdx.org/licenses/CERN-OHL-S-2.0.html'


def build():
    doc = App.newDocument('ARC14')
    set_design_license(doc)
    doc.Label = 'ARC‑14  ·  弧点｜多关节积木素体'
    doc.Comment = '40.2 mm · 点选「动作控制」更换姿势或分解装配。所有尺寸为毫米。'
    pose, fit = controls(doc)
    root = doc.addObject('App::Part', 'Figure')
    root.Label = '03  弧点  ·  14 关节 / 21 件'
    if App.GuiUp:
        root.Origin.ViewObject.ShowInTree = False
    items, cache = [], {}
    recipes = m.recipes()

    def piece(kind, group, side=''):
        code, label = NAMES[kind]
        label = {'L':'左', 'R':'右', '':''}[side] + label
        code += side
        ident = kind + side
        stock, operations = recipes[kind]
        if kind not in cache:
            cache[kind] = stock()
        shape = cache[kind].copy()
        if side == 'R' and kind in ('Thigh','UpperArm','ElbowPin','KneePin','AnklePin'):
            shape.rotate(O, Z, 180)
        base = group.newObject('Part::Feature', ident + ('Stock' if operations else ''))
        base.Shape = shape
        base.Label = label + ' · 成形'
        for i, (action, param, origin, axis, length) in enumerate(operations):
            tool = group.newObject('Part::Cylinder', ident + 'Tool')
            tool.Label = label + ' · ' + param
            tool.Height = length
            tool.Placement = App.Placement(V(*origin), App.Rotation(Z,axis))
            tool.setExpression('Radius', f'Fit.{param} / 2')
            if action == 'add':
                # Find the top circle rather than assuming a kernel edge order.
                doc.recompute()
                edge = max(range(len(tool.Shape.Edges)), key=lambda j: tool.Shape.Edges[j].CenterOfMass.z)
                rim = group.newObject('Part::Fillet', 'LeadIn')
                rim.Label = '头顶 · 凸点导入圆角'
                rim.Base = tool
                rim.Edges = [(edge+1, 0.11, 0.11)]
                tool.Visibility = False
                tool = rim
            typ = 'Part::Fuse' if action == 'add' else 'Part::Cut'
            feature = group.newObject(typ, ident if i+1 == len(operations) else ident+'Stage')
            feature.Label = label + (' · 凸点' if action=='add' else ' · 穿孔')
            feature.Base, feature.Tool, feature.Refine = base, tool, True
            base.Visibility = tool.Visibility = False
            base = feature
        base.Label = code+'  '+label
        base.Visibility = True
        if kind.endswith('Pin'):
            shift = (1 if side == 'L' else -1) * 8.0
            base.setExpression('Placement.Base.x', f'Pose.姿势 == {EXPLODED} ? {shift} mm : 0 mm')
        items.append(Item(code, kind, label, group, base))

    piece('Pelvis', root)
    waist = frame(root, 'WaistPivot', '腰  ·  旋转', (0,0,m.WAIST),
                  [((0,0,1), '转腰')], (0,0,8.1))
    piece('Torso', waist)
    head = frame(waist, 'NeckPivot', '颈  ·  旋转', (0,0,m.NECK-m.WAIST),
                 [((0,0,1), '转头')], (0,0,9))
    piece('Head', head)
    for side, s, prefix in [('L',1,'左'), ('R',-1,'右')]:
        arm = frame(waist, 'Shoulder'+side, prefix+'肩  ·  球窝',
                    (s*m.SHOULDER_X,0,m.SHOULDER-m.WAIST),
                    [((-1,0,0), prefix+'肩前摆'), ((0,-s,0),prefix+'肩外展')], (s*11,0,0))
        piece('UpperArm', arm, side)
        fore = frame(arm, 'Elbow'+side, prefix+'肘  ·  铰链', (0,0,m.ELBOW-m.SHOULDER),
                     [((-1,0,0),prefix+'肘屈曲')], (0,0,-6.8))
        piece('Forearm', fore, side)
        piece('ElbowPin', fore, side)
        hand = frame(fore, 'Wrist'+side, prefix+'腕  ·  旋转', (0,0,m.WRIST-m.ELBOW),
                     [((0,0,1),prefix+'腕旋转')], (0,0,-5.5))
        piece('Hand', hand, side)
        thigh = frame(root, 'Hip'+side, prefix+'髋  ·  球窝', (s*m.PITCH/2,0,m.HIP),
                      [((-1,0,0),prefix+'髋前摆'), ((0,-s,0),prefix+'髋外展')], (s*6.9,0,0))
        piece('Thigh', thigh, side)
        shin = frame(thigh, 'Knee'+side, prefix+'膝  ·  铰链', (0,0,m.KNEE-m.HIP),
                     [((1,0,0),prefix+'膝屈曲')], (0,0,-7.0))
        piece('Shin', shin, side)
        piece('KneePin', shin, side)
        foot = frame(shin, 'Ankle'+side, prefix+'踝  ·  铰链', (0,0,m.ANKLE-m.KNEE),
                     [((-1,0,0),prefix+'踝上勾')], (0,0,-5.8))
        piece('Foot', foot, side)
        piece('AnklePin', foot, side)
    doc.recompute()
    for item in items:
        paint(item.obj, item.kind)
    return doc, pose, fit, sorted(items, key=lambda x: x.code)


def camera(doc):
    import FreeCADGui as Gui
    v = Gui.getDocument(doc.Name).activeView()
    v.setCameraType('Orthographic')
    z = V(0.49,-1.0,0.31)
    z.normalize()
    v.setCameraOrientation(App.Rotation(X, Z, z, 'ZYX'))
    v.fitAll()
    n = v.getCameraOrientation()
    cam = v.getCameraOrientation().multVec(Z) * 115 + V(0,0,20.15)
    aa = n.Axis
    v.setCamera('#Inventor V2.1 ascii\nOrthographicCamera {\n'
                f' position {cam.x} {cam.y} {cam.z}\n orientation {aa.x} {aa.y} {aa.z} {n.Angle}\n'
                ' nearDistance 2\n farDistance 250\n focalDistance 115\n height 48.6\n}\n')
