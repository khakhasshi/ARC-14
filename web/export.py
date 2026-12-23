"""Export local geometry, face colours and joint pivots from the published FCStd files."""
import FreeCAD as App
import MeshPart
import FreeCADGui as Gui
import json
import os
import sys
import traceback
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'design'))
import arc_document as rig
import arc_parts as parts


def mesh_data(obj, data):
    colors = np.rint(np.array(obj.ViewObject.DiffuseColor)[:, :3]*255).astype('uint8')
    mesh = MeshPart.meshFromShape(Shape=obj.Shape.cleaned(), LinearDeflection=.028,
                                  AngularDeflection=.34, Relative=False, Segments=True)
    v, f = mesh.Topology
    rgb = np.tile(colors[0], (len(f), 1))
    if len(colors) > 1:
        assert len(colors) == mesh.countSegments(), obj.Label
        for i, col in enumerate(colors):
            rgb[mesh.getSegment(i)] = col
    key = obj.Name
    data[key+'v'] = np.array([tuple(p) for p in v], np.float32)
    data[key+'f'] = np.array(f, np.int32)
    data[key+'c'] = rgb


def save(name, data, frames, parts, poses):
    path = ROOT / 'web' / '.work'
    path.mkdir(exist_ok=True)
    np.savez(path/(name+'.npz'), **data)
    (path/(name+'.json')).write_text(json.dumps(dict(frames=frames, parts=parts, poses=poses)))
    print(name, len(parts), 'parts', sum(len(data[k+'f']) for k, *_ in parts), 'triangles',
          file=sys.__stdout__, flush=True)


def props():
    data, models, poses = {}, [], {}
    catalog = json.loads((ROOT / 'design/gear.json').read_text())
    for code, info in catalog.items():
        native = ROOT / 'Arsenal' / f'{code}.FCStd'
        standalone = native.exists()
        doc = App.openDocument(str(native if standalone else ROOT / code / f'ARC14_{code}.FCStd'))
        obj = doc.getObject('Mini'+code)
        if standalone:
            obj.Placement = App.Placement(App.Vector(0,0,parts.GRIP_Z),
                App.Rotation(parts.X,90)*App.Rotation(parts.Y,-info['tilt']))
            poses[code] = list(rig.preset(10,-5,(-8,12,24,6),info.get('arm',[19,7,72,46])).values())
        else:
            assert obj.getParentGeoFeatureGroup().Name == 'WristR'
            poses[code] = [getattr(doc.Pose, k).Value for k in rig.KEYS]
        doc.recompute()
        # Shape includes the prop's local grip placement, without the arm transform.
        mesh_data(obj, data)
        models.append([obj.Name, 'WristR', code])
        App.closeDocument(doc.Name)
    save('gear', data, {'WristR':[None,[0]*3,[0]*3]}, models, poses)


def export(name, source):
    doc = App.openDocument(str(ROOT / source))
    doc.Pose.姿势 = 1
    doc.recompute()
    parts, data, frames = [], {}, {}
    for obj in doc.Objects:
        parent = obj.getParentGeoFeatureGroup()
        if obj.TypeId == 'App::Part' and not obj.Name.startswith('Styling'):
            frames[obj.Name] = [parent.Name if parent else None, list(obj.Placement.Base)]
        if not obj.isDerivedFrom('Part::Feature'):
            continue
        mode = 'all'
        if parent and parent.Name.startswith('Styling'):
            for tag, value in [('休养', 'rest'), ('巡行', 'field'), ('折凳', 'seat')]:
                if tag in parent.Label:
                    mode = value
            parent = parent.getParentGeoFeatureGroup()
        elif not obj.Visibility:
            continue
        mesh_data(obj, data)
        parts.append([obj.Name, parent.Name, mode])
    assert len(frames) == 15 and len(parts) == (21 if name == 'base' else 111), len(parts)
    doc.Pose.姿势 = rig.EXPLODED
    doc.recompute()
    for key, frame in frames.items():
        frame.append(list(doc.getObject(key).Placement.Base))
    save(name, data, frames, parts, [list(row.values()) for row in rig.POSES.values()])
    App.closeDocument(doc.Name)


def run():
    Gui.showMainWindow()
    props()
    if '--gear' not in sys.argv:
        export('base', 'ARC14.FCStd')
        export('dcu', 'DCU/ARC14_DCU.FCStd')


if __name__ == '__main__':
    try:
        run()
    except BaseException:
        traceback.print_exc(file=sys.__stdout__)
        sys.__stdout__.flush()
        os._exit(1)
    os._exit(0)
