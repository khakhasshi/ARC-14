"""A fixed, one-piece 35 mm plastic miniature for the ARC-14 toy.

The entire silhouette, including the raised artwork, is solid. Coordinates
are relative to the toy's round palm connector. No separate moving parts.
"""
import FreeCAD as App
import Part
import Mesh
import MeshPart

import json
import os
from dataclasses import dataclass
from pathlib import Path
import sys
import traceback
from typing import Callable

import arc_document as rig
import arc_parts as m
from arc_parts import V, X, Y, Z, O, cyl, fillet, join
from publish import log, mesh_for

ROOT = Path(__file__).resolve().parents[1]
WORK = Path(os.environ.get('ARC_WORK', ROOT/'.arc_work'))
BAR_D = 3.18
RAKE = 23.0
TINTS = {'carbon':'565550', 'soft':'383B3A', 'strap':'AC8759', 'edge':'6D564A',
         'inset':'24282A', 'plaque':'171B1F','ink':'F1EDE0', 'dust':'746B58'}


def relief(points, width, r):
    s = m.across_y(points, width)
    return s.makeChamfer(r, s.Edges)


def band(x1, x2, r, z=4.03, radius=0.09):
    s = cyl(r, x2-x1, (x1,0,z), X)
    return s.makeChamfer(radius, [e for e in s.Edges if e.BoundBox.XLength < 1e-6])


def tile(x1, x2, z1, z2, width, r=0.10):
    s = m.box(x1,-width/2,z1,x2-x1,width,z2-z1)
    return s.makeChamfer(r, s.Edges)


def dot(x, z, radius, width):
    return fillet(cyl(radius, width, (x,-width/2,z), Y), 0.055,
                  lambda e:e.BoundBox.YLength < 1e-6)


def inscription():
    """Tiny solid lettering on the toy's black label, drawn as polygons."""
    letters = {
        'F':[(0,0),(0,9),(5,9),(5,7),(2,7),(2,5.5),(4.2,5.5),(4.2,3.7),(2,3.7),(2,1)],
        'U':[(0,9),(2,8),(2,2.7),(2.6,2),(3.2,2.7),(3.2,9),(5.2,8),(5.2,1.8),(2.6,0),(0,1.8)],
        'C':[(5,7),(3.4,5.7),(2.7,6.7),(1.9,6),(1.9,3),(2.7,2.3),(3.4,3.3),(5,2),(2.6,0),(0,2),(0,7),(2.6,9)],
        'K':[(0,0),(0,8),(1.8,9),(1.8,5.5),(3.7,8.9),(5.3,8.1),(3.2,4.6),(5.4,.9),(3.7,.1),(1.8,3.7),(1.8,1)],
        'I':[(0,1),(0,8),(1,9),(2,8),(2,1),(1,0)],
        'N':[(0,0),(0,8),(1.5,9),(3.7,4.3),(3.7,9),(5.3,8),(5.3,1),(3.7,0),(1.6,4.7),(1.6,1)],
        '*':[(.2,0),(2,3.8),(0,3.8),(2.4,9),(5,9),(3,5.6),(5,5.6)],
        'R':[(0,0),(0,8),(2.65,9),(5,7.5),(5,5),(3.3,3.8),(5.4,1),(3.7,0),
             (1.8,3.6),(1.8,4.4),(3.2,5.7),(3.2,6.9),(1.5,6.9),(1.5,1)],
        'E':[(5,0),(1.2,0),(0,1.2),(0,7.8),(1.2,9),(5,9),(5,7.2),(1.9,7.2),
             (1.9,5.4),(4.2,5.4),(4.2,3.6),(1.9,3.6),(1.9,1.8),(5,1.8)],
    }
    x = -5.98
    out = []
    for char in 'FUCKIN*IRENE':
        if char=='*':
            x += .085
        glyph = letters[char]
        face = m.poly_face([(x+u*.052,-1.201,3.935+v*.058) for u,v in glyph])
        out.append(face.extrude(V(0,.085,0)))
        x += max(u for u,v in glyph)*.052 + (.158 if char=='*' else .075)
    return out


def casting():
    # Chunky silhouette and soft edges intended to read at minifigure size.
    left = join(
        relief([(-7.67,.91),(-4.55,2.29),(-2.74,2.31),(-2.74,3.45),(-7.66,3.62)],1.84,.14),
        tile(-7.90,-7.47,.74,5.06,2.36,.124),
        tile(-7.68,-1.50,3.04,4.92,2.14,.21),
        tile(-7.78,-6.08,4.73,5.15,1.27,.095),
        band(-1.88,-.75,.77),
        band(-1.51,-1.13,.836,radius=.071),
        relief([(-5.69,1.47),(-4.29,2.19),(-2.87,2.19),(-3.14,2.75),
                (-4.51,2.75),(-5.69,2.04)],2.03,.089),
        tile(-6.18,-1.82,3.73,4.65,2.326,.061), *inscription(),
    )
    # The socket in the toy's hand is 3.20 mm across and 3.32 mm deep.
    post = fillet(cyl(BAR_D/2,5.72,(0,0,-2.47)),.18,m.horizontal)
    post.rotate(O,Y,RAKE)
    middle = join(
        relief([(-1.04,2.79),(-.38,2.70),(.27,2.12),(3.59,2.12),(4.17,1.81),
                (6.61,2.07),(7.02,3.08),(7.02,5.15),(-.74,5.15),(-1.04,4.68)],2.87,.13),
        tile(-.27,2.78,2.06,3.38,3.255,.13),post,
        relief([(3.71,2.42),(3.77,.88),(6.66,1.36),(6.83,2.83)],3.03,.095),
        tile(-.84,3.33,3.26,3.47,3.04,.064),
        tile(3.29,6.70,2.91,4.63,3.107,.134),
        tile(3.39,6.58,3.85,4.44,3.234,.084),
        tile(3.41,4.69,3.02,3.68,3.238,.087),
        tile(4.87,6.54,3.02,3.68,3.238,.087),
        dot(.28,3.04,.25,3.353), dot(1.29,2.62,.176,3.354),dot(3.88,2.53,.237,3.125),
    )
    # Solid curved tab. Short, rounded mould lines are surface decoration.
    lower = relief([(3.9,1.47),(4.11,-.96),(4.65,-3.54),(7.22,-2.90),
                    (6.66,-.81),(6.42,1.83)],2.19,.105)
    emboss = []
    for dx in (0,.76,1.52):
        emboss.append(relief([(4.23+dx,1.40),(4.46+dx,-.97),(4.91+dx,-3.35+.235*dx),
                             (5.13+dx,-3.30+.235*dx),(4.68+dx,-.91),(4.45+dx,1.50)],2.334,.047))
    wrap = relief([(4.02,-1.32),(4.49,-3.23),(7.26,-2.56),(6.76,-.69)],2.52,.095)
    lower = join(lower,wrap,*emboss)
    # Filled bridge: a shallow panel on each side stands in for negative space.
    upper = join(
        relief([(.29,4.91),(1.42,6.53),(6.88,6.53),(6.88,4.92)],.86,.108),
        relief([(-.31,4.92),(.80,6.84),(1.88,6.84),(1.09,4.94)],1.95,.125),
        tile(.86,6.76,6.21,6.84,1.97,.141),
        tile(6.49,6.99,4.80,6.65,1.62,.15),
        dot(1.11,6.43,.38,2.19),tile(1.65,7.20,6.67,7.42,1.65,.10),
        band(1.59,7.40,.823,7.91,.08),
        band(1.96,2.59,1.045,7.91),band(5.28,5.91,1.045,7.91),
        band(6.32,6.72,.97,7.91),band(6.8,7.46,.973,7.91),
        tile(2.76,4.37,7.16,8.74,2.04,.104),dot(3.41,7.92,.375,2.32),
        tile(2.28,5.22,8.37,9.06,1.48,.095),
        relief([(4.31,6.31),(5.31,6.32),(5.21,8.49),(4.14,8.55)],2.15,.103),
    )
    # Tactile ribs and a closed, rounded tip. There are no internal cuts.
    ribs = [band(7.99+.525*j,8.435+.525*j,1.432-.004*j, radius=.062) for j in range(12)]
    right = join(
        band(6.69,14.31,1.15,radius=.085),
        band(7.10,7.78,1.256),band(13.88,14.14,1.315),*ribs,
        tile(7.94,14.08,3.95,4.12,2.905,.041),
        tile(10.97,14.26,4.64,5.60,1.50,.15),
        band(11.11,12.33,1.592,radius=.085),band(12.89,13.75,1.590,radius=.085),
        tile(11.11,12.33,4.55,5.81,1.853,.107),tile(12.89,13.75,4.55,5.81,1.85,.107),
        band(14.10,17.29,.664,radius=.075),
        tile(14.23,14.74,2.93,5.34,1.93,.088),
        relief([(14.13,4.21),(15.67,6.53),(16.23,6.53),(16.27,4.21)],.73,.105),
        relief([(13.98,4.57),(15.73,6.72),(16.17,6.72),(14.57,4.64)],1.135,.104),
        tile(15.78,16.28,3.09,6.69,1.422,.135),
        band(16.15,17.23,.882,radius=.077),
        band(17.10,27.10,.948,radius=.105),
    )
    shape = join(middle,left,lower,upper,right)
    if len(shape.Solids) != 1 or len(shape.Shells) != 1 or not shape.isValid():
        raise RuntimeError('The decorative moulding must form one closed solid')
    return shape.Solids[0]


def finish(face):
    x,y,z = face.CenterOfMass
    bb = face.BoundBox
    if bb.XMin > -6.20 and bb.XMax < -1.81 and bb.ZMin>3.70 and bb.ZMax<4.70:
        return 'ink' if bb.YMin < -1.18 else 'plaque'
    if ((bb.XMin > 11.09 and bb.XMax < 12.35) or (bb.XMin > 12.87 and bb.XMax < 13.77)
            or (bb.ZMax < -.65 and bb.ZMin < -1.15 and bb.YLength>2.38 and 4 < x < 7.3)
            or (4.10 < bb.XMin and bb.XMax < 5.35 and z>6.4 and abs(y)>1.03)):
        return 'strap'
    if bb.XMin>4 and bb.XMax<7.3 and -.69>z>-3.3 and abs(y)>1.15:
        return 'strap'
    if bb.XMin > 17.08:
        return 'edge'
    if (5.12 < z < 6.28 and 1.03 < x < 6.57 and abs(y) < .49) or (z > 7.1 and x > 7.45) or (14.6 < x < 15.85 and z > 4.40 and abs(y)<.42):
        return 'inset'
    if 3.2 < x < 6.71 and 2.93 < z < 4.68 and abs(y)>1.57:
        return 'inset' if z>3.8 else 'soft'
    if -7.46<x<-1.49 and z<4.91 or 2.26<x<5.23 and z>8.45:
        return 'dust'
    if x < -7.46 or z > 6.98 or 7.69 < x < 14.29 and z > 2.45 or z < 1.16 and x>3.0:
        return 'soft'
    return 'carbon'


@dataclass(frozen=True)
class Edition:
    """Settings shared by the 35 mm ARC-14 accessory collection."""
    code: str
    build: Callable
    tint: Callable
    palette: dict
    tilt: float
    pose: dict
    center: tuple
    direction: tuple

    @property
    def title(self):
        return self.code[:-2]+'-'+self.code[-2:]

    @property
    def out(self):
        return ROOT / self.code

    @property
    def key(self):
        return self.code[:-2]


GC35 = Edition('GC35',casting,finish,TINTS,RAKE,
               rig.preset(12,-5,(5,8,18,14),(10,5,78,47)),(9.6,0,2.83),(.20,-1,.19))


def accessory(doc, parent, shape, edition=GC35):
    obj = (parent.newObject if parent else doc.addObject)('Part::Feature','Mini'+edition.code)
    obj.Label = edition.title+'  ·  实心塑胶道具'
    obj.Shape = shape
    for key, value in [('总长',35.00),('握柱直径',BAR_D)]:
        obj.addProperty('App::PropertyLength',key,'人仔比例')
        setattr(obj,key,value)
        obj.setEditorMode(key,1)
    if App.GuiUp:
        v = obj.ViewObject
        v.DisplayMode = 'Shaded'
        v.Deviation = .085
        v.AngularDeflection = 6.0
        colors = {k:tuple(n/255 for n in bytes.fromhex(rgb)) for k,rgb in edition.palette.items()}
        v.ShapeColor = next(iter(colors.values()))
        v.DiffuseColor = [colors[edition.tint(face)] for face in shape.Faces]
    return obj


def with_figure(shape, edition=GC35):
    doc, pose, fit, pieces = rig.build()
    doc.Label = 'ARC-14  ·  '+edition.title+' 静态展示'
    doc.Figure.Label = '03  弧点  ·  含右手道具'
    for prop, angle in edition.pose.items():
        setattr(pose, prop, angle)
    prop = accessory(doc,doc.WristR,shape,edition)
    prop.Placement = App.Placement(V(0,0,m.GRIP_Z),App.Rotation(X,90)*App.Rotation(Y,-edition.tilt))
    doc.recompute()
    pieces.append(rig.Item(edition.key,edition.code,'实心道具',doc.WristR,prop))
    return doc,pieces


def check(shape, pieces):
    shape.check(True)
    mesh = mesh_for(shape)
    # A connected, closed, orientable triangulation with Euler number 2 has
    # neither a through-opening nor a second, internal shell.
    assert mesh.CountPoints - mesh.CountEdges + mesh.CountFacets == 2
    assert abs(shape.optimalBoundingBox().XLength - 35.0) < 1e-5
    log('Miniature:',shape.optimalBoundingBox(),len(shape.Solids),'solid;',
        len(shape.Shells),'shell;',mesh.CountFacets,'mesh faces')
    world = [(i.code,i.world()) for i in pieces]
    for n,(a,first) in enumerate(world):
        for b,second in world[n+1:]:
            if not first.BoundBox.intersect(second.BoundBox):
                continue
            volume = first.common(second).Volume
            if abs(volume)>1e-7:
                raise ValueError(f'Overlap {a}/{b}: {volume:.6f} mm³')
    hand = dict(world)['06R']
    gap = hand.distToShape(world[-1][1])[0]
    assert abs(gap - (m.FITS[m.GRIP_D][0] - BAR_D)/2) < .0001
    log('Display: 22 parts, no intersections. Palm radial gap:',round(gap,4),'mm')


def view(doc, center, direction, size):
    import FreeCADGui as Gui
    v = Gui.getDocument(doc.Name).activeView()
    z = V(*direction)
    z.normalize()
    r = App.Rotation(X,Z,z,'ZYX')
    eye = V(*center)+z*115
    a = r.Axis
    v.setCameraType('Orthographic')
    v.setCamera('#Inventor V2.1 ascii\nOrthographicCamera {\n'
                f' position {eye.x} {eye.y} {eye.z}\n orientation {a.x} {a.y} {a.z} {r.Angle}\n'
                f' nearDistance 2\n farDistance 250\n focalDistance 115\n height {size}\n}}\n')


def export_geometry(shape, pieces, edition=GC35):
    edition.out.mkdir(exist_ok=True)
    WORK.mkdir(exist_ok=True,parents=True)
    mesh = mesh_for(shape)
    mesh.rotate(1.5707963267948966,0,0)
    bb = mesh.BoundBox
    mesh.translate(-bb.XMin,-bb.YMin,-bb.ZMin)
    mesh.write(str(edition.out/(edition.code+'.stl')))
    printdoc = App.newDocument(edition.code+'Print')
    item = printdoc.addObject('Mesh::Feature',edition.code)
    item.Mesh = mesh
    printdoc.recompute()
    Mesh.export([item],str(edition.out/(edition.code+'.3mf')))
    App.closeDocument(printdoc.Name)
    base_tint = next(iter(edition.palette))
    data = {'parts':{}, 'poses':{'display':{},'single':{}}, 'finish':{**rig.FINISH,edition.code:base_tint},
            'colors':{**rig.PALETTE, **edition.palette},'prop':edition.key,'tints':list(edition.palette)}
    for i in pieces:
        data['parts'][i.code] = i.kind
        if i.kind == edition.code:
            tri = MeshPart.meshFromShape(Shape=shape.cleaned(),LinearDeflection=.006,
                                         AngularDeflection=.142, Relative=False,Segments=True)
            assert tri.countSegments()==len(shape.Faces)
            faces = [base_tint] * tri.CountFacets
            for idx,face in enumerate(shape.Faces):
                tint = edition.tint(face)
                for t in tri.getSegment(idx):
                    faces[t]=tint
            data['face_tints'] = faces
            matrix = i.placement().multiply(i.obj.Placement)
        else:
            tri = mesh_for(i.obj.Shape)
            matrix = i.placement()
        tri.write(str(WORK/(i.code+'.stl')))
        data['poses']['display'][i.code] = list(matrix.toMatrix().A)
        data['poses']['single'][i.code] = list(App.Matrix().A)
    (WORK/'poses.json').write_text(json.dumps(data),encoding='utf-8')


def desktop(edition=GC35):
    import FreeCADGui as Gui
    Gui.showMainWindow()
    import ImportGui
    edition.out.mkdir(exist_ok=True)
    prefs = App.ParamGet('User parameter:BaseApp/Preferences/Document')
    old = prefs.GetBool('SaveThumbnail',True)
    prefs.SetBool('SaveThumbnail',False)
    try:
        shape = edition.build()
        solo = App.newDocument(edition.code)
        rig.set_design_license(solo)
        obj = accessory(solo,None,shape,edition)
        solo.recompute()
        view(solo,edition.center,edition.direction,36.5)
        solo.saveAs(str(edition.out/(edition.code+'.FCStd')))
        ImportGui.export([obj],str(edition.out/(edition.code+'.step')))
        fig,pieces = with_figure(shape,edition)
        view(fig,(-4.2,-3.9,20.0),(.26,-1,.23),49.6)
        fig.saveAs(str(edition.out/('ARC14_'+edition.code+'.FCStd')))
        log('Saved desktop files in',edition.out)
    finally:
        prefs.SetBool('SaveThumbnail',old)


def publish(edition):
    if '--desktop' in sys.argv:
        try:
            desktop(edition)
        except BaseException:
            traceback.print_exc(file=sys.__stdout__)
            sys.__stdout__.flush()
            os._exit(1)
        os._exit(0)
    else:
        shape = edition.build()
        doc,pieces = with_figure(shape,edition)
        check(shape,pieces)
        export_geometry(shape,pieces,edition)


if __name__ == '__main__':
    publish(GC35)
