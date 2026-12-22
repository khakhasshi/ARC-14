"""Render the FreeCAD parts and their exported joint matrices in Blender.

Run with Blender in background mode after publish.py. No geometry here
replaces a part of the CAD design. The only props are the studio surfaces.
"""
import bpy
from mathutils import Matrix, Vector
from math import radians, sin, cos
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
WORK = Path(os.getenv('ARC_WORK', ROOT/'.arc_work'))
DATA = json.loads((WORK/'poses.json').read_text(encoding='utf-8'))
PROP = DATA.get('prop','GC')
scn = bpy.context.scene
args = sys.argv[sys.argv.index('--')+1:]
shot = args[0]
width = int(args[1])
samples = int(args[2])


def linear(text):
    def inv(c):
        return c / 12.92 if c <= 0.04045 else ((c+0.055)/1.055)**2.4
    return tuple(inv(n/255.0) for n in bytes.fromhex(text)) + (1.0,)


def material(name, hexcolor, rough=0.29, coat=0.18, micro=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = linear(hexcolor)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['IOR'].default_value = 1.46
    bsdf.inputs['Coat Weight'].default_value = coat
    bsdf.inputs['Coat Roughness'].default_value = 0.24
    if micro:
        bevel = mat.node_tree.nodes.new('ShaderNodeBevel')
        bevel.samples = 4
        bevel.inputs['Radius'].default_value = 0.035
        mat.node_tree.links.new(bevel.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def lighting(name, pos, size, height, energy, hue, track=(0,0,18)):
    data = bpy.data.lights.new(name, type='AREA')
    data.energy = energy
    data.color = hue
    data.shape = 'RECTANGLE'
    data.size = size
    data.size_y = height
    obj = bpy.data.objects.new(name, data)
    scn.collection.objects.link(obj)
    obj.location = pos
    obj.rotation_euler = (Vector(track) - Vector(pos)).to_track_quat('-Z','Y').to_euler()
    return obj


def camera(w, h, target, tilt, azim=0.0):
    scn.render.resolution_x = width
    scn.render.resolution_y = int(round(width*h/w))
    scn.render.resolution_percentage = 100
    a, b = radians(tilt), radians(azim)
    axis = Vector((sin(b)*cos(a), -cos(a)*cos(b), sin(a)))
    cam_data = bpy.data.cameras.new('Orthographic')
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = max(w,h)
    cam_data.clip_start = 1
    cam_data.clip_end = 1500
    cam = bpy.data.objects.new('Camera',cam_data)
    scn.collection.objects.link(cam)
    cam.location = Vector(target) + axis * 210
    cam.rotation_euler = (-axis).to_track_quat('-Z', 'Y').to_euler()
    scn.camera = cam


def load():
    parts = {}
    for key, kind in DATA['parts'].items():
        bpy.ops.wm.stl_import(filepath=str(WORK/(key+'.stl')),use_scene_unit=False,
                              forward_axis='Y',up_axis='Z')
        obj = bpy.context.selected_objects[0]
        mesh = obj.data
        obj.name = key+'_'+kind
        mesh.polygons.foreach_set('use_smooth', [True]*len(mesh.polygons))
        mesh.set_sharp_from_angle(angle=radians(30.0))
        mesh.materials.clear()
        mesh.materials.append(MATS[DATA['finish'][kind]])
        if key == PROP and 'face_tints' in DATA:
            colors = DATA['face_tints']
            assert len(mesh.polygons) == len(colors)
            ids = {DATA['finish'][kind]:0}
            for tint in sorted(set(colors) - set(ids)):
                ids[tint] = len(mesh.materials)
                mesh.materials.append(MATS[tint])
            mesh.polygons.foreach_set('material_index',[ids[k] for k in colors])
        parts[key] = mesh
        bpy.data.objects.remove(obj,do_unlink=True)
    return parts


def figure(mode, x=0, y=0, turn=0, rest=True, keys=None):
    group = []
    data = DATA['poses'][mode]
    for code, mesh in PARTS.items():
        if keys and code not in keys:
            continue
        obj = bpy.data.objects.new(mode+'_'+code, mesh)
        scn.collection.objects.link(obj)
        mx = Matrix([data[code][j:j+4] for j in range(0,16,4)])
        obj.matrix_world = Matrix.Rotation(radians(turn),4,'Z') @ mx
        group.append(obj)
    floor_z = min((o.matrix_world @ v.co).z for o in group for v in o.data.vertices) if rest else 0
    for o in group:
        o.location += Vector((x,y,-floor_z))
    return group


def floor(color='C2D3D8'):
    bpy.ops.mesh.primitive_plane_add(size=2000,location=(0,0,-0.012))
    obj = bpy.context.object
    obj.name = 'Studio'
    obj.data.materials.append(material('Studio',color,0.80,0.0))


def seat(x, y, turn):
    ofs = Matrix.Rotation(radians(turn),4,'Z') @ Vector((0,4.55,3.4))
    bpy.ops.mesh.primitive_cube_add(size=1, location=Vector((x,y,0))+ofs)
    block = bpy.context.object
    block.dimensions = (17.0,12.0,6.80)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    block.rotation_euler.z = radians(turn)
    block.data.materials.append(material('Seat','D7E3E3',0.47,0.02))
    bevel = block.modifiers.new('Soft edge', type='BEVEL')
    bevel.width = 0.58
    bevel.segments = 6
    block.modifiers.new('Normals',type='WEIGHTED_NORMAL')


bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.engine='CYCLES'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='METAL'
    prefs.get_devices()
    if os.getenv('ARC_DEVICE','CPU') == 'METAL' and any(dev.type == 'METAL' for dev in prefs.devices):
        for dev in prefs.devices:
            dev.use = dev.type == 'METAL'
        scn.cycles.device = 'GPU'
except (TypeError, AttributeError):
    pass
scn.cycles.samples = samples
scn.cycles.use_denoising = True
scn.cycles.use_adaptive_sampling = True
scn.cycles.adaptive_threshold = 0.02
scn.cycles.max_bounces = 6
scn.cycles.diffuse_bounces = 3
scn.cycles.glossy_bounces = 3
scn.cycles.sample_clamp_indirect = 4.5
scn.render.image_settings.file_format = 'PNG'
scn.render.image_settings.color_mode = 'RGBA'
scn.render.image_settings.color_depth = '8'
scn.render.film_transparent = True
scn.view_settings.view_transform = 'AgX'
scn.view_settings.look = 'AgX - Medium High Contrast'
scn.view_settings.exposure = -0.35
world = bpy.data.worlds.new('Daylight')
scn.world = world
world.use_nodes = True
world.node_tree.nodes.get('Background').inputs['Color'].default_value = (0.88,0.93,1,1)
world.node_tree.nodes.get('Background').inputs['Strength'].default_value = 0.31
MATS = {k:material(k,h,0.285,0.19,True) for k,h in DATA['colors'].items()}
if PROP in DATA['parts']:
    for k in DATA.get('tints',('carbon','strap','inset','soft','plaque','edge','ink','dust')):
        mat = MATS[k]
        mat.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value = 0.45
        mat.node_tree.nodes.get('Principled BSDF').inputs['Coat Weight'].default_value = 0.04
        mat.node_tree.nodes.get('Bevel').inputs['Radius'].default_value = .018 if k!='ink' else .003
PARTS = load()

lighting('Silk',(-40,-43,72),42,38,83500,(1,.96,.9))
lighting('Window',(53,-12,40),24,50,19500,(.81,.91,1))
lighting('Strip',(27,42,59),55,20,76000,(.88,.96,1))
lighting('Bounce',(-8,-55,17),45,11,5300,(1,.97,.93))

if shot == 'hero':
    floor()
    figure('自由调节',turn=-32)
    camera(42,49,(0,0,20.4),15)
elif shot == 'poses':
    floor()
    figure('挥手',-37,0,12)
    figure('迈步',0,-3,-53)
    figure('坐姿',36.5,1,-49)
    seat(36.5,1,-49)
    camera(111,52,(0,0,19.0),12)
elif shot == 'exploded':
    figure('装配分解',rest=False)
    camera(68,78,(0,0,22),14,20)
elif shot == 'front':
    figure('标准站立')
    camera(30,44,(0,0,20.1),0)
elif shot == 'side':
    figure('标准站立')
    camera(14,44,(0,0,20.1),0,90)
elif shot == 'feet':
    figure('标准站立',keys=['09L','09R'])
    camera(20,15,(0,-.6,3),-57,18)
elif shot == 'head':
    figure('标准站立',keys=['01'])
    camera(17,15,(0,0,5.5),34,33)
elif shot == 'clip':
    figure('标准站立',keys=['06L'])
    camera(10,8,(9.78,0,3.5),15,28)
elif shot == 'cast':
    figure('single',keys=[PROP],rest=False)
    if PROP == 'BK':
        camera(37.6,17.1,(9.75,0,2.0),11,22)
    else:
        camera(39,16.8,(9.6,0,2.78),4,0)
elif shot == 'fitted':
    floor()
    figure('display',turn=-14)
    camera(43,49,(-3.7,0,19.9),11)
else:
    raise RuntimeError('Unknown view: '+shot)
scn.render.filepath = str(WORK/(shot+'.png'))
print(f'{shot}: {scn.cycles.device}, {width} px, {samples} samples', flush=True)
bpy.ops.render.render(write_still=True)
