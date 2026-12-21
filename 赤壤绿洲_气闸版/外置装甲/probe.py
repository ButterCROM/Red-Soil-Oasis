from math import pi,cos,sin,hypot
import json, Rhino.Geometry as G, scriptcontext as sc
from System import Guid
from pathlib import Path
d=__rhino_doc__
base=Path(__file__).parent
cache=sc.sticky[('Mars08',d.RuntimeSerialNumber)]
audit=json.loads((base/'audit.json').read_text(encoding='utf8'))
def test():
    results={}
    for key,part in [('2','温室'),('194','星厅')]:
        ref=audit['curves'][key]
        source=d.Objects.FindId(Guid(ref['id'])).Geometry
        lo,hi=ref['bbox']
        cx=(lo[0]+hi[0])/2;r=hi[1];z=15.25 if key=='194' else 6.34;h=2.38 if key=='194' else 4
        layers={}
        for mode in ('open','half','closed'):
            m=G.Mesh()
            for (_,state,name,mat),g in cache['dome'].items():
                if state in ('fixed',mode) and name.startswith(part):m.Append(g)
            layers[mode]=m
        def probes():
            for i in range(168):
                a=(i+.405)*pi/84
                for j in range(48):
                    t=(j+.46)*pi/96
                    c=cos(t);s=sin(t);b=hypot(h*c,r*s)
                    u,v=r*c,h*s;n,m=h*c/b,r*s/b
                    if key=='194' and t>7*pi/16:
                        n,m,v=0,1,hi[2]-z
                    weight=cos(t)*(r*sin(t) if key=='194' and t>7*pi/16 else b)*pi/96
                    yield a,t,weight,G.Point3d(cx+u*cos(a),u*sin(a),z+v),G.Vector3d(n*cos(a),n*sin(a),m)
                if key=='194':
                    for j in range(9):
                        v=-.62*(j+.4)/9
                        yield a,v,.62/9,G.Point3d(cx+r*cos(a),r*sin(a),z+v),G.Vector3d(cos(a),sin(a),0)
        ray=G.Intersect.Intersection.MeshRay
        count=0;total=0;data={s:[] for s in layers};miss=[];existing=G.Mesh();ties=0
        for o in d.Objects:
            if o.Attributes.LayerIndex==4:existing.Append(o.Geometry)
        for a,t,w,p,n in probes():
            glass=ray(source,G.Ray3d(p+n*.10,-n))
            if glass<0 or glass>.19:continue
            total+=w;count+=1
            for mode,m in layers.items():
                g=ray(m,G.Ray3d(p,n))
                if 0<g<.35:data[mode].append((w,g+glass-.10))
                elif mode=='closed':
                    if 0<ray(existing,G.Ray3d(p,n))<.35:ties+=1
                    else:miss.append([round(a,4),round(t,4),round(p.Y,4),round(p.Z,4)])
        out={s:[round(sum(w for w,g in hits)/total,6),round(min(g for w,g in hits),6),round(max(g for w,g in hits),6)] for s,hits in data.items()}
        print(part,count,out,len(miss),miss[:6])
        results[part]={'samples':count,'hits':out,'miss':miss,'flange':ties}
    (base/'probe.json').write_text(json.dumps(results,ensure_ascii=False),encoding='utf8')
test()
