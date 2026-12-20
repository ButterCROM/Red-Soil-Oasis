"""多边形舱壳、舷窗、锁扣、吊环和承重节点。"""


def window(p, normal, tangent, s):
    w,h = s["window"]
    d,r,f = s["depth"],s["corner"],s["frame"]

    def outline(offset, inset):
        a,b = w/2-inset,h/2-inset
        v = r-inset/2
        origin = add(p,normal,offset)
        return [add(add(origin,tangent,x),Z,y) for x,y in
                ((a-v,-b),(a,-b+v),(a,b-v),(a-v,b),(-a+v,b),(-a,b-v),(-a,-b+v),(-a+v,-b))]

    batch("portholes","carbon").loft([outline(-.026,0),outline(d,0),outline(d,f),outline(-.026,f)],loop=True)
    batch("portholes","port").loft([outline(-.025,f),outline(.77*d,f)],True)
    batch("sill","steel").box(add(add(p,Z,-h/2),normal,d/2),(w*.68,d*1.25,f*.52),
                              tangent,mul(normal,-1),Z)


def leg_layout():
    """按舱底几何参数计算挂点，坡度变化时复用。"""
    result = []
    for key,(p,radius) in c.CABINS.items():
        if key == c.GH_ID:
            continue
        wing = int(key != c.CORE_ID)
        n = c.MODULE_SPEC["sides"][wing]
        toward = sub(c.CABINS[c.CORE_ID][0],p)
        angle = m.atan2(toward[1],toward[0]) if wing else 0.
        reach = (apothem(key)-c.MODULE_SPEC["bevel"])/m.cos(m.pi/n)
        result.extend(mounts(key,p,reach-c.LEGS_SPEC["inset"],angle,c.LEGS_SPEC["counts"][wing]))
    return result


def open_shell(key,p,rows,normals):
    shell=batch(key,"grp")
    shell.loft(rows[:2])
    shell.loft(rows[2:])
    shell.poly(rows[0][::-1])
    garden_room = key==c.GARDEN_ID
    if garden_room:
        roof = add(p,Z,c.MODULE_SPEC["height"])
        skylight = [add(roof,sub(q,roof),.57) for q in rows[-1]]
        shell.loft([rows[-1],skylight])
        batch("roof","skylight").poly(skylight)
        for a,b in zip(skylight[-1:]+skylight[:-1],skylight):
            batch("roof","carbon").tube(a,b,.046)
    else:
        shell.poly(rows[-1])
    for i,d in enumerate(normals):
        j=(i+1)%len(normals)
        if abs(d[1])<.999:
            shell.poly([rows[1][i],rows[1][j],rows[2][j],rows[2][i]])
            continue
        mid=add(add(p,d,apothem(key)),Z,c.CORRIDOR_SPEC["height"])
        t=cross(Z,d)
        view=garden_room and d[1]>0
        half=c.SIDE_LEN/2
        high=c.MODULE_SPEC["height"]/2-c.MODULE_SPEC["bevel"]
        if view:
            # 北侧通景窗，分三块透明玻璃。
            def frame(w,h):
                return [add(add(mid,t,i*w),Z,j*h) for i,j in ((1,1),(-1,1),(-1,-1),(1,-1))]
            shell.loft([frame(half,high),frame(1.57,.96)])
            batch("panorama","carbon").loft([frame(1.57,.96),frame(1.48,.87)])
            batch("panorama","skylight").poly(frame(1.48,.87))
            for x in (-.92,.92):
                batch("panorama","steel").box(add(mid,t,x),(.036,.08,1.76))
            continue
        inner=profile(mid,t,c.CORRIDOR_SPEC["inner"])
        # 四个角分别扇形拼接到实体外框，直边拼成四边形。
        for k,(sx,sz) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            corner=add(add(mid,t,sx*half),Z,sz*high)
            following=add(add(mid,t,-sz*half),Z,sx*high)
            for l in range(k*7,k*7+6):
                shell.poly([corner,inner[l+1],inner[l]])
            shell.poly([corner,following,inner[(k*7+7)%28],inner[k*7+6]])
        batch("reveal","carbon").loft([inner,[add(q,d,-.085) for q in inner]])
        if key==c.CORE_ID and d[1]>0 and not c.GARDEN_INSTALLED:
            batch("north-cap","steel").loft([inner,[add(q,d,.125) for q in inner]],True)
        if key=="WING-02":
            tag="outer" if d[1]<0 else "inner"
            if c.AIRLOCK in ("密闭","内门" if tag=="outer" else "外门"):
                batch("door-"+tag,"deck").loft([[add(q,d,z) for q in inner] for z in (-.08,-.02)],True)
            for side in (-1,1):
                batch("jamb","trim").box(add(mid,t,1.21*side),(.12,.18,1.90))
                batch("jamb","lamp").box(add(add(mid,t,1.21*side),d,-.1),(.04,.04,1.48))
            if tag=="outer":
                batch("canopy","carbon").box(add(add(mid,Z,1.24),d,.24),(2.74,.68,.14))
                batch("canopy","lamp").box(add(add(mid,Z,1.16),d,.44),(2.38,.038,.025))
    # 步道板在外墙内沿齐平，下面为架空设备夹层。
    level=c.FLOOR_Z
    floor=[(*v[:2],level) for v in rows[1]]
    batch("floor","oak" if garden_room else "deck").loft([[add(v,Z,-.12) for v in floor],floor],True)
    if garden_room:
        garden.furnish((*p[:2],level))
    else:
        for sign in (-1,1):
            k=(*p[:2],level+.005)
            batch("walk","lamp").box(add(k,X,sign*.77),(.026,2*apothem(key),.01))
            q=add(k,X,sign*(apothem(key)*.6))
            batch("bench","carbon").box(add(q,Z,.21),(.53,1.98,.42))
            batch("bench","oak").box(add(q,Z,.45),(.59,2.05,.065))
            batch("bench","linen").box(add(add(q,X,.24*sign),Z,.68),(.095,2.,.42))
            batch("ceiling","lamp").box(add(add(k,X,sign*1.1),Z,2.7),(.09,3.85,.065))


def build_core_modules():
    s, l = c.MODULE_SPEC, c.LEGS_SPEC
    h,b = s["height"],s["bevel"]
    centers = {}
    for key,(p,_) in c.CABINS.items():
        if key == c.GH_ID:
            continue
        centers[key] = p
        wing = int(key != c.CORE_ID)
        n = s["sides"][wing]
        a = apothem(key)
        toward = sub(c.CABINS[c.CORE_ID][0],p)
        angle = m.atan2(toward[1],toward[0]) if wing else 0.
        connected = [mul(ports(i,j)[2],1 if key==i else -1)
                     for i,j in c.CORRIDORS if key in (i,j)]
        normals = [radial(angle+i*m.tau/n) for i in range(n)]
        assert all(max(dot(d,v) for v in normals) > 1-1e-9 for d in connected)
        if key in c.LEVELS:
            habitat.build(key,p,normals,connected)
            continue
        profile = [(0,a-b),(b,a),(h-b,a),(h,a-b)]
        shell = batch(key,"grp")
        rows=[ring(add(p,Z,z),ap/m.cos(m.pi/n),n,angle=angle-m.pi/n) for z,ap in profile]
        opened=key in (c.CORE_ID,"WING-02",c.GARDEN_ID)
        if opened:
            open_shell(key,p,rows,normals)
        else:
            shell.loft(rows,True)
            assert shell.finish().IsClosed
        for i,d in enumerate(normals):
            t = cross(Z,d)
            if not (opened and abs(d[1])>.999) and all(dot(d,v)<.999 for v in connected):
                window(add(add(p,d,a),Z,h/2),d,t,s)
            corner = radial(angle+(i+.5)*m.tau/n)
            tang = cross(Z,corner)
            eye = s["eye"]
            q = add(add(p,Z,h+eye*.72),corner,(a-b)/m.cos(m.pi/n)-s["inset"])
            batch("eyes","steel").tube(add(q,tang,-eye*.36),add(q,tang,eye*.36),eye,12,eye*.55)
            latch = s["latch"]
            k = add(add(add(p,Z,b+latch[2]),d,a+latch[1]/2),t,c.SIDE_LEN/2-s["inset"])
            batch("locks","carbon").box(k,latch,t,mul(d,-1),Z)
            batch("locks","trim").box(add(k,d,latch[1]/2),mul(latch,.61),t,mul(d,-1),Z)
    return leg_layout(), centers
