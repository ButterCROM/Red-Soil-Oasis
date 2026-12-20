"""带贯通入口的测地线穹顶、液体培养管与中心平台。"""
import Rhino.Geometry as G


def geodesic(level):
    # 顶点朝上的二十面体，第一次细分即产生完整赤道。
    z = 1/m.sqrt(5)
    top = ring(mul(Z,z),2*z,5)
    bottom = ring(mul(Z,-z),2*z,5,angle=m.pi/5)
    tris = []
    for i in range(5):
        j = (i+1)%5
        tris.extend([(Z,top[i],top[j]),(top[i],bottom[i],top[j]),
                     (top[j],bottom[i],bottom[j]),(mul(Z,-1),bottom[j],bottom[i])])
    for _ in range(level):
        new = []
        for a,b,d in tris:
            e,f,g = unit(add(a,b)),unit(add(b,d)),unit(add(d,a))
            new.extend([(a,e,g),(e,b,f),(g,f,d),(e,f,g)])
        tris = [t for t in new if min(v[2] for v in t)>=-1e-10]
    return tris


def cut(poly, plane, keep):
    out = []
    for a,b in zip(poly[-1:]+poly[:-1],poly):
        x,y = plane(a)*keep,plane(b)*keep
        if (x<0) != (y<0):
            out.append(add(a,sub(b,a),x/(x-y)))
        if y>=0:
            out.append(b)
    return out


def dome(p,r,s,port,axis):
    spec = c.CORRIDOR_SPEC
    throat = spec["throat"]
    side = cross(Z,axis)
    center = add(p,Z,s["base"])
    film,frame = batch("ETFE","film"),batch("geodesic","steel")
    edges, seam = set(), {}
    # 同一圆角矩形向东投影，切开气枕和杆件，保留下沿与步道间余量。
    shape = profile(port,side,throat)
    n = len(shape)
    planes = []
    perimeter_target = 0.
    for a,b in zip(shape,shape[1:]+shape[:1]):
        normal = unit(cross(sub(b,a),axis))
        planes.append(lambda v,d=normal,p=a: dot(sub(p,v),d))
        perimeter_target += m.dist(a,b)

    def near(vertices):
        if min(dot(sub(v,p),axis) for v in vertices)>=0:
            return False
        for d in (side,Z):
            vals = [dot(sub(v,port),d) for v in vertices]
            if min(vals)>throat or max(vals)<-throat:
                return False
        return True

    def patch(poly):
        for j in range(1,len(poly)-1):
            a,b,d = poly[0],poly[j],poly[j+1]
            if m.hypot(*cross(sub(b,a),sub(d,a)))>1e-8 and min(m.dist(a,b),m.dist(b,d),m.dist(d,a))>5e-6:
                film.poly([a,b,d])

    def trim(tri):
        if not near(tri) or any(max(map(f,tri)) < 0 for f in planes):
            film.poly(tri)
            return
        remain = tri
        for f in planes:
            if not remain:
                return
            if min(map(f,remain))<0:
                patch(cut(remain,f,-1))
                remain = cut(remain,f,1)
        for v in remain:
            if min(map(abs,(f(v) for f in planes)))<1e-7:
                seam[tuple(round(x,6) for x in v)] = v

    def rod(a,b):
        lo,hi = 0.,1.
        if near((a,b)):
            for f in planes:
                x,y = f(a),f(b)
                if max(x,y)<0:
                    lo,hi = 1.,0.
                    break
                if x<0:
                    lo = max(lo,x/(x-y))
                elif y<0:
                    hi = min(hi,x/(x-y))
        else:
            lo,hi = 1.,0.
        for l,h in ([(0.,1.)] if lo>=hi else [(0.,lo),(hi,1.)]):
            if (h-l)*m.dist(a,b)>1e-5:
                frame.tube(add(a,sub(b,a),l),add(a,sub(b,a),h),s["strut"],8)

    for tri in geodesic(s["level"]):
        vs = [add(center,d,r) for d in tri]
        middle = mul(add(add(*vs[:2]),vs[2]),1/3)
        apex = add(middle,unit(sub(middle,center)),s["puff"])
        for a,b in zip(vs,vs[1:]+vs[:1]):
            trim([a,b,apex])
            edge = tuple(sorted((a,b)))
            if edge not in edges:
                edges.add(edge)
                rod(a,b)
    def phase(v):
        return m.atan2(v[2]-port[2],dot(sub(v,port),side))
    rim = sorted(seam.values(),key=phase)
    assert len(rim)>=n and min(dot(sub(v,port),axis) for v in rim)>0
    # 裁切边在轴向有起伏，在法兰面上的投影必须完整覆盖入口周长。
    projected = [add(v,axis,-dot(sub(v,port),axis)) for v in rim]
    perimeter = sum(m.dist(a,b) for a,b in zip(projected,projected[1:]+projected[:1]))
    assert abs(perimeter-perimeter_target) < c.STAGE_TOL, perimeter
    assert all(film.finish().ClosestPoint(G.Point3d(*v)).DistanceTo(G.Point3d(*v)) < c.STAGE_TOL
               for v in rim)
    state["seam"] = rim


def farm(p,r,s):
    """两排通长培养管，中排只保留东段。所有培养架从原温室地坪起算。"""
    deck_z = c.FLOOR_Z+c.STOREY
    dz = deck_z-p[2]
    walk = c.CORRIDOR_SPEC["walkway"]
    stop = s["platform"]
    assert 0 < stop < s["center_start"] and dz > 0
    # 前端窄桥接中心观景平台，地坪以下保留管线检修空间。
    rail_y=walk/2+.05
    for lo,hi,w in ((-r,-stop,walk+.16),(-stop,stop,2*stop)):
        k=(p[0]+(lo+hi)/2,p[1],deck_z-.055)
        batch("observation","deck").box(k,(hi-lo,w,.11))
        for sign in (-1,1):
            batch("observation","lamp").box(add(k,(0.,sign*(w/2-.036),.059)),(hi-lo,.025,.008))
    for x in (-r+.65,-stop+.08,stop-.08):
        for sign in (-1,1):
            u=add(p,(x,sign*.7,0))
            batch("observation","carbon").tube(u,add(u,Z,dz-.11),.07)
    rails = batch("observation","steel")
    for sign in (-1,1):
        pts = [add(p,(x,sign*y,dz)) for x,y in ((-r+.55,rail_y),(-2.,rail_y),(-stop,rail_y),
                                                  (-stop,stop),(stop,stop))]
        for v in pts:
            rails.tube(v,add(v,Z,.92),.019)
        for a,b in zip(pts,pts[1:]):
            rails.tube(add(a,Z,.92),add(b,Z,.92),.024)
    for y in (-s["spacing"],0.,s["spacing"]):
        top=s["tube_top"]
        reach=m.sqrt((r-s["reserve"])**2-(abs(y)+s["tray"]/2)**2-(top+.1)**2)
        lo=-reach if y else s["center_start"]
        assert reach>lo
        state.setdefault("clearance",[]).append(abs(y)-s["tray"]/2-stop if y else lo-stop)
        assert min(state["clearance"])>0.
        span=reach-lo
        mid=add(p,((lo+reach)/2,y,0))
        rack=batch("culture","carbon")
        rack.box(add(mid,Z,.17),(span,s["tray"],.34))
        for side in (-1,1):
            q=add(mid,X,side*(span/2-.05))
            rack.tube(q,add(q,Z,top+.07),.05)
            batch("culture","trim").tube(add(q,Z,top-.14),add(q,Z,top),.063)
        for h in (s["tube_bottom"],top):
            batch("manifold","steel").box(add(mid,Z,h),(span,.48,.092))
            for side in (-1,1):
                batch("lights","lamp").box(add(mid,(0,side*.245,h)),(span,.03,.044))
        count=int((span-.14)/s["pitch"])
        for j in range(count):
            q=add(mid,X,(j-(count-1)/2)*s["pitch"])
            a,b=add(q,Z,s["tube_bottom"]+.045),add(q,Z,top-.045)
            rad=s["tube_radius"]
            batch("culture","glass").tube(a,b,rad,14,rad*.92)
            batch("algae","liquid").tube(a,add(b,Z,-.10-.03*(j%3)),rad*.89,14)
            for pt,sgn in ((a,1),(b,-1)):
                batch("clamps","steel").tube(pt,add(pt,Z,sgn*.056),rad+.014,12,rad)
            for t in (.35,.72,1.11):
                batch("culture","sage").tube(add(a,Z,t),add(a,Z,t+.014),rad*.915,12)
    state["farm_floor"] = (p[2],deck_z)


def build_greenhouse():
    s = c.GREENHOUSE_SPEC
    p,r = c.CABINS[c.GH_ID]
    start,stop,axis = ports(c.CORE_ID,c.GH_ID)
    floor = add(p,Z,s["base"])
    batch("foundation","carbon").tube(p,floor,r,64,r-s["rim"])
    batch("floor","steel").tube(p,floor,r-s["rim"],64)
    dome(p,r,s,stop,axis)
    farm(floor,r,s)
    return leg_layout()


def leg_layout():
    p,r = c.CABINS[c.GH_ID]
    return mounts(c.GH_ID,p,r-c.GREENHOUSE_SPEC["rim"]/2,0.,c.LEGS_SPEC["counts"][2])
