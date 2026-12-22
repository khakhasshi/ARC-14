"""Use Blender's split normals for a compact, indexed, vertex-coloured web mesh."""
from pathlib import Path
import gzip
import json
import struct
import math
import sys

import bpy
import numpy as np

root = Path(__file__).resolve().parent


def pack(name):
    raw = np.load(root/'.work'/(name+'.npz'))
    meta = json.loads((root/'.work'/(name+'.json')).read_text())
    payload = bytearray()
    for part in meta['parts']:
        key = part[0]
        v, f, c = (raw[key+k] for k in 'vfc')
        mesh = bpy.data.meshes.new(key)
        mesh.from_pydata(v.tolist(), [], f.tolist())
        mesh.update()
        mesh.polygons.foreach_set('use_smooth', [True]*len(f))
        mesh.set_sharp_from_angle(angle=math.radians(32))
        normal = np.empty((f.size, 3), np.float32)
        mesh.corner_normals.foreach_get('vector', normal.ravel())
        bpy.data.meshes.remove(mesh)
        # Split at material boundaries and hard edges; all three streams share indices.
        attributes = np.column_stack((f.ravel(), np.rint(normal*127), np.repeat(c, 3, axis=0)))
        unique, indices = np.unique(attributes.astype('i4'), axis=0, return_inverse=True)
        assert len(unique) < 65536 and abs(v).max() < 32
        part.extend((len(unique), f.size))
        payload.extend(np.rint(v[unique[:, 0]]*1024).astype('<i2').tobytes())
        payload.extend(unique[:, 1:4].astype('i1').tobytes())
        payload.extend(unique[:, 4:7].astype('u1').tobytes())
        payload.extend(indices.astype('<u2').tobytes())
    meta.update(author='JIANGJINGZHE 江景哲', license='CERN-OHL-S-2.0',
                source='https://github.com/khakhasshi/ARC-14')
    header = json.dumps(meta, separators=(',', ':')).encode()
    header += b' '*(len(header) % 2)
    out = root.parent/'docs'/'assets'/(name+'.bin')
    out.write_bytes(gzip.compress(struct.pack('<I', len(header))+header+payload, compresslevel=7, mtime=0))
    print(out.name, out.stat().st_size)


for variant in (['gear'] if '--gear' in sys.argv else ['base', 'dcu', 'gear']):
    pack(variant)
