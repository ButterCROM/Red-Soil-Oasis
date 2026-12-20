"""P0/P1 外设。联调入口注入阶段 2 的网格工具及地形采样器。"""
import Rhino.Geometry as G


def ground(p):
    return sample_ground(terrain_mesh_current,p)


def sample_ground(terrain_mesh_current,p):
    upper = c.ORIGIN[2] + abs(c.TERRAIN_AMP) + c.EQUIPMENT_SPEC["foundation"]["ray_margin"]
    pos = G.Point3d(p[0], p[1], upper)
    count = state["fallback"]
    hit = terrain.raycast_to_terrain(terrain_mesh_current, pos, -G.Vector3d.ZAxis)
    if state["fallback"] != count:
        # MeshRay 在共用网格边上可能漏报。邻域射线命中后在三角面上求原 XY。
        state["fallback"] = count
        epsilon = c.STAGE_TOL / 100
        offset = G.Point3d(pos.X+epsilon,pos.Y+epsilon,pos.Z)
        neighbor = terrain.raycast_to_terrain(terrain_mesh_current, offset, -G.Vector3d.ZAxis)
        if state["fallback"] != count:
            raise ValueError(("地形射线未命中",p[:2]))
        closest = terrain_mesh_current.ClosestMeshPoint(neighbor,0)
        normal = terrain_mesh_current.FaceNormals[closest.FaceIndex]
        z = neighbor.Z + epsilon*(normal.X+normal.Y)/normal.Z
        hit = G.Point3d(pos.X,pos.Y,z)
        state["equipment_edge_retries"] = state.get("equipment_edge_retries",0)+1
    closest = terrain_mesh_current.ClosestMeshPoint(hit,0)
    state["equipment_error"] = max(state["equipment_error"],hit.DistanceTo(closest.Point))
    return hit.X, hit.Y, hit.Z


def mesh(mat):
    return batch(equipment_id,mat)


def loft(p, profiles, mat, n=24):
    mesh(mat).loft([ring(add(p,Z,h),r,n) for h,r in profiles],True)


def foot(p, top, radius=.32):
    s = c.EQUIPMENT_SPEC["foundation"]
    q = ground(p)
    mp = terrain_mesh_current.ClosestMeshPoint(G.Point3d(*q),0)
    nv = terrain_mesh_current.FaceNormals[mp.FaceIndex]
    normal = (nv.X,nv.Y,nv.Z)
    base, cap = add(q,normal,-s["socket"]*.25), add(q,normal,s["socket"])
    mesh("carbon").tube(base,cap,radius,s["segments"])
    mesh("steel").tube(cap,top,radius*.44,10)
    return q


def slab(p, width, depth, mat="carbon", round_pad=False):
    # 顶面整平；外缘下沿按地形逐点采样，形成低缘基础。
    s = c.EQUIPMENT_SPEC["foundation"]
    if round_pad:
        n = max(20, m.ceil(m.pi*width/s["step"]))
        boundary = ring(p,width/2,n)
    else:
        corners = [add(p,(x*width/2,y*depth/2,0)) for x,y in
                   ((-1,-1),(1,-1),(1,1),(-1,1))]
        boundary = []
        for a,b in zip(corners,corners[1:]+corners[:1]):
            n = m.ceil(m.dist(a,b)/s["step"])
            boundary.extend(add(a,sub(b,a),i/n) for i in range(n))
    sampled = [ground(q) for q in boundary]
    n = max(1,m.ceil(width/s["step"]))
    n_y = max(1,m.ceil(depth/s["step"]))
    interior = [ground(add(p,((i/n-.5)*width,(j/n_y-.5)*depth,0)))
                for i in range(1,n) for j in range(1,n_y)
                if not round_pad or ((i/n-.5)**2+(j/n_y-.5)**2)<.25]
    level = max(q[2] for q in sampled + interior + [p])+s["slab"]
    low = [add(q,Z,-s["socket"]*.25) for q in sampled]
    high = [(q[0],q[1],level) for q in boundary]
    skin = mesh(mat)
    skin.loft([low,high])
    hub = p[0],p[1],level
    for a,b in zip(high,high[1:]+high[:1]):
        skin.poly((hub,a,b))
    return hub


def tank(p, radius, height, mat="grp"):
    loft(p, [(0,.47*radius),(.12*height,.86*radius),(.27*height,radius),
             (.73*height,radius),(.88*height,.86*radius),(height,.47*radius)],mat)


def sabatier(p,s):
    r,h = s["vessel"],s["elevation"]
    loft(p,[(h+r*m.sin(a),r*m.cos(a)) for a in
            (-1.52+i*3.04/22 for i in range(23))],"steel",40)
    for z,w in ((h,.105),(h+r*.49,.049),(h-r*.49,.049)):
        ir = m.sqrt(r*r-(z-h)**2)
        mesh("carbon").tube(add(p,Z,z-w),add(p,Z,z+w),ir+.07,40,ir-.04)
    for i in range(s["feet"]):
        d = radial((i+.5)*m.tau/s["feet"])
        q = foot(add(p,d,s["spread"]),add(add(p,d,r*.75),Z,h-r*.65))
        brace = add(add(p,d,r*.70),Z,h-.52)
        mesh("carbon").tube(add(q,Z,.45),brace,.095)
    for sign in (-1,1):
        q = add(add(p,Y,sign*.61),Z,.52)
        tank(q,.40,.98)
        a,b = add(q,Z,.83),add(add(q,X,1.02),Z,.83)
        d = add(b,Z,1.42)
        mesh("trim").tube(a,b,.079)
        mesh("steel").tube(b,d,.082)
        mesh("carbon").tube(add(d,Z,-.19),d,.135)


def wind(p,s):
    q = slab(p,s["pad"]*2,s["pad"]*2,round_pad=True)
    H = s["height"]-(q[2]-p[2])
    loft(q,[(0,.80),(.24,.80),(.37,.58),(H*.36,.35),(H-.14,.19),(H,.16)],"steel")
    lower,upper = H*.37,H-.23
    for i in range(s["blades"]):
        rows = []
        for j in range(29):
            t = j/28
            d = radial(m.tau*(i/s["blades"]+t*s["turns"]))
            tangent = cross(Z,d)
            r = s["rotor"]*(.83+.17*m.sin(m.pi*t))
            a = add(add(q,Z,lower+(upper-lower)*t),d,r)
            rows.append([add(add(a,tangent,x),d,y) for x,y in
                         ((-.27,.065),(.21,.10),(.31,0),(.02,-.14),(-.29,-.06))])
            if j in (0,14,28):
                mesh("carbon").tube((q[0],q[1],a[2]),a,.081)
        mesh("grp").loft(rows[:24])
        mesh("trim").loft(rows[23:27])
        mesh("grp").loft(rows[26:])
        mesh("grp").poly(rows[0][::-1])
        mesh("grp").poly(rows[-1])
    for i in range(4):
        d = radial(i*m.pi/2)
        foot(add(p,d,s["pad"]*1.21),add(q,Z,1.65),.24)


def water(p,s):
    for i in range(3):
        d = radial(i*m.tau/3+m.pi/6)
        a = foot(add(p,d,s["spread"]),add(add(p,d,1.02),Z,4.45))
        e = radial((i+1)*m.tau/3+m.pi/6)
        mesh("carbon").tube(add(a,Z,.42),add(add(p,e,1.54),Z,2.65),.10)
        mesh("steel").tube(add(add(p,d,1.70),Z,2.22),add(add(p,e,1.70),Z,2.22),.10)
    loft(p,[(-.54,.27),(1.2,.27),(1.55,.39),(4.63,.38)],"carbon")
    q = add(p,X,.69)
    mesh("trim").tube(add(ground(q),Z,-.10),add(q,Z,5.38),.12)
    loft(p,[(4.18,.90),(4.48,1.12),(6.31,.94)],"carbon")
    for i in range(s["louvers"]):
        z = 4.48+i*.20
        loft(p,[(z,s["sluice"]),(z+.07,s["sluice"]-.12)],"steel",36)
    tank(add(p,Z,6.29),.89,s["height"]-6.29)


def rover(p,s):
    w,d = s["size"]
    q = slab(p,w,d)
    state["parking_z"]=q[2]
    for sign in (-1,1):
        xs = [-1.25,1.25]
        crest = [add(add(q,X,x),Y,sign*d/2) for x in xs]
        toe = [ground(add(v,Y,sign*.44)) for v in crest]
        mesh("steel").poly(crest+toe[::-1] if sign==1 else toe+crest[::-1])
        x = sign*s["charger_x"]
        a = add(add(q,X,x),Y,.96)
        mesh("steel").box(add(a,Z,.63),(.36,.38,1.26))
        mesh("liquid").box(add(add(a,Y,-.208),Z,1.02),(.25,.04,.14))
        mesh("trim").box(add(add(q,X,sign*1.56),Z,.009),(.067,3.51,.018))
    mesh("grp").box(add(q,Z,.68),s["body"])
    mesh("rover_glass").box(add(add(q,Y,.31),Z,1.12),(1.48,1.43,.33))
    for sign in (-1,1):
        for y in (-.94,0,.94):
            a = add(add(add(q,X,.81*sign),Y,y),Z,.34)
            b = add(a,X,.29*sign)
            mesh("carbon").tube(a,b,.33,10)
            mesh("steel").tube(b,add(b,X,.027*sign),.16,10)


def drone(p,s):
    w,d,h = s["shell"]
    q = slab(add(p,Y,s["bay_y"]),w,d)
    def arch(y,w,h):
        return [add(add(q,Y,y),(.5*w*m.cos(a),0,h*m.sin(a)))
                for a in (m.pi*i/20 for i in range(20,-1,-1))]
    body = mesh("grp")
    body.loft([arch(-d/2,w*.88,h*.88),arch(-d*.31,w,h),arch(d*.36,w,h),arch(d/2,w*.88,h*.88)])
    body.poly(arch(-d/2,w*.88,h*.88)[::-1])
    door = mesh("carbon")
    door.poly(arch(d/2,w*.83,h*.83))
    for i in range(4):
        mesh("steel").box(add(add(q,Y,d/2+.009),Z,.26+.20*i),(1.63-.16*i,.025,.032))
    pad = slab(add(p,Y,s["pad_y"]),2*s["pad"],2*s["pad"],round_pad=True)
    for size in ((1.60,.18,.02),(.18,1.60,.02)):
        mesh("trim").box(add(pad,Z,.010),size)


def build_equipment(terrain_mesh):
    global terrain_mesh_current, equipment_id
    terrain_mesh_current = terrain_mesh
    state["equipment_error"] = 0.0
    templates = {"sabatier":sabatier,"wind":wind,"water":water,"rover":rover,"drone":drone}
    coords = {}
    for equipment_id,(nominal,radius) in c.EQUIPMENT.items():
        kind = c.EQUIPMENT_TYPES[equipment_id]
        p = ground(nominal)
        coords[equipment_id] = p
        templates[kind](p,c.EQUIPMENT_SPEC[kind])
    return coords
