"""由 run_stage2 注入配置、几何工具与批次。"""
import random
import Rhino.Geometry as G


def raycast_to_terrain(terrain_mesh, origin_pt, direction_vec):
    direction = G.Vector3d(direction_vec)
    if not direction.Unitize():
        raise ValueError("零射线向量")
    ray = G.Ray3d(origin_pt, direction)
    t = G.Intersect.Intersection.MeshRay(terrain_mesh, ray)
    if t >= 0:
        return ray.PointAt(t)
    state["fallback"] += 1
    h = c.ORIGIN[2]
    if direction.Z and (h-origin_pt.Z)/direction.Z >= 0:
        return ray.PointAt((h-origin_pt.Z)/direction.Z)
    return G.Point3d(origin_pt.X, origin_pt.Y, h)


def build_terrain():
    s = c.TERRAIN_SPEC
    n, half = s["cells"], c.TERRAIN_SIZE/2
    coords = [i*c.TERRAIN_SIZE/n-half for i in range(n+1)]
    heights = [(x, y, sum(a*m.sin(x*f+y*g+p) for f,g,p,a in s["waves"]))
               for y in coords for x in coords]
    scale = c.TERRAIN_AMP/max(abs(h) for _,_,h in heights)
    ground = batch("terrain", "soil")
    ground.vertices = [add(c.ORIGIN,(x,y,h*scale)) for x,y,h in heights]
    for j in range(n):
        for i in range(n):
            k = j*(n+1)+i
            ground.faces.extend(((k,k+1,k+n+2),(k,k+n+2,k+n+1)))
    mesh = ground.finish()
    rng = random.Random(s["seed"])
    avoid = [(c.ORIGIN,c.CORE_LIMIT), *c.EQUIPMENT.values(),
             *((s["center"],s["radius"]) for s in c.ENRICHMENT.values())]
    avoid.extend((p,m.hypot(*size)/2) for p,size in c.NEW_SITES.values())
    state["base_rock_footprints"] = []
    rocks = batch("outcrops", "rock")
    for _ in range(s["rocks"]):
        r = rng.uniform(*s["rock_radius"])
        for attempt in range(500):
            a = half-r
            p = add(c.ORIGIN,(rng.uniform(-a,a),rng.uniform(-a,a),abs(c.TERRAIN_AMP)+r))
            if c.path_clearance(p)>r+.25 and all(c.distance(p,q) > r+b for q,b in avoid):
                break
        else:
            raise ValueError("岩石无可用位置")
        avoid.append((p,r))
        state["base_rock_footprints"].append((p,r))
        hit = raycast_to_terrain(mesh,G.Point3d(*p),G.Vector3d.ZAxis * -1.0)
        center = (hit.X,hit.Y,hit.Z)
        spin = rng.random()*m.tau
        rocks.loft([ring(add(center,Z,r*h),r*w,6,angle=spin+j)
                    for h,w,j in ((-0.35,0.76,0),(0.17,1,0.21),(rng.uniform(.46,1),.45,.44))], True)
    return mesh
