"""Illustrations of the actual FreeCAD tooling solids (Blender background)."""
from pathlib import Path
from math import radians, sin, cos
from mathutils import Vector, Matrix
import sys, os, json
import bpy

TEMP=Path(os.environ['ARC_WORK'])
data=json.loads((TEMP/'tool.json').read_text(encoding='utf-8'))
args=sys.argv[sys.argv.index('--')+1:]
shot=args[0]
W=int(args[1]); S=int(args[2])
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=S
scene.cycles.use_denoising=True
scene.cycles.adaptive_threshold=.018
scene.cycles.max_bounces=5
scene.cycles.diffuse_bounces=2
scene.cycles.glossy_bounces=3
scene.cycles.sample_clamp_indirect=5.0
scene.render.image_settings.file_format='PNG'
scene.render.film_transparent=True
scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=-.18
world=bpy.data.worlds.new('Ambient');scene.world=world;world.use_nodes=True
world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.79,.89,1,1)
world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.56
materials={}


def surface(hexcode,kind):
    polymer=kind in ('SHOT','body')
    key=(hexcode,polymer)
    if key in materials:return materials[key]
    mat=bpy.data.materials.new(hexcode)
    mat.use_nodes=True
    p=mat.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=tuple((i/255)**2.2 for i in bytes.fromhex(hexcode))+(1.,)
    p.inputs['Metallic'].default_value=.0 if polymer else .68
    p.inputs['Roughness'].default_value=.28 if polymer else .295
    p.inputs['Coat Weight'].default_value=.24 if polymer else .06
    edge=mat.node_tree.nodes.new('ShaderNodeBevel')
    edge.inputs['Radius'].default_value=.021 if polymer else .12
    edge.samples=3
    mat.node_tree.links.new(edge.outputs['Normal'],p.inputs['Normal'])
    materials[key]=mat
    return mat


def part(row,xyz=(0,0,0),flip=False):
    path=TEMP/(row['code']+'.stl')
    bpy.ops.wm.stl_import(filepath=str(path),forward_axis='Y',up_axis='Z',use_scene_unit=False)
    obj=bpy.context.selected_objects[0]
    obj.name=row['code']
    mesh=obj.data
    mesh.polygons.foreach_set('use_smooth',[True]*len(mesh.polygons))
    mesh.set_sharp_from_angle(angle=radians(29))
    mesh.materials.append(surface(row['rgb'],row.get('layer','body')))
    if flip:obj.rotation_euler.y=radians(180)
    obj.location=xyz


def studio(width,height,center,angle,turn):
    scale=max(width,height)
    scene.render.resolution_x=W
    scene.render.resolution_y=round(W*height/width)
    cam=bpy.data.cameras.new('Projection')
    cam.type='ORTHO';cam.ortho_scale=scale;cam.clip_end=5000
    obj=bpy.data.objects.new('Projection',cam)
    scene.collection.objects.link(obj)
    a,b=radians(angle),radians(turn)
    axis=Vector((sin(b)*cos(a),-cos(b)*cos(a),sin(a)))
    obj.location=Vector(center)+axis*scale*2.5
    obj.rotation_euler=(-axis).to_track_quat('-Z','Y').to_euler()
    scene.camera=obj
    for tag,coords,size,power,tint in [
        ('box',(-.69,-.78,1.07),(.91,.85),19,(1,.95,.88)),
        ('strip',(.72,.33,.91),(.28,.99),14,(.86,.96,1)),
        ('window',(-.28,.72,.52),(.69,.21),11,(.78,.89,1)),
        ('fill',(.28,-.90,.13),(.51,.94),6,(.93,.95,1))]:
        light=bpy.data.lights.new(tag,type='AREA');light.shape='RECTANGLE'
        light.size=size[0]*scale;light.size_y=size[1]*scale
        light.energy=power*scale**2;light.color=tint
        o=bpy.data.objects.new(tag,light);scene.collection.objects.link(o)
        o.location=Vector(center)+Vector(coords)*scale
        o.rotation_euler=(-Vector(coords)).to_track_quat('-Z','Y').to_euler()


if shot in ('open','explode','closed'):
    delta={'TC':155,'A':115,'AI':78,'SHOT':15,'SK':15,'BI':0,'B':-35,
           'BT':-65,'SP':-125,'ET':-139,'EP':-139,'EB':-160,'BC':-185}
    for row in data['base']+data['groups'][1]['records']:
        l=row['layer'];z=0
        if shot=='explode':z=delta[l]
        if shot=='open':z=84 if l in ('TC','A','AI') else 12 if l in ('SK','EP','ET','EB','SHOT') else 0
        part(row,(0,0,z))
    if shot=='open':studio(285,385,(0,0,1),18,29)
    if shot=='closed':studio(285,300,(0,0,-41),24,30)
    if shot=='explode':studio(302,650,(0,0,-53),17,26)
elif shot=='array':
    for j,g in enumerate(data['groups']):
        for row in g['records']:
            if row['layer'] in ('BI','SHOT','SK'):
                part(row,((j%3-1)*96,52 if j<3 else -52,0))
    studio(301,213,(0,1,2),68,0)
elif shot=='dfm':
    for row in json.loads((TEMP/'figure.json').read_text()):part(row)
    if data['version']=='H1':studio(34,40,(0,0,17.2),16,25)
    else:studio(35,45,(0,0,20),14,27)
elif shot=='rear':
    for row in json.loads((TEMP/'figure.json').read_text()):
        if row['code'] in ('Head','Torso','Pelvis'):part(row,(0,0,{'Head':7,'Torso':0,'Pelvis':-6}[row['code']]))
    if data['version']=='H1':studio(31,35,(0,0,20.5),-18,160)
    else:studio(31,43,(0,0,26),-24,160)
elif shot=='neck':
    part({'code':'P02','rgb':'F2EADC'})
    studio(26,19,(0,0,7.40),23,23)
elif shot=='coupon':
    part({'code':'NeckFit','rgb':'28908F'})
    studio(88,22,(0,0,3.65),40,0)
elif shot in ('pair','cores'):
    for row in data['groups'][1]['records']:
        l=row['layer']
        if shot=='pair':
            if l in ('AI','BI','SK','SHOT'):part(row,(-48 if l=='AI' else 48,0,0),l=='AI')
        elif l in ('BI','SK','SHOT'):part(row,(0,0,11 if l in ('SK','SHOT') else 0))
    if shot=='pair':studio(197,114,(0,3,1),56,6)
    else:studio(136,133,(0,0,9),43,27)
else:raise ValueError(shot)
scene.render.filepath=str(TEMP/(shot+'.png'))
bpy.ops.render.render(write_still=True)
