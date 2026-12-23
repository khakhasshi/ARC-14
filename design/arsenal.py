"""ARC-14 · one-piece, non-functional miniature accessories. All dimensions in mm."""
import FreeCAD as App
import os
import sys
import traceback
from pathlib import Path

import arc_document as rig
import arc_parts as m
from arc_parts import V, O, Y, cyl, fillet, join
from prop_gc35 import BAR_D, Edition, accessory, band, dot, relief, tile, view
from publish import mesh_for

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'Arsenal'
INKS = dict(iron='393D45', black='20232B', grey='646D78', tan='CC9956', brass='F6BF53',
            wood='A4492A', grain='E58347', ice='D7E1E2', teal='238F94', mint='52F4E0',
            olive='717747', moss='414D38', blue='303B68', orange='FF6435', white='FCF5DE')


def grip():
    post = fillet(cyl(BAR_D/2,5.9,(0,0,-2.66)),.18,m.horizontal)
    post.rotate(O,Y,18)
    return post


def stripe(x,z,w,h,depth,lean=.45):
    return relief([(x,z),(x+w,z),(x+w+lean,z+h),(x+lean,z+h)],depth,.054)


def fox():
    return [
        ('black',grip()),
        ('iron',tile(-.99,2.73,2.24,3.93,3.34,.11)),
        ('iron',relief([(-1.34,2.87),(-.45,2.32),(3.2,2.32),(4.04,3.24),
                        (11.84,3.24),(11.84,4.55),(-1.34,4.55)],3.16,.16)),
        ('tan',tile(-2.4,12.4,4.21,6.94,3.48,.31)),
        ('black',band(12.1,13.6,1.14,5.46)),
        ('orange',band(12.91,13.32,1.23,5.46,.065)),
        ('iron',tile(-1.32,.52,6.68,7.62,2.03,.14)),
        ('iron',tile(10.97,11.94,6.79,7.45,1.16,.1)),
        ('black',tile(6.2,10.45,2.32,3.58,2.59,.15)),
        ('grey',tile(5.7,9.8,5.12,6.28,3.65,.11)),
        ('iron',dot(2.62,3.33,.43,3.54)),
        *[('black',stripe(-1.38+i*.76,4.79,.37,1.61,3.65)) for i in range(5)],
        *[('iron',stripe(10.24+i*.62,4.83,.27,1.49,3.62,.23)) for i in range(3)]]


def swift():
    return [
        ('black',grip()), ('grey',tile(-5.7,.37,3.88,5.48,1.73)),
        ('black',tile(-6.1,-4.87,.41,6.12,2.59,.26)),
        ('iron',tile(-1.64,12.02,2.45,6.63,3.37,.29)),
        ('teal',relief([(4.25,3.44),(7.81,1.86),(11.83,1.86),(13.75,3.1),
                       (13.75,6.72),(5.34,6.72),(4.25,5.5)],3.87,.21)),
        ('black',band(12.8,18.9,1.18,4.69)), ('grey',band(13.47,16.4,1.39,4.69)),
        ('teal',band(17.22,17.81,1.31,4.69)),
        ('black',relief([(4.5,3.1),(7.34,3.1),(7.82,-1.29),(9.42,-4.63),
                         (6.85,-5.47),(4.95,-1.61)],2.47,.14)),
        ('teal',stripe(6.45,-4.83,2.68,.83,2.71,.35)),
        ('grey',tile(-.87,10.57,6.36,7.13,2.14,.11)),
        ('iron',tile(1.14,4.7,7,8.43,2.14,.19)),
        ('mint',tile(4.12,4.81,7.33,8.15,2.21,.09)),
        ('teal',dot(1.06,4.59,.68,3.59)),
        *[('black',stripe(6.15+i*1.12,4.06,.61,1.84,4.11)) for i in range(6)]]


def ember():
    return [
        ('black',grip()),
        ('wood',relief([(-8.45,.28),(-5.1,1.94),(-3.6,2.81),(.87,3.11),
                        (.87,5.26),(-8.45,4.84)],2.72,.23)),
        ('black',tile(-9,-8.03,.13,5.06,2.92,.12)),
        ('grain',relief([(-7.7,2.46),(-4.88,3.62),(-1.72,4.36),(-5.2,4.17)],2.87,.056)),
        ('iron',tile(-.68,7.57,2.27,5.86,3.22,.24)),
        ('black',tile(1.36,6.4,3.81,5.37,3.46,.13)),
        ('brass',tile(2.07,4.43,4.24,5.02,3.58,.09)),
        ('black',band(6.85,23,1.02,4.89)), ('grey',band(7.24,20.7,.89,3.13)),
        ('wood',tile(8.17,16.71,1.61,4.48,3.24,.32)),
        *[('grain',tile(8.71+i*.89,9.11+i*.89,1.55,4.53,3.41,.116)) for i in range(9)],
        ('iron',tile(19.69,20.56,2.53,5.7,2.37,.12)),
        ('orange',tile(21.81,22.52,5.64,6.42,.75,.103)),
        ('grey',dot(.38,3.78,.44,3.46))]


def frost():
    return [
        ('black',grip()),
        ('grey',tile(-.99,2.73,2.24,3.93,3.34,.11)),
        ('ice',relief([(-9.31,.63),(-6.02,2.57),(-3.26,2.74),(-1.75,2.61),
                       (7.5,2.31),(14.93,3.26),(14.93,5.57),(-9.31,5.57)],2.85,.19)),
        ('grey',tile(-10,-8.94,.32,5.68,3.18,.19)),
        ('iron',tile(-8.6,-3.38,5.37,6.27,2.65,.18)),
        ('black',tile(-.17,10.74,4.69,6.25,3.01,.14)),
        ('grey',tile(.4,7.61,6.1,7.22,1.87,.11)),
        ('black',band(-2.47,10.56,1.14,8.12)),
        ('grey',band(-3.13,-.37,1.52,8.12)),
        ('grey',band(7.51,11.32,1.68,8.12)),
        ('teal',band(10.32,10.95,1.76,8.12)),
        ('iron',dot(3.54,8.16,.96,3.19)),
        ('black',band(14.39,28.29,.73,4.51)),
        ('grey',band(25.8,29,1.1,4.51)),
        ('teal',band(25.19,25.96,.87,4.51)),
        ('iron',tile(4.05,7.24,.03,3.11,2.4,.16)),
        ('teal',stripe(1.96,3.27,.79,1.23,3.1)),
        *[('grey',tile(9.02+i*1.18,9.77+i*1.18,3.9,4.46,3.06,.09)) for i in range(5)]]


def rhino():
    return [
        ('black',grip()),
        ('olive',relief([(-7.94,.35),(-2.57,2.86),(1.24,3.29),(1.24,5.54),(-7.94,5.54)],2.91,.21)),
        ('black',tile(-8.5,-7.6,.23,5.54,3.12,.15)),
        ('iron',tile(-1.51,14.67,2.42,6.81,3.53,.24)),
        ('olive',tile(1.97,11.67,6.52,7.67,3.63,.19)),
        ('moss',tile(4.75,11.6,-3.36,3.12,4.32,.27)),
        ('olive',tile(5.42,10.77,-2.61,1.48,4.58,.22)),
        ('black',tile(4.48,11.87,1.72,2.77,4.72,.15)),
        *[('brass',tile(5.46+i*.91,6.09+i*.91,2.63,5.48,4.15,.14)) for i in range(6)],
        ('black',band(13.92,26.61,.95,5.04)),
        ('olive',band(13.37,20.17,1.88,5.04)),
        *[('moss',band(14.26+i*1.18,14.91+i*1.18,2.03,5.04)) for i in range(5)],
        ('grey',band(24.81,27.5,1.31,5.04)),
        ('black',tile(18.31,19.31,6.62,8.19,1.26,.13)),
        ('grey',tile(.13,2.54,6.44,7.93,1.91,.15)),
        ('grey',dot(1.12,4.65,.73,3.95))]


def nova():
    return [
        ('blue',grip()),
        ('white',relief([(-4.11,4.04),(-1.58,2.47),(6.37,2.47),(9.56,1.48),
                         (16.34,1.48),(18.68,4.27),(18.68,7.11),
                         (15.9,9.28),(6.48,9.28),(3.71,7.79),(-4.11,7.79)],3.94,.27)),
        ('blue',band(-5.8,-3.29,1.53,5.85)),
        ('orange',band(-6,-5.22,1.75,5.85)),
        ('blue',band(17.6,23,2.87,5.34)),
        ('mint',band(18.44,21.89,2.97,5.34)),
        ('orange',band(21.55,22.59,3.21,5.34)),
        ('blue',relief([(2.54,4.76),(5.48,3.52),(14.21,3.52),
                        (16.55,5.82),(14.54,7.64),(5.36,7.64)],4.24,.16)),
        ('teal',dot(5.75,5.57,1.91,4.55)),
        ('mint',dot(5.75,5.57,1.2,4.87)),
        *[('mint',stripe(8.45+i*1.45,4.57,.73,2.01,4.54,.76)) for i in range(4)],
        ('orange',stripe(-1.77,4.12,1.02,2.91,4.15,.99)),
        ('blue',tile(6.61,11.74,9.08,10.04,2.54,.13))]


COLLECTION = {'SL16':fox, 'PD25':swift, 'SG32':ember, 'LR39':frost, 'MG36':rhino, 'PX29':nova}


def make(code):
    pieces = COLLECTION[code]()
    shape = join(*(p for _,p in pieces))
    assert len(shape.Solids)==1 and shape.isValid(),code
    span = shape.optimalBoundingBox().XLength
    assert abs(span-int(code[2:])) < .001, (code,span)
    # Use each original relief's bounding box to locate its exposed faces after the union.
    sources = [(ink,part.BoundBox,part) for ink,part in reversed(pieces)]
    def tint(face):
        bb = face.BoundBox
        for ink,b,part in sources:
            if (bb.XMin>=b.XMin-.001 and bb.XMax<=b.XMax+.001 and
                bb.YMin>=b.YMin-.001 and bb.YMax<=b.YMax+.001 and
                bb.ZMin>=b.ZMin-.001 and bb.ZMax<=b.ZMax+.001 and
                part.isInside(face.Vertexes[0].Point,.001,True)):
                return ink
        return 'iron'
    return Edition(code,lambda:shape,tint,INKS,18,{},tuple(shape.BoundBox.Center),(.13,-1,.18))


def save(code):
    edition = make(code)
    shape = edition.build()
    mesh = mesh_for(shape)
    assert mesh.CountPoints-mesh.CountEdges+mesh.CountFacets==2
    OUT.mkdir(exist_ok=True)
    mesh.rotate(1.5707963267948966,0,0)
    bb = mesh.BoundBox
    mesh.translate(-bb.XMin,-bb.YMin,-bb.ZMin)
    mesh.write(str(OUT/(code+'.stl')))
    doc = App.newDocument(code)
    rig.set_design_license(doc)
    accessory(doc,None,shape,edition)
    doc.recompute()
    view(doc,edition.center,edition.direction,int(code[2:])*1.32)
    doc.saveAs(str(OUT/(code+'.FCStd')))
    App.closeDocument(doc.Name)
    print(code,mesh.CountFacets,'triangles, single closed solid',file=sys.__stdout__,flush=True)


def run():
    import FreeCADGui as Gui
    Gui.showMainWindow()
    prefs = App.ParamGet('User parameter:BaseApp/Preferences/Document')
    old = prefs.GetBool('SaveThumbnail',True)
    prefs.SetBool('SaveThumbnail',False)
    try:
        for key in sys.argv[1:] or COLLECTION:
            save(key)
    finally:
        prefs.SetBool('SaveThumbnail',old)


if __name__ == '__main__':
    try:
        run()
    except BaseException:
        traceback.print_exc(file=sys.__stdout__)
        sys.__stdout__.flush()
        os._exit(1)
    os._exit(0)
