"""H1 direct-fit trials and validation. Run under the FreeCAD interpreter."""
from model import *
import Mesh
from publish import write_tray
import direct_head as dh

PRINT=OUT/'PRINT'


def validate_mesh(m,expected=1):
    assert m.isSolid() and m.countComponents()==expected
    assert not (m.hasNonManifolds() or m.hasNonUniformOrientedFacets() or m.hasSelfIntersections())


def print_part(obj,path,mode):
    # Tolerance is absolute, so the small interference lands are not faceted
    # according to the overall length of the six-position coupon.
    obj.check(True)
    linear,angular={'retro':(.006,.17),'tool':(.007,.54)}.get(mode,(.006,.142))
    mesh=MeshPart.meshFromShape(Shape=obj.cleaned(),LinearDeflection=linear,
                                AngularDeflection=angular,Relative=False)
    mesh.translate(0,0,-mesh.BoundBox.ZMin)
    mesh.write(str(path))
    test=Mesh.Mesh(str(path));validate_mesh(test)
    if mode in ('tool','retro'):
        xs=[pt.x for pt in test.Topology[0] if pt.z>SEAT+3]
        return round(max(xs)-min(xs),5)


def trial_parts():
    variants=PRINT/'Widths'
    variants.mkdir(parents=True,exist_ok=True)
    strip=single(dh.fit_strip())
    print_part(strip,PRINT/'00_NeckFit.stl','strip')
    strip.exportStep(str(PRINT/'00_NeckFit.step'))
    stash('NeckFit',strip)
    rows=[]
    for index,span in enumerate(dh.STEPS,1):
        print_shape=single(p.torso(dh.mounting(span)))
        cold=single(torso(span)[0])
        token=f'{round(span*100):03d}'
        root=PRINT if span==WIDTH else variants
        trial=print_part(cold,root/('02_H1_'+token+'_x1.stl'),'tool')
        retrofit=print_part(print_shape,root/('02_Retro_'+token+'.stl'),'retro')
        assert abs(trial-span)<.003 and abs(retrofit-span)<.003
        if span==WIDTH:
            assert abs(cold.Volume-fetch('P02').Volume)<1.e-4
            cold.exportStep(str(PRINT/('02_H1_'+token+'.step')))
            print_shape.exportStep(str(PRINT/('02_Retro_'+token+'.step')))
        rows.append(dict(dots=index,design_span=span,h1_stl=trial,print_retrofit_stl=retrofit))
    for n,kind in KINDS.items():
        if n!=2:print_part(fetch(f'P{n:02d}'),PRINT/f'{n:02d}_{kind}_x{QTY[n]}.stl','body')
    tray=PRINT/'ARC14_H1_Parts.3mf'
    write_tray(PRINT,tray,include_head=False)
    Mesh.open(str(tray));doc=App.ActiveDocument
    validate_mesh(doc.Objects[0].Mesh,20)
    App.closeDocument(doc.Name)
    return rows


def gauge_check():
    doc=App.openDocument(str(OUT/(BODY_NAME+'.FCStd')))
    ctrl=doc.Pose
    for i in range(3):
        ctrl.头部参考=i
        doc.recompute()
        assert [doc.KeepOut.Visibility,doc.IndexMark.Visibility,doc.SeatView.Visibility]==[i==1,i==1,i==2]
    ctrl.头部参考=0
    result={}
    # The cylinder is the entire 360-degree swept envelope, not a set of
    # individual viewing angles. Its internal relief omits the flex contact.
    for pose in list(rig.POSES)[:-1]:
        ctrl.姿势=pose
        doc.recompute()
        gauge=rig.Item('REF','','',doc.NeckPivot,doc.KeepOut).world()
        chest=rig.Item('02','','',doc.WaistPivot,doc.Torso).world()
        assert abs(gauge.common(chest).Volume)<1.e-6
        assert gauge.distToShape(chest)[0]<1.e-5
        assert abs(gauge.optimalBoundingBox().ZMin-(p.WAIST+SEAT))<.0001
        distances=[]
        for name in ['ShoulderL','ShoulderR','ElbowL','ElbowR','WristL','WristR']:
            frame=doc.getObject(name)
            for obj in frame.Group:
                if not obj.isDerivedFrom('Part::Feature'):continue
                sh=rig.Item(obj.Name,'','',frame,obj).world()
                distances.append((gauge.distToShape(sh)[0],obj.Name))
        gap,closest=min(distances)
        assert gap>0
        result[pose]={'nearest_limb':closest,'clearance_mm':round(gap,4)}
    # Make sure the supplied-head attachment frame really follows head yaw.
    ctrl.姿势=0
    for angle in (-120,-45,0,45,120,180):
        ctrl.转头=angle;doc.recompute()
        assert doc.NeckPivot.Placement.Rotation.isSame(R(Z,angle),1.e-8)
    App.closeDocument(doc.Name)
    return result


def fit_budget():
    # Geometry only: quantify the designed contact instead of treating all
    # overlap as an error or claiming a certain torque from a drawing.
    neck=dh.mounting(seat=0)
    for z,w,d in dh.sections()[1:]:
        section=neck.common(Part.makePlane(12,12,V(-6,-6,z if z<POST_H else z-.00001)))
        assert abs(section.optimalBoundingBox().XLength-w)<.0001
    records=[]
    for dia in (4.80,4.85,4.90,4.96,4.98,5.00):
        bore=minus(cyl(3.24,5.8,(0,0,0)),cyl(dia/2,6,(0,0,-.05)))
        bore.rotate(O,Z,90)
        contact=neck.common(bore)
        assert (contact.Volume>1.e-7)==(dia<WIDTH)
        if contact.Solids:
            assert contact.optimalBoundingBox().ZMin>2.19 and len(contact.Solids)==2
            assert abs(contact.Solids[0].Volume-contact.Solids[1].Volume)<1.e-5
        records.append({'assumed_round_bore':dia,'closure_per_side':round((WIDTH-dia)/2,4),
                        'rigid_contact_mm3':round(contact.Volume,7)})
    return records


if __name__=='__main__':
    assert DIRECT
    if 'print' in sys.argv:
        data=trial_parts()
        (WORK/'widths.json').write_text(json.dumps(data))
        print(data)
    else:
        summary={'external_head':'user-supplied standard head; no head cavity or adapter',
            'seating_z':p.WAIST+SEAT,'pin_height':POST_H,'span':WIDTH,'minor':dh.MINOR,'slot':dh.SLOT,
            'assembly_swept_envelope':gauge_check(),'test_bores':fit_budget(),
            'print_variants':json.loads((WORK/'widths.json').read_text()),
            'scope':'Rigid envelope and interference budget only; no physical fit, torque or life test.'}
        (WORK/'fit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
        print(summary)
