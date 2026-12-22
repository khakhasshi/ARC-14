"""Write the native FreeCAD review assembly, DFM figure and STEP sets."""
from model import *
import traceback

VIEWS=['六組排穴','模仁攤開','合模','開模','頂出','爆炸圖','料樹','公模面']
GROUPS={'TC':'上固定與定位','A':'母模板與導套','AI':'母模仁 A','B':'公模板與導銷',
        'BI':'公模仁 B','BT':'承板','SP':'間隔塊','EP':'頂銷與回位','ET':'上頂出板',
        'EB':'下頂出板','BC':'下固定板','SHOT':'全料樹','SK':'手置入子'}
STACK={'TC':155,'A':115,'AI':78,'SHOT':15,'SK':15,'BI':0,'B':-35,'BT':-65,
       'SP':-125,'ET':-139,'EP':-139,'EB':-160,'BC':-185}


def camera(doc,point,side,height):
    import FreeCADGui as Gui
    v=Gui.getDocument(doc.Name).activeView()
    z=V(*side); z.normalize()
    r=R(X,Y,z,'ZXY');a=r.Axis
    eye=V(*point)+z*850
    v.setCameraType('Orthographic')
    v.setCamera('#Inventor V2.1 ascii\nOrthographicCamera {\n'
                f' position {eye.x} {eye.y} {eye.z}\n orientation {a.x} {a.y} {a.z} {r.Angle}\n'
                f' nearDistance 1\n farDistance 1900\n focalDistance 850\n height {height}\n}}\n')


def mark(obj,rgb,lines=False):
    view=obj.ViewObject
    view.DisplayMode='Flat Lines' if lines else 'Shaded'
    view.AngularDeflection=9.5
    view.Deviation=.055
    view.LineWidth=1.0
    view.ShapeColor=tuple(i/255 for i in bytes.fromhex(rgb))
    view.LineColor=(.159,.223,.259)


def read_only(obj,key,val,group='規格'):
    obj.addProperty('App::PropertyString',key,group)
    setattr(obj,key,val)
    obj.setEditorMode(key,1)


def controller(doc):
    c=doc.addObject('App::VarSet','Panel')
    c.Label='01  模具控制  ·  資料頁切換組別與檢視'
    c.addProperty('App::PropertyEnumeration','組別','01  模組','選擇要查看的模組；在六組排穴模式下請切換檢視。')
    c.組別=[f.key+'  '+f.name for f in SETS]
    c.組別=0 if DIRECT else 1
    c.addProperty('App::PropertyEnumeration','檢視','01  模組','切換後按 V、F 讓全部物件適合視窗。')
    c.檢視=VIEWS
    c.檢視=0
    for key in ['顯示入子','顯示料樹']:
        c.addProperty('App::PropertyBool',key,'02  顯示')
        setattr(c,key,True)
    for key,val in [('開模距離',OPEN),('頂出距離',STROKE)]:
        c.addProperty('App::PropertyLength',key,'03  行程','開模圖上限 84 mm；頂出圖在全開後作動，最大 12 mm。')
        setattr(c,key,val)
    read_only(c,'模座','喬茂 A1515 / 40-40-60  圖錄外形，客製仁座及孔位')
    read_only(c,'版次',REV+' 開模檢討  ·  未發加工')
    read_only(c,'原點','豎澆道 × 分模面；+Z 固定側，X 向為模板寬度')
    read_only(c,'製品',f'{len(QTY)} 種 {sum(QTY.values())} 件  ·  6 組分批；入子隨件取出後退芯')
    if DIRECT:read_only(c,'頭部','自備 LEGO 標準人仔頭，M01 C02 胸身一體頸柱。')
    return c


def motion(frame,layer,idx):
    panel='Panel.檢視'
    active=f'Panel.組別 == {idx} ? 1 : 0' if idx>=0 else '1'
    half=layer in ('BI','SK','SHOT')
    visible=f'{panel} == 0 ? {int(half)} : ('
    visible+=f'{panel} == 1 ? ({active if half or layer=="AI" else 0}) : ('
    visible+=f'{panel} == 6 ? ({active if layer=="SHOT" else 0}) : ('
    visible+=f'{panel} == 7 ? ({active if half else 0}) : ({active}))))'
    if layer in ('SK','SHOT'):
        switch='顯示入子' if layer=='SK' else '顯示料樹'
        visible=f'Panel.{switch} == 1 ? ({visible}) : 0'
    frame.setExpression('Visibility',visible)
    if idx>=0:
        center=(idx%3-1)*96
        dy=49 if idx<3 else -49
        dx=-49 if layer=='AI' else 49
        frame.setExpression('Placement.Base.x',f'{panel} == 0 ? {center} mm : ({panel} == 1 ? {dx} mm : 0 mm)')
        frame.setExpression('Placement.Base.y',f'{panel} == 0 ? {dy} mm : 0 mm')
    if layer=='AI':
        frame.setExpression('Placement.Rotation',f'rotation(vector(0;1;0); {panel} == 1 ? 180 deg : 0 deg)')
    other='0 mm'
    if layer in ('TC','A','AI'):
        other=f'{panel} == 3 ? min(84 mm; Panel.開模距離) : ({panel} == 4 ? 84 mm : 0 mm)'
    elif layer in ('SHOT','SK','EP','ET','EB'):
        other=f'{panel} == 4 ? min(12 mm; Panel.頂出距離) : 0 mm'
    frame.setExpression('Placement.Base.z',f'{panel} == 5 ? {STACK[layer]} mm : ({other})')


def assembly(data):
    doc=App.newDocument('ARC14Tooling')
    rig.set_design_license(doc)
    doc.Label='ARC-14｜A1515 六組共模座 '+REV
    doc.Comment=REV+' 供開模檢討。資料頁「模具控制」選擇組別及檢視。切換後 V、F。'
    ctrl=controller(doc)
    packs=[('共用模座',data['base'])]+[(g['key']+'  '+g['name'],g['records']) for g in data['groups']]
    for k,(label,records) in enumerate(packs):
        root=doc.addObject('App::Part','Kit')
        root.Label=f'{k+2:02d}  '+label
        root.Origin.ViewObject.ShowInTree=False
        frames={}
        for item in records:
            l=item['layer']
            if l not in frames:
                frame=root.newObject('App::Part','Layer')
                frame.Label=label.split('  ')[0]+'  ·  '+GROUPS[l]
                frame.Origin.ViewObject.ShowInTree=False
                frame.addProperty('App::PropertyString','GroupCode','工具')
                frame.GroupCode=str(k-1)+'/'+l
                frame.setEditorMode('GroupCode',2)
                motion(frame,l,k-1)
                frames[l]=frame
            o=frames[l].newObject('Part::Feature','T_'+item['code'])
            o.Shape=fetch(item['code'])
            o.Label=item['code']+'  '+item['title']
            for key,field in [('材質','mat'),('規格說明','spec'),('來源','make')]:
                read_only(o,key,item[field],'模具零件')
            mark(o,item['rgb'],l not in ('SHOT','EP','SK'))
    doc.recompute()
    assert not [o.Name for o in doc.Objects if not o.isValid()]
    camera(doc,(0,0,2),(.05,-.45,1),240)
    doc.saveAs(str(OUT/(TOOL_NAME+'.FCStd')))
    log('Interactive tool:',len(doc.Objects),'objects')
    App.closeDocument(doc.Name)


def step(name,parts):
    import ImportGui
    path=OUT/(name+'.step')
    path.parent.mkdir(parents=True,exist_ok=True)
    doc=App.newDocument('ARC14STEP')
    objects=[]
    for code,sh,rgb in parts:
        o=doc.addObject('Part::Feature','Piece')
        o.Label=code
        o.Shape=sh
        mark(o,rgb)
        objects.append(o)
    doc.recompute()
    ImportGui.export(objects,str(path))
    App.closeDocument(doc.Name)
    log(path.name, len(parts),'solids')


def figure(data):
    # Keep the original user file untouched and copy its kinematic frames.
    source=App.openDocument(str(ROOT/'ARC14.FCStd'))
    source.Pose.姿势=1
    source.recompute()
    doc=App.newDocument('FigureDFM')
    rig.set_design_license(doc)
    doc.Label='ARC-14｜原版頭直裝 H1' if DIRECT else 'ARC-14｜射出件檢討 P0'
    doc.Comment=REV+' 室溫組裝基準，未放縮。'
    pose,fit=rig.controls(doc)
    doc.removeObject(fit.Name)
    tree={}
    def copyframe(old):
        if old.Name in tree:return tree[old.Name]
        parent=old.getParentGeoFeatureGroup()
        new=(copyframe(parent).newObject if parent else doc.addObject)('App::Part',old.Name)
        new.Label=old.Label
        new.Origin.ViewObject.ShowInTree=False
        new.Placement=old.Placement
        for prop,formula in old.ExpressionEngine:
            new.setExpression(prop.lstrip('.'),formula)
        if DIRECT and old.Name=='Figure':new.Label='02  直装素体 · 20 件 + 自备头部'
        tree[old.Name]=new
        return new
    parts=[]
    for row in data['parts']:
        n=row['n']
        for suffix in ['L','R'] if row['qty']==2 else ['']:
            name=row['kind']+suffix
            ref=source.getObject(name)
            frame=copyframe(ref.getParentGeoFeatureGroup())
            obj=frame.newObject('Part::Feature',name)
            obj.Label=row['tool']+'  ·  '+ref.Label
            shape=fetch(f'P{n:02d}')
            if suffix=='R' and n in (4,7,10,11,12):shape.rotate(O,Z,180)
            obj.Shape=shape
            mark(obj,row['rgb'])
            for prop,formula in ref.ExpressionEngine:
                if 'Placement' in prop:obj.setExpression(prop.lstrip('.'),formula)
            read_only(obj,'模組',row['tool']+'  /  '+row['resin'])
            read_only(obj,'開模註記',row['risk'])
            parts.append((rig.Item(f'{n:02d}'+suffix,name,name,frame,obj),row['rgb']))
    if DIRECT:
        neck=copyframe(source.NeckPivot)
        neck.Label='颈部  ·  原版头安装基准'
        neck.setExpression('Placement.Base.z',f'Pose.姿势 == {rig.EXPLODED} ? {SEAT+9} mm : {SEAT} mm')
        direct_head.reference(doc,neck,pose)
        read_only(doc.Torso,'颈柱','自由跨宽 5.00 / 短轴 4.64 / 高 5.70 / 槽 1.00 mm','H1 直装')
        read_only(doc.Torso,'头部','自备标准人仔头；不使用转接件。先以试配条确认松紧。','H1 直装')
    App.closeDocument(source.Name)
    App.setActiveDocument(doc.Name)
    doc.recompute()
    assert not [o.Name for o in doc.Objects if not o.isValid()]
    rig.camera(doc)
    doc.saveAs(str(OUT/(BODY_NAME+'.FCStd')))
    rendered=[]
    for item,rgb in parts:
        rendered.append({'code':item.obj.Name,'rgb':rgb})
        mesh=MeshPart.meshFromShape(Shape=item.world().cleaned(),LinearDeflection=.01,AngularDeflection=.16,Relative=False)
        mesh.write(str(WORK/(item.obj.Name+'.stl')))
    (WORK/'figure.json').write_text(json.dumps(rendered))
    pose.姿势=1
    doc.recompute()
    step('STEP/'+BODY_NAME,[(i.code+'_'+i.kind,i.world(),rgb) for i,rgb in parts])
    App.closeDocument(doc.Name)


def export_set(data,key):
    family=next(g for g in data['groups'] if g['key']==key)
    def select(rows):return [(r['code']+'_'+r['layer'],fetch(r['code']),r['rgb']) for r in rows]
    rows=family['records']
    steel=select([r for r in rows if r['layer']!='SHOT'])
    step('STEP/'+key+'_TOOL',select(data['base'])+steel)
    step('STEP/INSERT/'+key+'_AB',select([r for r in rows if r['layer'] in ('AI','BI','SK')]))
    step('STEP/SHOT/'+key+'_SHOT',select([r for r in rows if r['layer']=='SHOT']))


if __name__=='__main__':
    try:
        import FreeCADGui as Gui
        Gui.showMainWindow()
        settings=App.ParamGet('User parameter:BaseApp/Preferences/Document')
        old=settings.GetBool('SaveThumbnail',True)
        settings.SetBool('SaveThumbnail',False)
        data=load()
        try:
            for key in sys.argv[1:]:
                if key=='MASTER':assembly(data)
                elif key=='DFM':figure(data)
                else:export_set(data,key)
        finally:
            settings.SetBool('SaveThumbnail',old)
    except BaseException:
        traceback.print_exc(file=sys.__stdout__)
        sys.__stdout__.flush()
        os._exit(1)
    os._exit(0)
