from pathlib import Path
import scriptcontext as sc
from System import Guid
import json
d=__rhino_doc__
base=Path(__file__).parent
a=json.loads((base/'audit.json').read_text(encoding='utf8'))
rows=[]
for k,m in sc.sticky[('Mars08',d.RuntimeSerialNumber)]['dome'].items():
    g=d.Objects.FindId(Guid(a['curves']['2' if k[2].startswith('温室') else '194']['id'])).Geometry
    vs=m.Vertices.ToPoint3dArray()
    pts=list(vs)+[m.Faces.GetFaceCenter(i) for i in range(m.Faces.Count)]
    vals=[p.DistanceTo(g.ClosestPoint(p)) for p in pts]
    rows.append((k,len(vals),min(vals),max(vals)))
    if min(vals)<.12 or max(vals)>.25:print(k,round(min(vals),6),round(max(vals),6),pts[vals.index(min(vals))],pts[vals.index(max(vals))])
print('Total / min / max',sum(i[1] for i in rows),min(i[2] for i in rows),max(i[3] for i in rows))
(base/'dome_distance.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
