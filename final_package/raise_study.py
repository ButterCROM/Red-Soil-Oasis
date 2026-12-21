"""Rhino Python 3. 仅比较该版 34 个支腿的落点，不改场景或基准表。"""
from pathlib import Path
from time import perf_counter
import Rhino as R, Rhino.Geometry as G, csv,math
def lift_study(d, dz=0.35):
    t=perf_counter()
    if not math.isfinite(dz) or not 0<=dz<=1: raise ValueError("此演示只比较 0 至 1 m 抬升")
    src=Path(__file__).resolve().parent / 'data' / 'Outpost_Construction_Coordinates.csv'
    rows=list(csv.reader(src.open(encoding='utf-8-sig')))
    soil=next(o.Geometry for o in d.Objects if o.Name=='Outpost2/terrain/soil')
    pts={o.Name:o.Geometry.Location for o in d.Objects.FindByLayer(d.Layers[d.Layers.FindByFullPath('07_施工坐标',-1)]) if isinstance(o.Geometry,G.Point)}
    centers={r[0]:[float(v) for v in r[2:5]] for r in rows if r[1]=='舱体中心'}
    records=[]
    for k,typ,x,y,z,L in rows[1:]:
        if not L: continue
        i=int(k[-2:])
        cx,cy,cz=centers['CORE-01' if i<=8 else 'WING-01' if i<=14 else 'WING-02' if i<=20 else 'GH-01' if i<=28 else 'GARDEN-01']
        foot=pts[k]
        if foot.DistanceTo(G.Point3d(float(x),float(y),float(z)))>1e-5:raise ValueError('该文档点位与基准表不一致')
        theta=math.atan2(foot.Y-cy,foot.X-cx); tilt=math.radians(12)
        axis=G.Vector3d(math.sin(tilt)*math.cos(theta),math.sin(tilt)*math.sin(theta),-math.cos(tilt))
        top=foot-axis*((cz-foot.Z)/math.cos(tilt))+G.Vector3d(0,0,dz)
        ray=G.Ray3d(top,axis)
        length=G.Intersect.Intersection.MeshRay(soil,ray)
        if length<=0:raise ValueError('射线未命中 '+k)
        p=ray.PointAt(length)
        records.append([k,*[f'{v:.6f}' for v in (dz,p.X,p.Y,p.Z,float(L),length,length-float(L))]])
    assert len(records)==34
    dest=src.with_name(f'LEG_study_{dz:.3f}m.csv')
    with dest.open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f);writer.writerow(['编号','抬升(m)','新X(m)','新Y(m)','新Z(m)','原L(m)','新L(m)','长度差(m)']);writer.writerows(records)
    return str(dest),len(records),round(perf_counter()-t,5)
if __name__=='__main__':
    import scriptcontext as sc
    print(lift_study(globals().get('__rhino_doc__',sc.doc)))
