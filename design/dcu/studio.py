"""Studio views of the H1 samples; all meshes and joint frames come from FreeCAD."""
import json,os,sys
from pathlib import Path
from math import radians,sin,cos

import bpy
from mathutils import Matrix,Vector
import numpy as np

work=Path(os.environ['ARC_WORK'])
out=Path(__file__).resolve().parents[2]/'DCU'
data=json.loads((work/'scene.json').read_text(encoding='utf-8'))
geometry=np.load(work/'meshes.npz')
args=sys.argv[sys.argv.index('--')+1:]
shot,width,samples=args[0],int(args[1]),int(args[2])
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.name='ARC-14  /  Desert study'
scene['Author']='JIANGJINGZHE 江景哲'
scene['License']='CC-BY-SA-4.0'
scene['Source']='https://github.com/khakhasshi/ARC-14'
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=.001
scene.unit_settings.length_unit='MILLIMETERS'
scene.render.engine='CYCLES'
scene.cycles.samples=samples
scene.cycles.use_denoising=True
scene.cycles.adaptive_threshold=.014
scene.cycles.max_bounces=6
scene.cycles.diffuse_bounces=3
scene.cycles.glossy_bounces=3
scene.cycles.sample_clamp_indirect=4
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.render.use_stamp_filename=False
scene.render.resolution_percentage=100
scene.render.resolution_x=width
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=-.16
scene.world=bpy.data.worlds.new('Parchment daylight')
scene.world.use_nodes=True
sky=scene.world.node_tree.nodes.get('Background')
sky.inputs['Color'].default_value=(.86,.91,1.,1.)
sky.inputs['Strength'].default_value=.35


def color(hexcode):
    def value(x):return ((x+.055)/1.055)**2.4 if x>.04045 else x/12.92
    return tuple(value(n/255) for n in bytes.fromhex(hexcode))+(1,)


def material(name,base):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.diffuse_color=color(base)
    nodes=m.node_tree.nodes
    bsdf=nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value=m.diffuse_color
    is_wrap=name in ('gauze','gauzeEdge','gauzeShade','cot','pad','adhesive','patch')
    metal=name in ('metal','brass')
    rough=.56 if is_wrap else .315
    if name in ('ink','glint','face','ear'):rough=.26
    if name in ('sand','sage','earth','hair'):rough=.395
    if name in ('floor',):rough=.82
    bsdf.inputs['Roughness'].default_value=rough
    bsdf.inputs['Metallic'].default_value=.45 if metal else 0
    bsdf.inputs['IOR'].default_value=1.46
    bsdf.inputs['Coat Weight'].default_value=.00 if is_wrap or name=='floor' else .07 if name in ('sand','sage','earth','hair') else .155
    bsdf.inputs['Coat Roughness'].default_value=.24
    if is_wrap:
        tex=nodes.new('ShaderNodeTexCoord');tex.location=(-800,-80)
        noise=nodes.new('ShaderNodeTexNoise');noise.location=(-590,-80)
        noise.inputs['Scale'].default_value=14
        noise.inputs['Detail'].default_value=1
        bump=nodes.new('ShaderNodeBump');bump.location=(-340,-80)
        bump.inputs['Strength'].default_value=.31
        bump.inputs['Distance'].default_value=.032
        m.node_tree.links.new(tex.outputs['Object'],noise.inputs['Vector'])
        m.node_tree.links.new(noise.outputs['Fac'],bump.inputs['Height'])
        m.node_tree.links.new(bump.outputs['Normal'],bsdf.inputs['Normal'])
    return m


palette=list(data['inks'])
mats=[material(k,v) for k,v in data['inks'].items()]
cache={}


def collection(title):
    c=bpy.data.collections.new(title);scene.collection.children.link(c)
    return c


def asset(ref):
    key=ref['id']
    if key in cache:return cache[key]
    mesh=bpy.data.meshes.new(key+' · '+ref['label'])
    v=geometry[key+'_p'];f=geometry[key+'_f'];idx=geometry[key+'_c']
    mesh.from_pydata(v.tolist(),[],f.tolist())
    mesh.update()
    mesh.polygons.foreach_set('use_smooth',[True]*len(mesh.polygons))
    mesh.set_sharp_from_angle(angle=radians(29))
    chosen,local=np.unique(idx,return_inverse=True)
    for k in chosen:mesh.materials.append(mats[int(k)])
    mesh.polygons.foreach_set('material_index',local.astype(np.int32))
    cache[key]=mesh
    return mesh


def character(pose,x,y,turn):
    rest=pose=='rest'
    group=collection('B   /   休养' if rest else 'A   /   巡行')
    prefix='B · ' if rest else 'A · '
    frames={}
    for name in data['tree']:
        obj=bpy.data.objects.new(prefix+name,None)
        obj.empty_display_type='PLAIN_AXES';obj.empty_display_size=.32
        group.objects.link(obj);frames[name]=obj
    for name,parent in data['tree'].items():
        mx=data['poses'][pose][name]
        matrix=Matrix([mx[i:i+4] for i in range(0,16,4)])
        if parent:frames[name].parent=frames[parent]
        else:matrix=Matrix.Translation((x,y,-5.5 if rest else 0)) @ Matrix.Rotation(radians(turn),4,'Z') @ matrix
        frames[name].matrix_basis=matrix
    for ref in data['parts']:
        if ref['mode'] not in (('all','rest','seat') if rest else ('all','field')):continue
        obj=bpy.data.objects.new(prefix+ref['label'],asset(ref))
        group.objects.link(obj);obj.parent=frames[ref['frame']]


studio=collection('Studio   /   照明与相机')


def camera(w,h,aim,tilt):
    scene.render.resolution_y=round(width*h/w)
    c=bpy.data.cameras.new('Studio lens');c.type='ORTHO';c.ortho_scale=max(w,h);c.clip_end=1300
    obj=bpy.data.objects.new('Camera',c);studio.objects.link(obj)
    t=radians(tilt);direction=Vector((0,-cos(t),sin(t)))
    obj.location=Vector(aim)+direction*195
    obj.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler();scene.camera=obj


def light(label,loc,size,power,rgb,aim=(0,0,20)):
    lamp=bpy.data.lights.new(label,'AREA');lamp.shape='RECTANGLE'
    lamp.size,lamp.size_y=size;lamp.energy=power;lamp.color=rgb
    o=bpy.data.objects.new(label,lamp);studio.objects.link(o)
    o.location=loc;o.rotation_euler=(Vector(aim)-Vector(loc)).to_track_quat('-Z','Y').to_euler()


light('A · Key',(-35,-52,73),(42,46),88500,(1,.95,.87))
light('B · Fill',(53,-24,46),(35,50),32300,(.83,.92,1))
light('C · Rim',(22,43,61),(58,20),75600,(1,.97,.91))
light('D · Eye light',(-7,-55,26),(51,12),11800,(1,.95,.88))
bpy.ops.mesh.primitive_plane_add(size=2200,location=(0,0,-.008))
plane=bpy.context.object;plane.name='Backdrop'
plane.data.materials.append(material('floor','BBC2BA'))
for c in list(plane.users_collection):c.objects.unlink(plane)
studio.objects.link(plane)

if shot=='duo':
    character('field',-16.7,.4,27)
    character('rest',17,-.2,-27)
    camera(73,49,(0,0,19.6),11)
elif shot=='rest':
    character('rest',0,0,-28);camera(38,43,(0,-1.7,16.8),12)
elif shot=='field':
    character('field',0,0,28);camera(37,48,(0,0,20.25),10)
elif shot=='rear':
    character('field',0,0,-144);camera(37,48,(0,0,20.25),14)
elif shot=='uniform':
    character('front',0,0,0);camera(37,48,(0,0,20.25),6)
else:raise ValueError(shot)

if '--save' in args:
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type=='VIEW_3D':
                area=a.spaces.active
                area.overlay.show_overlays=False
                area.shading.color_type='MATERIAL'
                area.region_3d.view_perspective='CAMERA'
                area.region_3d.view_camera_zoom=10.5
    scene.render.filepath='//ARC14_DCU.png'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'ARC14_DCU.blend'),compress=True)
scene.render.filepath=str(work/(shot+'.png'))
bpy.ops.render.render(write_still=True)
