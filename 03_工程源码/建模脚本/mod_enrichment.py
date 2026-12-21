"""配套景观与建筑。总装注入阶段 2 批次、配置及地形采样函数。"""
import random

spec = c.LANDSCAPE


def xy(p):
    return tuple(p[:2])


def orient(a,b,p):
    return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])


def clip(poly,a,b,sign=1):
    out = []
    for p,q in zip(poly[-1:]+poly[:-1],poly):
        x,y = sign*orient(a,b,p),sign*orient(a,b,q)
        if (x<0)!=(y<0):
            ratio = x/(x-y)
            out.append(tuple(i+(j-i)*ratio for i,j in zip(p,q)))
        if y>=0:
            out.append(q)
    return out


def bounds(poly):
    x,y = zip(*poly)
    return min(x),min(y),max(x),max(y)


def overlap(a,b):
    return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]


def subtract(poly,mask):
    """将凸多边形差集拆成互不重叠的凸块。"""
    result = []
    for a,b in zip(mask,mask[1:]+mask[:1]):
        values = [orient(a,b,p) for p in poly]
        if max(values)<=0:
            return result+[poly]
        if min(values)<0:
            result.append(clip(poly,a,b,-1))
            poly = clip(poly,a,b)
    return result


def circle_mask(p,r,n=24):
    return [xy(q) for q in ring(p,r/m.cos(m.pi/n),n)]


def footprints():
    return [(p,r) for p,r in (*c.CABINS.values(),*c.EQUIPMENT.values())]+[
        (s["center"],s["radius"]) for s in c.ENRICHMENT.values()]


def road_obstacles():
    masks = [circle_mask(p,r+.04) for p,r in c.CABINS.values()]
    masks.extend(box_outline(p,*size) for p,size in c.NEW_SITES.values())
    for key,s in c.ENRICHMENT.items():
        r={"landing":5.5,"tower":1.15,"cargo":1.72,"comms":1.14,"lab":1.9,"brick":2.31}
        masks.append(circle_mask(s["center"],r[s["kind"]]))
    for key,(p,_) in c.EQUIPMENT.items():
        if c.EQUIPMENT_TYPES[key]=="rover":
            w,d = c.ROVER_SIZE
            masks.append(box_outline(p,w,d))
            for sign in (-1,1):
                masks.append(box_outline(add(p,Y,sign*(d/2+.22)),2.5,.44))
    # 架空连廊下仍为施工避让区。
    for a,b in c.CORRIDORS:
        p,q = c.CABINS[a][0],c.CABINS[b][0]
        side = cross(Z,ports(a,b)[2])
        w = c.CORRIDOR_SPEC["flange"]+spec["clearance"]
        masks.append([xy(add(p,side,-w)),xy(add(q,side,-w)),
                      xy(add(q,side,w)),xy(add(p,side,w))])
    return [(bounds(mask),mask) for mask in masks]


class Ground:
    """共享 Raycast，利用地形规则网格精确投影板带三角片。"""
    def __init__(self,mesh):
        self.mesh = mesh
        self.cache = {}
        self.n = c.TERRAIN_SPEC["cells"]
        self.step = c.TERRAIN_SIZE/self.n
        self.x0,self.y0 = [v-c.TERRAIN_SIZE/2 for v in c.ORIGIN[:2]]
        self.vertices = [(p.X,p.Y,p.Z) for p in mesh.Vertices]

    def hit(self,p):
        key = tuple(round(v,9) for v in p[:2])
        if key not in self.cache:
            self.cache[key] = sample(self.mesh,key)
        return self.cache[key]

    def tiles(self,poly):
        a,b,d,e = bounds(poly)
        i0,i1 = sorted(int((x-self.x0)/self.step) for x in (a,d))
        j0,j1 = sorted(int((y-self.y0)/self.step) for y in (b,e))
        for j in range(max(0,j0),min(self.n,j1+1)):
            for i in range(max(0,i0),min(self.n,i1+1)):
                idx = j*(self.n+1)+i
                k = idx+self.n+1
                for indices in ((idx,idx+1,k+1),(idx,k+1,k)):
                    u,v,w = [self.vertices[t] for t in indices]
                    part = poly
                    for p,q in ((u,v),(v,w),(w,u)):
                        if len(part)<3:
                            break
                        part = clip(part,p,q)
                    if len(part)<3:
                        continue
                    normal = cross(sub(v,u),sub(w,u))
                    yield [(x,y,u[2]-(normal[0]*(x-u[0])+normal[1]*(y-u[1]))/normal[2])
                           for x,y in part]


def face(buf,poly):
    """排除落在地形格线或裁切边上的零面积三角片。"""
    for b,d in zip(poly[1:],poly[2:]):
        a = poly[0]
        if m.hypot(*cross(sub(b,a),sub(d,a)))>1e-7:
            buf.poly((a,b,d))


def section(points,width):
    dirs = [unit(sub(b,a)) for a,b in zip(points,points[1:])]
    normals = [cross(Z,d) for d in dirs]
    edges = [mul(normals[0],width/2)]
    for v,w in zip(normals,normals[1:]):
        edges.append(mul(add(v,w),width/(2*(1+dot(v,w)))))
    edges.append(mul(normals[-1],width/2))
    if points[0]==points[-1]:
        v,w=normals[-1],normals[0]
        edges[0]=edges[-1]=mul(add(v,w),width/(2*(1+dot(v,w))))
    return edges


def roads(ground):
    masks = road_obstacles()
    covered = []
    stations = 0
    for name,(width,coords) in c.PATHS.items():
        points = [(*p,c.ORIGIN[2]) for p in coords]
        edges = section(points,width)
        buf = batch("enrich:"+name,"paving")
        markers = batch("enrich:路缘标桩","trim")
        distance = 0
        for a,b,v,w in zip(points,points[1:],edges,edges[1:]):
            length = m.dist(a,b)
            n = m.ceil(length/spec["sample"])
            axis = unit(sub(b,a))
            for j in range(n):
                t,s = j/n,(j+1)/n
                p,q = add(a,sub(b,a),t),add(a,sub(b,a),s)
                u,k = add(v,sub(w,v),t),add(v,sub(w,v),s)
                for center,edge in ((p,u),(q,k)):
                    for i in (-1,0,1):
                        ground.hit(add(center,edge,i))
                stations += 1
                outline = [xy(add(p,u,-1)),xy(add(q,k,-1)),xy(add(q,k)),xy(add(p,u))]
                bb = bounds(outline)
                pieces = [outline]
                for box,mask in (*masks,*covered):
                    if overlap(bb,box):
                        pieces = [out for piece in pieces for out in subtract(piece,mask)]
                        if not pieces:
                            break
                for piece in pieces:
                    for tile in ground.tiles(piece):
                        face(buf,[add(v,Z,spec["lift"]) for v in tile])
                if name=="巡检环路" and pieces and int(distance/spec["marker_spacing"]) != int((distance+length/n)/spec["marker_spacing"]):
                    for sign in (-1,1):
                        point = add(p,cross(Z,axis),sign*(width/2+.14))
                        if any(all(orient(a,b,xy(point))>=0 for a,b in zip(mask,mask[1:]+mask[:1]))
                               for box,mask in masks if box[0]<=point[0]<=box[2] and box[1]<=point[1]<=box[3]):
                            continue
                        if any(overlap((point[0]-.18,point[1]-.18,point[0]+.18,point[1]+.18),box)
                               for box,_ in covered):
                            continue
                        base = ground.hit(point)
                        markers.tube(base,add(base,Z,.23),.05,6)
                distance += length/n
            # 每个道路段的凸四边形用于后续道路相交处去重。
            covered.append((bounds(shape:=[xy(add(a,v,-1)),xy(add(b,w,-1)),xy(add(b,w)),xy(add(a,v))]),shape))
    return stations


def details(ground):
    rng = random.Random(spec["seed"])
    occupied = footprints()+state.get("base_rock_footprints",[])
    occupied.extend((p,m.hypot(*size)/2) for p,size in c.NEW_SITES.values())
    for mat,count,radii in (("rim",spec["craters"],(.72,1.53)),("scree",spec["rocks"],(.18,.63))):
        buf = batch("enrich:"+mat,mat)
        for _ in range(count):
            radius = rng.uniform(*radii)
            for attempt in range(1300):
                p = add(c.ORIGIN,radial(rng.random()*m.tau),rng.uniform(*spec["detail_radius"]))
                if c.path_clearance(p)>radius+.8 and all(c.distance(p,q)>radius+r+.22 for q,r in occupied):
                    break
            else:
                raise ValueError("微地形可用位置不足")
            occupied.append((p,radius))
            spin = rng.random()*m.tau
            if mat=="rim":
                # 中央保留原地形，内低外高的环带形成浅坑。
                count_edges = 20
                fringe = [rng.uniform(.84,1.) for _ in range(count_edges)]
                for a,b,h,k in ((.46,.68,0,.11),(.68,.83,.11,.21),(.83,1.,.21,0)):
                    inner,outer = [],[]
                    for i,f in enumerate(fringe):
                        d = radial(spin+i*m.tau/count_edges)
                        inner.append(add(ground.hit(add(p,d,radius*a*f)),Z,h*radius))
                        outer.append(add(ground.hit(add(p,d,radius*b*f)),Z,k*radius))
                    for i in range(count_edges):
                        # 匹配地形三角片，坡变位置保持接触。
                        corners = (inner[i-1],outer[i-1],outer[i],inner[i])
                        for u,v,w in ((corners[0],corners[1],corners[2]),(corners[0],corners[2],corners[3])):
                            base = [ground.hit(q) for q in (u,v,w)]
                            rise = [q[2]-r[2] for q,r in zip((u,v,w),base)]
                            area = orient(u,v,w)
                            for tile in ground.tiles([xy(u),xy(v),xy(w)]):
                                face(buf,[add(q,Z,(orient(v,w,q)*rise[0]+orient(w,u,q)*rise[1]+orient(u,v,q)*rise[2])/area)
                                          for q in tile])
            else:
                base = [ground.hit(q) for q in ring(p,radius,6,angle=spin)]
                crown = [add(ground.hit(q),Z,radius*rng.uniform(.33,.74))
                         for q in ring(p,radius*.48,6,angle=spin+.22)]
                buf.loft([base,crown])
                face(buf,crown)


def build_paths_and_craters(terrain_mesh):
    ground = Ground(terrain_mesh)
    stations = roads(ground)
    details(ground)
    state["path_stations"] = stations


def footing(ground,p,r,buf):
    center = ground.hit(p)
    poly = [xy(v) for v in ring(center,r,12)]
    tiles = list(ground.tiles(poly))
    for patch in tiles:
        face(buf,[add(v,Z,.045) for v in patch])
    for edge in terrain_edges(ground,poly,tiles):
        for a,b in zip(edge,edge[1:]):
            if m.dist(a,b)>1e-5:
                face(buf,(a,b,add(b,Z,.045),add(a,Z,.045)))
    return add(center,Z,.033)


def terrain_edges(ground,outline,tiles):
    vertices = [v for t in tiles for v in t]
    for a,b in zip(outline,outline[1:]+outline[:1]):
        # 只收集恰位于台基外缘的地形交点。
        d = (b[0]-a[0],b[1]-a[1])
        length = d[0]*d[0]+d[1]*d[1]
        hits = {0.:ground.hit(a),1.:ground.hit(b)}
        for q in vertices:
            if abs(orient(a,b,q))<1e-7:
                f = ((q[0]-a[0])*d[0]+(q[1]-a[1])*d[1])/length
                if 1e-7<f<1-1e-7:
                    hits[round(f,8)] = q
        yield [hits[k] for k in sorted(hits)]


def platform(ground,p,outline,buf):
    """水平顶面，底裙沿三角网的实际交线放样。"""
    levels = [ground.hit(p),*(ground.hit(v) for v in outline)]
    tiles = list(ground.tiles(outline))
    height = max(v[2] for v in (*levels,*(v for t in tiles for v in t)))+.15
    for edge in terrain_edges(ground,outline,tiles):
        for q,s in zip(edge,edge[1:]):
            if m.dist(q,s)>1e-5:
                face(buf,[q,s,(s[0],s[1],height),(q[0],q[1],height)])
    face(buf,[(x,y,height) for x,y in outline])
    return p[0],p[1],height


def box_outline(p,w,d):
    return [(p[0]+i*w/2,p[1]+j*d/2) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]


def tower(ground,p,s,out):
    """盘片绕同轴叠合，保持半径。两段伸缩梁始终低于轮毂。"""
    pv=c.PV
    r=pv["radius"]
    mode=c.PV_MODES.index(c.PV_MODE)
    reach=r+pv["inset"]-(pv["stroke"] if mode==2 else 0.)
    n=pv["petals"]
    tilt=m.radians(pv["tilt"])
    v=(0.,m.cos(tilt),m.sin(tilt))
    normal=cross(X,v)
    hub=add(p,Z,pv["height"])
    bridge=add(hub,Z,-.96)
    if r+pv["inset"]<=r or reach<=.65+r*m.sin(m.pi/n):
        raise ValueError("收拢盘片或满展盘内缘触及塔身")
    base=footing(ground,p,1.15,out("concrete"))
    steel,edge,accent,light=(out(k) for k in ("steel","carbon","trim","nav"))
    steel.loft([ring(add(base,Z,h),rad,12) for h,rad in
                ((0.,.62),(.86,.59),(1.31,.4),(pv["height"]-1.1,.235))],True)
    for i in range(6):
        foot=footing(ground,add(p,radial(i*m.pi/3),1.11),.22,out("concrete"))
        edge.tube(foot,add(base,Z,1.83),.098)
        steel.tube(foot,add(foot,Z,.125),.163)
    for h,rad in ((.37,.638),(1.48,.424),(6.82,.319),(8.64,.279)):
        q=add(base,Z,h)
        accent.tube(q,add(q,Z,.12),rad,16)
    edge.tube(add(bridge,Z,-.29),add(bridge,Z,.28),.391,16)
    accent.tube(add(bridge,Z,.28),add(bridge,Z,.45),.292,16)
    light.tube(add(bridge,Z,.45),add(bridge,Z,.56),.172,16)
    for sign in (-1,1):
        d=mul(X,sign)
        def at(x,z=0.):
            return add(add(bridge,d,x),Z,z)
        # 两级套筒在最短、最长位置仍有重叠，不让斜撑跟随外段伸缩。
        steel.box(at(1.03),(2.06,.38,.40))
        edge.box(at((1.92+reach)/2),(reach-1.92,.283,.27))
        accent.box(at(2.015),(.14,.424,.45))
        steel.box(at(reach-.172),(.11,.32,.32))
        edge.tube(at(0,-2.04),at(1.88,-.16),.108)
        steel.tube(at(.08,-1.44),at(1.11,-.19),.047)
        for y in (-.14,.14):
            out("azure").tube(add(at(.31,-.24),Y,y),add(at(reach,-.24),Y,y),.023,7)
        center=add(hub,d,reach)
        edge.tube(at(reach,-.25),add(center,normal,-.36),.16,14)
        steel.tube(add(center,normal,-.46),add(center,normal,.46),.32,24)
        accent.tube(add(center,normal,.46),add(center,normal,.52),.255,20)
        light.tube(add(center,normal,.52),add(center,normal,.54),.139,16)
        for i in range(n):
            # 盘片叠放时轴向层距 5 cm，层内径向骨架与电池板共同绕轴转动。
            angle=s["sign"]*m.pi/2+(i*m.tau/n if not mode else 0.)
            mid=add(center,normal,(i-(n-1)/2)*.05 if mode else 0.)
            def point(a,dist,h=0.):
                return add(add(add(mid,X,dist*m.cos(a)),v,dist*m.sin(a)),normal,h)
            lo=angle-m.pi/n+.003
            hi=angle+m.pi/n-.003
            steel.tube(point(lo,.275),point(lo,r),.015,6)
            for k in range(3):
                a=lo+(hi-lo)*k/3
                b=lo+(hi-lo)*(k+1)/3
                edge.tube(point(a,r-.018),point(b,r-.018),.018,6)
                for j in range(4):
                    start=.31+j*(r-.31)/4
                    end=start+(r-.31)/4-.023
                    leaf=out("cell" if (i+j)%3==0 else "solar")
                    pts=[point(a,start),point(a,end),point(b,end),point(b,start)]
                    leaf.loft([[add(q,normal,-.013) for q in pts],pts],True)
                if not k:
                    for dist in (1.22,2.14,3.07):
                        out("azure").tube(point(lo,dist,.004),point(hi,dist,.004),.009,5)
    state.setdefault("solar",{})[s["sign"]]=dict(mode=c.PV_MODE,reach=reach,
        height=hub[2]-p[2],diameter=2*r,aisle=pv["gap"]-c.PATHS["光伏"][0])


def brickworks(ground,p,s,out):
    """仓储舱南侧的料斗、输送带、液压成型模具和错缝码垛台。"""
    base=platform(ground,p,box_outline(p,4.65,2.34),out("concrete"))
    def pt(x,y,h):
        return add(base,(x,y,h))
    def box(k,x,y,h,w,d,t):
        out(k).box(pt(x,y,h),(w,d,t))
    for x in (-1.96,-.99,.59,1.96):
        for y in (-.35,.35):
            box("carbon",x,y,.31,.12,.12,.62)
    box("steel",0,0,.58,4.36,1.02,.15)
    box("carbon",0,0,.689,4.28,.82,.073)
    for i in range(19):
        x=-2.04+i*.225
        out("steel").tube(pt(x,-.4,.735),pt(x,.4,.735),.041,9)
    for y in (-.488,.488):
        box("trim",0,y,.712,4.36,.064,.16)
    def throat(z,w,d):
        return [pt(-1.5+x*w/2,y*d/2,z) for x,y in ((-1,-1),(1,-1),(1,1),(-1,1))]
    out("steel").loft([throat(.82,.34,.36),throat(1.55,1.23,1.21),throat(1.81,1.23,1.21)])
    out("brick").poly(throat(1.69,1.22,1.2))
    for sign in (-1,1):
        box("carbon",-1.5,sign*.556,1.05,.114,.114,1.07)
        box("trim",-1.5,sign*.611,1.67,1.25,.026,.074)
    for i in (-1,1):
        for j in (-1,1):
            out("steel").tube(pt(i*.51,j*.53,.65),pt(i*.51,j*.53,2.08),.059)
    box("trim",0,0,2.02,1.26,1.25,.18)
    out("carbon").tube(pt(0,0,1.6),pt(0,0,2.29),.26,16)
    out("steel").tube(pt(0,0,1.22),pt(0,0,1.65),.14,16)
    box("carbon",0,0,1.18,.86,.77,.16)
    box("clay",0,0,.882,.80,.68,.21)
    box("screen",-.12,-.595,1.67,.36,.083,.33)
    box("nav",-.12,-.646,1.71,.27,.021,.14)
    for x in (.83,1.29,1.75):
        for i in range(3):
            for j in range(1 if x<1 else 3):
                box(("brick","clay")[(i+j)%2],x,(i-1)*.25,.866+j*.188,.426,.233,.174)
    for y in (-1.05,1.05):
        box("trim",0,y,.008,4.38,.07,.016)


def landing(ground,p,s,out):
    radius = s["radius"]
    outline = [xy(q) for q in ring(p,radius,64)]
    top = platform(ground,p,outline,out("concrete"))
    for size in ((radius*1.46,.53,.016),(.53,radius*1.46,.016)):
        # 交叉区域只铺一层，免除共面闪烁。
        if size[0]>.53:
            out("grp").box(add(top,Z,.008),size)
        else:
            run = (size[1]-.53)/2
            for sign in (-1,1):
                out("grp").box(add(add(top,Y,sign*(.265+run/2)),Z,.008),(.53,run,.016))
    for i in range(4):
        q = add(top,radial(m.pi/4+i*m.pi/2),radius-.37)
        out("carbon").tube(q,add(q,Z,.24),.115,12)
        out("nav").tube(add(q,Z,.24),add(q,Z,.34),.12,12)


def auxiliary(ground,p,kind,out):
    cargo = kind=="cargo"
    w,d = (2.96,2.36) if cargo else (3.25,2.55)
    top = platform(ground,p,box_outline(p,w,d),out("concrete"))
    center = add(top,X,-.24)
    out("grp").box(add(center,Z,.70),(w-.65,d-.17,1.40))
    corners = box_outline(center,w-.61,d-.13)
    roof = [[(x,y,z) for x,y in pts] for z,pts in (
        (top[2]+1.38,corners),(top[2]+1.94,box_outline(center,w-.98,d-.81)))]
    out("grp").loft(roof,True)
    out("port").box(add(add(center,Y,-d/2+.055),Z,1.02),(1.05,.07,.39))
    out("trim").box(add(add(center,Y,-d/2+.025),Z,.22),(w-.66,.043,.13))
    for sign in (-1,1):
        q = add(p,(w/2+.28,sign*.71,0.))
        base = footing(ground,q,.30,out("concrete"))
        if cargo:
            out("steel").tube(base,add(base,Z,1.40),.31,18)
            out("carbon").tube(add(base,Z,1.40),add(base,Z,1.50),.27,18)
        else:
            at = add(base,Z,.50)
            out("steel").tube(add(at,Y,-.48),add(at,Y,.48),.30,18)
            out("carbon").tube(base,at,.18,10)
    if not cargo:
        q = add(add(top,X,-w/2),Z,.77)
        out("steel").tube(q,add(q,X,-.66),.21,16)
        out("trim").tube(add(q,X,-.66),add(q,X,-.79),.25,16,.17)


def comms(ground,p,s,out):
    feet = [footing(ground,v,.24,out("concrete")) for v in ring(p,.84,3)]
    top = max(v[2] for v in feet)+5.48
    levels = [feet]
    for i in range(1,6):
        levels.append(ring((p[0],p[1],top-(5-i)*.95),.84-.10*i,3))
    for bottom,upper in zip(levels,levels[1:]):
        for i,(a,b) in enumerate(zip(bottom,upper)):
            out("steel").tube(a,b,.065,8)
            out("carbon").tube(a,upper[(i+1)%3],.043,8)
            out("steel").tube(b,upper[(i+1)%3],.044,8)
    pivot = (p[0],p[1],top)
    axis = unit((-.33,.42,.85))
    u,v = basis(axis)
    n = 40
    dish = out("grp")
    for j in range(6):
        inner,outer = j*1.27/6,(j+1)*1.27/6
        rim = ring(add(pivot,axis,.37*(outer/1.27)**2),outer,n,u,v)
        if j:
            dish.loft([rim,last])
        else:
            for i in range(n):
                face(dish,(pivot,rim[i-1],rim[i]))
        last = rim
    feed = add(pivot,axis,1.04)
    for t in (0,13,26):
        out("carbon").tube(last[t],feed,.028,8)
    out("trim").tube(feed,add(feed,axis,.21),.10,12)


def build_solar_and_extra_buildings(terrain_mesh):
    ground = Ground(terrain_mesh)
    models = dict(tower=tower,brick=brickworks,landing=landing,comms=comms)
    result = {}
    for key,s in c.ENRICHMENT.items():
        p = ground.hit(s["center"])
        result[key] = p
        def out(mat):
            return batch(key,mat)
        if s["kind"] in ("lab","cargo"):
            auxiliary(ground,p,s["kind"],out)
        else:
            models[s["kind"]](ground,p,s,out)
    return result


def refresh_all_with_enrichment():
    """用项目总装入口刷新配套和放样，保留已有几何 GUID。"""
    return refresh()
