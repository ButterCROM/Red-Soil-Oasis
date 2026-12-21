"""沿外倾轴求交；垫板下表面中心是放样点。"""
import Rhino.Geometry as G


def build_hydraulic_legs(terrain_mesh, leg_mounts):
    s = c.LEGS_SPEC
    angle = m.radians(s["tilt_deg"])
    n = s["segments"]
    data, errors = [], []
    misses = state["fallback"]
    index = dict(c.LEG_BASE)
    for key,p,d in leg_mounts:
        if key not in index:
            index[key] = 35 + 6*(int(key.split("-")[1])-3)
        i = index[key]
        index[key] += 1
        axis = add(mul(d,m.sin(angle)),Z,-m.cos(angle))
        start = G.Point3d(*p)
        hit = terrain.raycast_to_terrain(terrain_mesh,start,G.Vector3d(*axis))
        q = hit.X,hit.Y,hit.Z
        length = start.DistanceTo(hit)
        if length <= 2*s["joint"] or abs(dot(unit(sub(q,p)),Z)+m.cos(angle))>1e-7:
            raise ValueError(f"{key} 支腿方向或长度异常")
        mp = terrain_mesh.ClosestMeshPoint(hit,0.0)
        if mp is None:
            raise ValueError("找不到垫脚所在三角面")
        errors.append(hit.DistanceTo(mp.Point))
        face = terrain_mesh.FaceNormals[mp.FaceIndex]
        normal = unit((face.X,face.Y,face.Z))
        foot = add(q,normal,s["sole"])
        pin = add(q,axis,-s["joint"])
        mid = add(p,axis,length*s["split"])
        top = add(p,axis,s["joint"])
        batch("pad","carbon").tube(q,foot,s["foot"],n)
        batch("ankle","steel").tube(foot,pin,s["joint"],n)
        batch("piston","steel").tube(mid,pin,s["piston"],n)
        batch("sleeve","carbon").tube(top,mid,s["sleeve"],n)
        batch("band","trim").tube(add(mid,axis,-s["sole"]),mid,s["sleeve"]*1.09,n,s["sleeve"])
        batch("mount","steel").tube(p,add(p,Z,-s["joint"]),s["joint"],n)
        data.append(dict(id=f"LEG-{i:02d}",x=q[0],y=q[1],z=q[2],delta_h=length))
    state.update(misses=state["fallback"]-misses, error=max(errors))
    return sorted(data,key=lambda row:row["id"])
