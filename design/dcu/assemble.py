"""Dress a copy of the H1 assembly and transfer its exact face colours to Blender."""
from camo import *
import details as art
from arc_parts import X,Z
import arc_document as rig
import numpy as np
import traceback

LOOKS=['自动 · 坐姿切换休养','兵人 · 戴帽','病人 · 包扎']
PART_STYLE={'Hand':'face','Pelvis':'webbing','Foot':'boot',
            'ElbowPin':'khakiDark','KneePin':'khakiDark','AnklePin':'khakiDark'}


def colors_for(obj):
    name=obj.Name.rstrip('LR') if obj.Name!='Pelvis' else obj.Name
    cols=[PART_STYLE[name] for _ in obj.Shape.Faces]
    for i,face in enumerate(obj.Shape.Faces):
        c=face.CenterOfMass
        if name=='Foot':
            if c.z < -3.8:cols[i]='sole'
            elif c.z > -1.76:cols[i]='leather'
        elif name.endswith('Pin'):
            if abs(c.x)<2.6:cols[i]='leather'
            elif face.Area<1.65:cols[i]='brass'
        elif name=='Pelvis' and c.z<18.8:cols[i]='olive'
    return cols


def paint(ob,cols):
    assert len(cols)==len(ob.Shape.Faces),ob.Name
    if not App.GuiUp:return
    color={k:tuple(component/255 for component in bytes.fromhex(h)) for k,h in art.PALETTE.items()}
    view=ob.ViewObject
    view.DisplayMode='Shaded'
    view.Deviation=.075
    view.AngularDeflection=7.0
    view.ShapeColor=color[cols[0]]
    view.DiffuseColor=[color[k] for k in cols]


def dress():
    doc=App.openDocument(str(SOURCE))
    doc.Label='ARC-14    /    沙漠三色 DCU  ·  造型打样'
    doc.Comment='H1 造型样。动作控制 → 姿势／造型。头、服饰、帽、绷带与折凳均为展示件。'
    pose=doc.Pose
    physical=[ob for ob in doc.Objects if ob.isDerivedFrom('Part::Feature') and ob.Visibility]
    assert len(physical)==20
    for name in ('KeepOut','SeatView','IndexMark'):
        doc.removeObject(name)
    pose.removeProperty('头部参考')
    pose.Label='01  动作控制  ·  站姿 / 坐姿 / 造型'
    doc.Figure.Label='02  ARC-14   ·   三色沙漠迷彩'
    doc.NeckPivot.Label='头部  ·  原创展示头及可切换配饰'
    pose.addProperty('App::PropertyEnumeration','造型','01  动作','自动：坐姿包扎休息，其他姿势戴巡逻帽。也可固定其中一种造型。')
    pose.造型=LOOKS
    pose.造型=0
    pose.addProperty('App::PropertyBool','展示头','01  动作','关闭可查看 H1 的一体式颈柱。')
    pose.展示头=True
    pose.addProperty('App::PropertyBool','折凳','01  动作','在坐姿下放置折凳。')
    pose.折凳=True
    pose.姿势=0
    for key,val in rig.preset(-12,4,(-6,7,22,8),(6,9,19,-15)).items():setattr(pose,key,val)
    doc.NeckPivot.setExpression('Visibility','Pose.展示头 == 1 ? 1 : 0')
    doc.recompute()
    parts=[]
    for ob in physical:
        if ob.Name in PRINTS:
            origvol=ob.Shape.Volume
            form,colors=load_pattern(ob.Name)
            assert abs(origvol-form.Volume)/origvol<.003
            ob.Shape=form
        else:
            colors=colors_for(ob)
        paint(ob,colors)
        parts.append((ob,ob.getParentGeoFeatureGroup().Name,'all',colors))
    batches=defaultdict(list)
    def draw(parent,label,sh,ink,mode):
        if sh.isNull() or not sh.isValid():raise ValueError(label)
        cols=[ink]*len(sh.Faces) if isinstance(ink,str) else ink
        batches[(parent,mode,label)].append((sh,cols))
    for build in (art.head,art.jacket,art.limbs,art.seat):build(draw)
    group={}
    modes={'all':'共同细节','field':'巡行造型','rest':'休养造型','seat':'折凳'}
    expressions={
        'rest':'Pose.造型 == 2 ? 1 : (Pose.造型 == 1 ? 0 : (Pose.姿势 == 3 ? 1 : 0))',
        'field':'Pose.造型 == 2 ? 0 : (Pose.造型 == 1 ? 1 : (Pose.姿势 == 3 ? 0 : 1))',
        'seat':'Pose.折凳 == 1 ? (Pose.姿势 == 3 ? 1 : 0) : 0',
    }
    for (parent,mode,label),entries in batches.items():
        if (parent,mode) not in group:
            root=doc.getObject(parent).newObject('App::Part','Styling')
            root.Label='外观  ·  '+modes[mode]
            if App.GuiUp:root.Origin.ViewObject.ShowInTree=False
            if mode!='all':root.setExpression('Visibility',expressions[mode])
            group[parent,mode]=root
        obj=group[parent,mode].newObject('Part::Feature','SurfaceArt')
        obj.Label=label
        obj.Shape=Part.makeCompound([s for s,c in entries]) if len(entries)>1 else entries[0][0]
        inks=[tone for shape,cols in entries for tone in cols]
        paint(obj,inks)
        parts.append((obj,parent,mode,inks))
    doc.recompute()
    bad=[o.Name for o in doc.Objects if not o.isValid()]
    if bad:raise ValueError(bad)
    return doc,parts


def exchange(doc,parts):
    frames=[o for o in doc.Objects if o.TypeId=='App::Part' and not o.Name.startswith('Styling')]
    info={'inks':art.PALETTE,'tree':{},'parts':[],'poses':{}}
    for frame in frames:
        parent=frame.getParentGeoFeatureGroup()
        info['tree'][frame.Name]=parent.Name if parent else None
    for name,index in [('field',0),('rest',3),('wave',2),('stride',4),('front',1)]:
        doc.Pose.姿势=index;doc.recompute()
        info['poses'][name]={o.Name:list(o.Placement.toMatrix().A) for o in frames}
    doc.Pose.姿势=0; doc.recompute()
    materials=list(art.PALETTE)
    meshes={}
    for ob,parent,mode,inks in parts:
        angle=.158 if len(set(inks))>1 else .294
        mesh=MeshPart.meshFromShape(Shape=ob.Shape.cleaned(),LinearDeflection=.009,
                           AngularDeflection=angle,Relative=False,Segments=True)
        if mesh.countSegments()!=len(inks):raise ValueError(ob.Label)
        v,f=mesh.Topology
        colors=np.zeros(len(f),np.int32)
        for j,ink in enumerate(inks):colors[mesh.getSegment(j)]=materials.index(ink)
        meshes[ob.Name+'_p']=np.asarray([tuple(x) for x in v],np.float32)
        meshes[ob.Name+'_f']=np.asarray(f,np.int32)
        meshes[ob.Name+'_c']=colors
        info['parts'].append(dict(id=ob.Name,label=ob.Label,frame=parent,mode=mode))
    np.savez(WORK/'meshes.npz',**meshes)
    (WORK/'scene.json').write_text(json.dumps(info,ensure_ascii=False),encoding='utf-8')
    print(len(frames),'joint frames,',len(parts),'objects;',sum(len(v) for k,v in meshes.items() if k.endswith('_f')),'triangles')


def desktop():
    import FreeCADGui as Gui
    Gui.showMainWindow()
    cfg=App.ParamGet('User parameter:BaseApp/Preferences/Document')
    old=cfg.GetBool('SaveThumbnail',True)
    cfg.SetBool('SaveThumbnail',False)
    try:
        doc,parts=dress()
        v=Gui.getDocument(doc.Name).activeView();v.setCameraType('Orthographic')
        axis=V(-.49,-1,.28).normalize()
        rot=App.Rotation(X,Z,axis,'ZYX');a=rot.Axis
        pos=V(0,0,21.0)+axis*124
        v.setCamera('#Inventor V2.1 ascii\nOrthographicCamera {\n'
                    f' position {pos.x} {pos.y} {pos.z}\n orientation {a.x} {a.y} {a.z} {rot.Angle}\n'
                    ' nearDistance 2\n farDistance 300\n focalDistance 124\n height 50\n}\n')
        doc.recompute()
        file=OUT/'ARC14_DCU.FCStd'
        doc.saveAs(str(file))
        print('Saved',file, len(doc.Objects),'objects',file=sys.__stdout__,flush=True)
    finally:cfg.SetBool('SaveThumbnail',old)


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    if '--gui' in sys.argv:
        try:desktop()
        except BaseException:
            traceback.print_exc(file=sys.__stdout__);sys.__stdout__.flush();os._exit(1)
        os._exit(0)
    else:exchange(*dress())
