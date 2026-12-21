"""Audit Rhino geometry against baseline. Never edit the existing model."""
import Rhino as R,Rhino.Geometry as G
from System import Array,Guid
from System.Threading import CancellationToken
from pathlib import Path
import json
d=__rhino_doc__;base=Path(__file__).parent
audit=json.loads((base/'audit.json').read_text(encoding='utf8'))
report={}
orig=audit['original']
diff=[];coated=[];surveys=0;source=[]
for oid,(name,lid,crc,mat) in orig.items():
    o=d.Objects.FindId(Guid(oid))
    if not o or o.Name!=name or o.Geometry.DataCRC(0)!=crc or lid!=o.Attributes.LayerIndex:diff.append(name)
    if lid==7:surveys+=1
    if o and o.Attributes.MaterialIndex!=mat:
        m=d.Materials[o.Attributes.MaterialIndex]
        coated.append([name,m.Name,m.Transparency,d.Materials[mat].Transparency])
    if o and isinstance(o.Geometry,G.Mesh):source.append(o)
report.update(original=len(orig),geometry_changes=diff,survey=surveys,coated=coated,stored={},states={})
new=[o for l in d.Layers if l.FullPath.startswith('08_外置防护装甲::') for o in d.Objects.FindByLayer(l) or []]
report.update(objects=len(new),bad=[o.Name for o in new if not o.Geometry.IsValid],open_mesh=[o.Name for o in new if not o.Geometry.IsClosed])
print(len(orig),len(diff),surveys,len(coated),len(new),len(report['bad']),len(report['open_mesh']))
for o in new:
    layer=d.Layers[o.Attributes.LayerIndex]
    report['stored'][layer.FullPath]=report['stored'].get(layer.FullPath,0)+1
for mode in ('open','half','closed'):
    visible=[o for o in new if o.Attributes.GetUserString('Posture') in (mode,'fixed')]
    groups=[]
    for cat in ('穹顶','农业','连廊','窗洞'):
        groups.append([o for o in visible if '装甲_'+cat in d.Layers[o.Attributes.LayerIndex].FullPath])
    def test(one,two):
        m=[o.Geometry for o in one]
        n=[o.Geometry for o in two]
        results=G.Intersect.Intersection.MeshMeshPredicate(Array[G.Mesh](m),Array[G.Mesh](n),.001,False,None,CancellationToken(False))
        return str(results)
    hit=test(visible,source)
    cross=[test(group,sum(groups[i+1:],[])) for i,group in enumerate(groups[:-1])]
    print(mode,len(visible),hit,cross)
    report['states'][mode]=dict(visible=len(visible),category_counts=list(map(len,groups)),intersection=hit,cross=cross)
(base/'QA.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
