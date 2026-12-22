"""Export the rig, neutral STEP and individual calibrated STLs from FreeCAD.

Use the bundled FreeCAD Python interpreter. This program runs in its own
process. Inside the desktop FreeCAD app, use ARC14.FCMacro instead.
"""
import FreeCAD as App
import Mesh
import MeshPart
import Part

import json
import os
from pathlib import Path
import sys
import traceback

import arc_document as rig
import arc_parts as m

ROOT = Path(__file__).resolve().parents[1]
STL = ROOT/'STL'
WORK = Path(os.getenv('ARC_WORK', ROOT/'.arc_work'))


def log(*args):
    print(*args, file=sys.__stdout__, flush=True)


def mesh_for(shape):
    # Explicit absolute accuracy for all sizes, including the 1.60 mm pins.
    mesh = MeshPart.meshFromShape(Shape=shape.cleaned(), LinearDeflection=0.006,
                                 AngularDeflection=0.142, Relative=False)
    if (not mesh.isSolid() or mesh.countComponents() != 1 or mesh.hasNonManifolds()
            or mesh.hasNonUniformOrientedFacets() or mesh.hasSelfIntersections()
            or mesh.Volume <= 0):
        raise ValueError(f'Invalid print mesh: {mesh.CountFacets} faces; '
                         f'{len(mesh.getSelfIntersections())} intersections')
    return mesh


def print_file(mesh, name):
    copy = mesh.copy()
    copy.translate(0, 0, -copy.BoundBox.ZMin)
    copy.write(str(STL/(name+'.stl')))
    log(name, copy.CountFacets, 'triangles;', round(copy.Volume, 3), 'mm³')


def write_meshes(doc, pose, items):
    STL.mkdir(exist_ok=True)
    WORK.mkdir(exist_ok=True, parents=True)
    pose.姿势 = '标准站立'
    doc.recompute()
    neutral, names = {}, {}
    for i in items:
        shape = i.obj.Shape
        if len(shape.Solids) != 1 or not shape.isValid():
            raise ValueError('Invalid solid '+i.code)
        shape.check(True)
        mesh = mesh_for(shape)
        mesh.write(str(WORK/(i.code+'.stl')))
        neutral[i.code] = shape.Placement
        names[i.code] = i.kind
        # The two sides are manufactured from the same part. Turn the right
        # upper arm and thigh around their vertical axes when assembling.
        if not i.code.endswith('R'):
            count = sum(other.kind == i.kind for other in items)
            print_file(mesh, f'{i.code[:2]}_{i.kind}_x{count}')
    card = m.fit_card()
    card.check(True)
    print_file(mesh_for(card), '00_FitCard')
    data = {'parts': names, 'colors': rig.PALETTE, 'finish': rig.FINISH, 'poses': {}}
    for j, key in enumerate(rig.POSES):
        pose.姿势 = j
        doc.recompute()
        row = {}
        for i in items:
            move = i.placement().multiply(i.obj.Shape.Placement).multiply(neutral[i.code].inverse())
            row[i.code] = list(move.toMatrix().A)
        data['poses'][key] = row
    (WORK/'poses.json').write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    pose.姿势 = 0
    doc.recompute()
    write_tray()


def write_tray(stls=STL, path=None, include_head=True):
    """Separate 3MF objects, full BOM quantities, millimetres and Z=0."""
    plate = App.newDocument('ARC14Print')
    layout = {
        1: [(9,44)], 2: [(31,44)], 3: [(53,44)],
        4: [(6,30),(16,30)], 5: [(26,30),(36,30)], 6: [(46,30),(56,30)],
        7: [(6,17),(16,17)], 8: [(26,17),(36,17)], 9: [(46,17),(56,17)],
       10: [(6,6),(16,6)], 11: [(26,6),(36,6)], 12: [(46,6),(56,6)],
    }
    if not include_head:
        del layout[1]
    for num, xy in layout.items():
        source = next(stls.glob(f'{num:02}_*_x{len(xy)}.stl'))
        mesh = Mesh.Mesh(str(source))
        for j, (x,y) in enumerate(xy):
            part = plate.addObject('Mesh::Feature','Piece')
            part.Label = source.stem[:-3] + (('_L','_R')[j] if len(xy)==2 else '')
            part.Mesh = mesh
            rot = App.Rotation(m.Y, 90) if num >= 10 else App.Rotation()
            part.Placement = App.Placement(m.O,rot)
            bb = part.Mesh.BoundBox
            shift = m.V(x-bb.Center.x, y-bb.Center.y, -bb.ZMin)
            part.Placement = App.Placement(shift,rot)
    plate.recompute()
    for i, obj in enumerate(plate.Objects):
        assert abs(obj.Mesh.BoundBox.ZMin) < 1e-4
        assert not any(obj.Mesh.BoundBox.intersect(other.Mesh.BoundBox) for other in plate.Objects[:i])
    path = path or ROOT/'ARC14_Parts.3mf'
    Mesh.export(plate.Objects, str(path))
    log('3MF:', path, len(plate.Objects), 'parts')
    App.closeDocument(plate.Name)


def write_step(doc, pose, items):
    import ImportGui
    pose.姿势 = '标准站立'
    doc.recompute()
    tmp = App.newDocument('ARC14STEP')
    bodies = []
    for item in items:
        obj = tmp.addObject('Part::Feature', 'Component')
        obj.Shape = item.world()
        obj.Label = item.code + '_' + item.kind
        rig.paint(obj, item.kind)
        bodies.append(obj)
    tmp.recompute()
    path = ROOT/'ARC14.step'
    ImportGui.export(bodies, str(path))
    App.closeDocument(tmp.Name)
    App.setActiveDocument(doc.Name)
    pose.姿势 = 0
    doc.recompute()
    log('STEP:', path)


def desktop_files():
    import FreeCADGui as Gui
    Gui.showMainWindow()
    prefs = App.ParamGet('User parameter:BaseApp/Preferences/Document')
    preview = prefs.GetBool('SaveThumbnail', True)
    # Qt's offscreen platform has no GL context. A rendered thumbnail can be
    # embedded instead. Never write a black framebuffer into the document.
    prefs.SetBool('SaveThumbnail', False)
    try:
        doc, pose, fit, items = rig.build()
        write_step(doc, pose, items)
        rig.camera(doc)
        doc.recompute()
        assert len([o for o in doc.Objects if o.Visibility and o.isDerivedFrom('Part::Feature')]) == 21
        path = ROOT/'ARC14.FCStd'
        doc.saveAs(str(path))
        log('Saved:', path, path.stat().st_size, 'bytes')
    finally:
        prefs.SetBool('SaveThumbnail', preview)


if __name__ == '__main__':
    if '--tray' in sys.argv:
        write_tray()
    elif '--gui-files' in sys.argv:
        # The interpreter owns the offscreen Qt application. Quit this CLI
        # worker without starting a second (interactive) Qt event loop.
        try:
            desktop_files()
        except BaseException:
            traceback.print_exc(file=sys.__stdout__)
            sys.__stdout__.flush()
            os._exit(1)
        os._exit(0)
    else:
        doc, pose, fit, items = rig.build()
        write_meshes(doc, pose, items)
