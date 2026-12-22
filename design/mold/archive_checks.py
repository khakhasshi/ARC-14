"""Check the delivered CAD files by re-reading them, then save the P0 trace."""
from model import *


def run():
    data=load();manifest={'stage':REV,'source_file':'ARC14.FCStd','source_sha256':data['source'],
        'freecad':'.'.join(App.Version()[:3]),'occ':Part.OCC_VERSION,'units':'mm',
        'tolerance_mm3':.00001,'step_roundtrip':{},'native':{},'positions':{},
        'notes':'Only discrete rigid positions. The four M02 ball inserts require elastic release outside the tool.'}
    assert hashlib.sha256((ROOT/'ARC14.FCStd').read_bytes()).hexdigest()==data['source']
    expected={BODY_NAME:(sum(QTY.values()),sum(p['vol']*p['qty'] for p in data['parts']))}
    for g in data['groups']:
        key=g['key']
        for suffix,parts in [('TOOL',data['base']+[q for q in g['records'] if q['layer']!='SHOT']),
                             ('AB',[q for q in g['records'] if q['layer'] in ('AI','BI','SK')]),
                             ('SHOT',[q for q in g['records'] if q['layer']=='SHOT'])]:
            expected[key+'_'+suffix]=len(parts),sum(q['volume'] for q in parts)
    def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
    for path in sorted((OUT/'STEP').rglob('*.step')):
        obj=Part.read(str(path));n,v=expected[path.stem]
        err=abs(obj.Volume-v)/v
        assert len(obj.Solids)==n and obj.isValid() and err<.0002,path
        manifest['step_roundtrip'][str(path.relative_to(OUT))]=dict(solids=n,valid=True,relative_volume_error=err,sha256=digest(path))
    assert len(manifest['step_roundtrip'])==len(expected)
    for path in sorted(OUT.glob('*.FCStd')):
        doc=App.openDocument(str(path));doc.recompute()
        assert all(o.isValid() for o in doc.Objects)
        if hasattr(doc,'Panel'):
            frames=[o for o in doc.Objects if hasattr(o,'GroupCode')]
            for i,g in enumerate(data['groups']):
                doc.Panel.組別=i
                for mode in range(8):
                    doc.Panel.檢視=mode;doc.recompute()
                    visible=[o for o in frames if o.Visibility]
                    assert all(o.isValid() for o in frames)
                    assert mode==0 or all(int(o.GroupCode.split('/')[0]) in (-1,i) for o in visible)
                    if mode in (2,3,4):assert sum(len(o.Group) for o in visible)==len(g['records'])+len(data['base'])
        manifest['native'][path.name]=dict(objects=len(doc.Objects),errors=0,sha256=digest(path))
        App.closeDocument(doc.Name)
    for k in ['BASE','DFM']+[g['key'] for g in data['groups']]:
        records=json.loads((WORK/(k+'_check.json')).read_text())
        assert all(not r['hits'] for r in records.values())
        manifest['positions'][k]=records
    manifest['bench_removal']=json.loads((WORK/'loose.json').read_text())
    assert sum(q['peak']>.00001 for q in manifest['bench_removal'].values())==4
    if DIRECT:manifest['neck']=json.loads((WORK/'fit.json').read_text(encoding='utf-8'))
    (OUT/'validation.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False),encoding='utf-8')
    print('CAD package:',len(expected),'STEP assemblies,',len(manifest['native']),'FCStd, 48 display combinations, 4 flagged bench extractions')


if __name__=='__main__':run()
