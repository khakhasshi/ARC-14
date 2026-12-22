"""Numerical P0 checks, not a rheological simulation or a release certificate."""
from model import *
from itertools import combinations,product
from collections import Counter

FIXED={'AI','A','TC'}
EJECT={'EP','ET','EB','SK','SHOT'}
TRAVEL=(.25,1.5,4.0,8.0,27.0,53.0,OPEN)
LIFT=(.25,1.5,4.0,8.0,STROKE)


class Geometry:
    def __init__(self,key,layer,shape):
        self.key=key
        self.layer=layer
        self.shape=shape
        self.bound=shape.optimalBoundingBox(False)

    def at(self,dz):
        return self if not dz else Geometry(self.key,self.layer,moved(self.shape,(0,0,dz)))


def group(items):
    return [Geometry(t.code,t.layer,t.shape) for t in items]


def verify(pairs):
    seen=0
    hits=[]
    for a,b in pairs:
        u,v=a.bound,b.bound
        if (u.XMax-v.XMin<1e-6 or v.XMax-u.XMin<1e-6 or u.YMax-v.YMin<1e-6 or
            v.YMax-u.YMin<1e-6 or u.ZMax-v.ZMin<1e-6 or v.ZMax-u.ZMin<1e-6):continue
        overlap=a.shape.common(b.shape)
        if abs(overlap.Volume)>1e-5:
            hits.append((a.key,b.key,round(overlap.Volume,7)))
        seen+=1
    return {'pairs':seen,'hits':hits}


def test_set(common,pack):
    result={}
    result['closed']=verify(list(combinations(pack,2))+list(product(common,pack)))
    for key,deltas,active in [('open',TRAVEL,FIXED),('lift',LIFT,EJECT)]:
        for dz in deltas:
            a=[i.at(dz) for i in pack+common if i.layer in active]
            b=[i.at(OPEN if key=='lift' and i.layer in FIXED else 0) for i in pack+common if i.layer not in active]
            prefix={i.key for i in pack}
            result[key+str(dz)]=verify((u,v) for u,v in product(a,b) if u.key in prefix or v.key in prefix or not prefix)
    return result


def validate(key):
    data=load()
    base=group(read_group(data['base']))
    if key=='BASE':
        result=test_set([],base)
    else:
        d=next(g for g in data['groups'] if g['key']==key)
        pack=read_group(d['records'])
        result=test_set(base,group(pack))
        for obj in pack:
            if not obj.shape.isValid() or len(obj.shape.Solids)!=1:
                raise ValueError(obj.code)
        # Ejector running fits inside common carrier and minimum water steel.
        for x,y,dia,t in d['pins']:
            clearance=max(r/2-hypot(x-u,y-v)-dia/2 for u,v,r in all_ep())
            assert clearance > .30,(key,x,y,t,clearance)
    for test,rec in result.items():
        if rec['hits']: log(key,test,rec['hits'])
    log(key,'narrow checks:',sum(v['pairs'] for v in result.values()),
        'overlaps:',sum(len(v['hits']) for v in result.values()))
    (WORK/(key+'_check.json')).write_text(json.dumps(result))


def assembled(doc):
    result={}
    for pose in rig.POSES:
        doc.Pose.姿势=pose
        doc.recompute()
        parts=[]
        for ob in doc.Objects:
            if ob.isDerivedFrom('Part::Feature') and ob.Visibility and not ob.Shape.isNull():
                frame=ob.getParentGeoFeatureGroup()
                obj=rig.Item(ob.Name,ob.Name,ob.Label,frame,ob)
                parts.append(Geometry(ob.Name,'',obj.world()))
        assert len(parts)==sum(QTY.values())
        result[pose]=verify(combinations(parts,2))
    log('DFM',result)
    (WORK/'DFM_check.json').write_text(json.dumps(result,ensure_ascii=False),encoding='utf-8')


def separate():
    # Loose inserts travel with the still-warm moulding. Quantify the rigid
    # interference in their *subsequent* bench removal; this is not FEA.
    data=load(); result={};sizes={}
    for obj in data['base']+[q for g in data['groups'] for q in g['records']]:
        sh=fetch(obj['code']);bb=sh.optimalBoundingBox(False)
        sizes[obj['code']]=[round(v,5) for v in [bb.XLength,bb.YLength,bb.ZLength,bb.ZMin,bb.ZMax]]
    for f,g in zip(SETS,data['groups']):
        for r,site in zip(g['stations'],f.sites):
            if not r['loose']:continue
            core=fetch(r['id']);n=site.n
            a,pl,y,*_=axes(n);k=1/(1-f.resin[1]);x=site.x
            if x>0 and n!=2:a=R(Y,180)*a
            part=moved(fetch(f'P{n:02d}'),(x,site.y-y*k,-pl*k),a,k)
            direction=Y*(-1) if n in (2,5,9) else X*(1 if x>0 else -1)
            record={}
            for disp in (0,.25,.5,.75,1,1.5,2,2.5,3,4,6,8,10):
                record[disp]=round(abs(part.common(moved(core,tuple(direction*disp))).Volume),8)
            result[r['id']]=dict(direction=tuple(direction),mm3=record,peak=max(record.values()))
            log(r['id'],max(record.values()),'mm³ peak / released at 10 mm:',not record[10])
    (WORK/'sizes.json').write_text(json.dumps(sizes))
    (WORK/'loose.json').write_text(json.dumps(result))


if __name__=='__main__':
    for key in sys.argv[1:]:
        if key=='DFM':assembled(App.openDocument(str(OUT/(BODY_NAME+'.FCStd'))))
        elif key=='SLIPS':separate()
        else:validate(key)
