"""Blender BVH checks for the five assembled poses against the local web mesh exports."""
import json
import math
from pathlib import Path

import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

root = Path(__file__).resolve().parents[1]
work = root/'web'/'.work'
catalog = json.loads((root/'design'/'gear.json').read_text())
holds = json.loads((work/'gear.json').read_text())['poses']


def geometry(name):
    with np.load(work/(name+'.npz')) as data:
        return {key[:-1]:(data[key],data[key[:-1]+'f'].tolist())
                for key in data.files if key.endswith('v')}


def bvh(mesh, matrix):
    v,f = mesh
    m = np.asarray(matrix)
    return BVHTree.FromPolygons((v@m[:3,:3].T+m[:3,3]).tolist(), f, all_triangles=True)


def rotate(axis, deg):
    return Matrix.Rotation(math.radians(deg),4,axis)


def pose(frames, a):
    rotations = {'NeckPivot':rotate('Z',a[0]),'WaistPivot':rotate('Z',a[1])}
    for side,j,s in [('L',2,-1),('R',6,1)]:
        rotations['Shoulder'+side] = rotate('X',-a[j])@rotate('Y',s*a[j+1])
        rotations['Elbow'+side] = rotate('X',-a[j+2])
        rotations['Wrist'+side] = rotate('Z',a[j+3])
        j += 8
        rotations['Hip'+side] = rotate('X',-a[j])@rotate('Y',s*a[j+1])
        rotations['Knee'+side] = rotate('X',a[j+2])
        rotations['Ankle'+side] = rotate('X',-a[j+3])
    result = {None:Matrix.Identity(4)}
    for key,(parent,t,_) in frames.items():
        result[key] = result[parent]@Matrix.Translation(t)@rotations.get(key,Matrix.Identity(4))
    return result


props = geometry('gear')
assert set(holds)==set(catalog)
problems = []
for name in ['base','dcu']:
    body = geometry(name)
    data = json.loads((work/(name+'.json')).read_text())
    for code,hold in holds.items():
        for i,standard in enumerate(data['poses'][1:6],1):
            a = list(hold if i==1 else standard)
            if i==5:
                a[9] = hold[9]
            else:
                a[6:10] = catalog[code].get('seated',hold[6:10]) if i==3 else hold[6:10]
            frames = pose(data['frames'],a)
            probe = bvh(props['Mini'+code],frames['WristR'])
            # Check both outfits together; the stool is only visible when seated.
            for key,parent,mode in data['parts']:
                if mode=='seat' and i!=3:
                    continue
                if probe.overlap(bvh(body[key],frames[parent])):
                    problems.append((name,code,i,key))
print('Accessory intersections:',problems)
assert not problems
