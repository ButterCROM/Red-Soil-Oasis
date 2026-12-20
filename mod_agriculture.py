"""生产双棚与处理站。共用气闸与双棚等高，棚基落点逐一贴地。"""

def build_agriculture(mesh):
    sites=c.NEW_SITES
    one,two="FARM-01","FARM-02"
    (x,y,_),(width,depth)=sites[one]
    r=width/2
    south=y-depth/2
    mid=(x+sites[two][0][0])/2
    left,right=x+r,sites[two][0][0]-r
    def base(key,mat):
        return batch(key,mat)
    def sample_at(x,y):
        return sample(mesh,(x,y))
    points={k:sample(mesh,sites[k][0]) for k in (one,two)}
    # 两棚和前室使用同一平台。高差由独立调平脚吸收。
    feet=[sample_at(u,v) for u in (x-r+.16,left-.16,right+.16,right+width-.16)
          for v in (south+.14,y,south+depth-.14)]
    z=max(p[2] for p in feet)+.32
    state["agri_z"]=z
    for foot in feet:
        base("agri","carbon").tube(foot,add(foot,Z,.08),.18)
        base("agri","steel").tube(add(foot,Z,.08),(*foot[:2],z-.14),.104)
    for key in (one,two):
        x=points[key][0]
        inward=1 if key==one else -1
        frame,skin=base(key,"grp"),base(key,"skylight")
        def p(u,v,h=0):
            return x+u,south+v,z+h
        def arch(v):
            return [p(-r*m.cos(t),v,1.69+1.49*m.sin(t)) for t in (i*m.pi/14 for i in range(15))]
        frame.box(p(0,depth/2,-.08),(width,depth,.16))
        # 拱顶下的侧面入口延伸到拱脚以上，顶部用挑高侧带接合。
        def curve(v):
            return [add(a,Z,.6) for a in arch(v)]
        skin.loft([curve(0),curve(depth)])
        for j in range(6):
            v=depth*j/5
            arc=curve(v)
            for a,b in zip(arc,arc[1:]):
                frame.tube(a,b,.044,6)
            for sign in (-1,1):
                if sign!=inward or j!=1:
                    frame.tube(p(sign*r,v),p(sign*r,v,2.29),.044,6)
        for v,sign in ((0,-1),(depth,1)):
            cap=[p(-r,v)]+curve(v)+[p(r,v)]
            skin.poly(cap[::-1] if sign==-1 else cap)
            frame.box(p(0,v,.135),(width,.07,.27))
            frame.box(p(0,v,1.56),(width,.05,.053))
        for sign in (-1,1):
            u=sign*r
            zones=[(0,depth)] if sign!=inward else [(0,.38),(1.76,depth)]
            for a,b in zones:
                skin.box(p(u,(a+b)/2,1.145),(.022,b-a,2.29))
                frame.box(p(u,(a+b)/2,.14),(.09,b-a,.28))
            if sign==inward:
                for v in (.38,1.76):
                    base(key,"carbon").box(p(u,v,1.12),(.15,.095,2.24))
                base(key,"carbon").box(p(u,1.07,2.225),(.15,1.48,.13))
            start=2.02 if sign==inward else .24
            length=depth-start-.22
            # 叶菜和块茎采用不同种植深度、叶形与颜色。
            h=.65 if key==one else .49
            u=sign*1.09
            tray=base(key,"steel")
            tray.box(p(u,start+length/2,h),(.83,length,.24 if key==one else .48))
            base(key,"bark").box(p(u,start+length/2,.765),(.75,length-.08,.12))
            for v in (start+.1,depth-.32):
                tray.box(p(u,v,h/2),(.64,.094,h))
            for i in range(int(length/.33)):
                v=start+.19+i*.33
                for k in (-1,1):
                    a=p(u+.178*k,v,.818)
                    for j in range(3):
                        d=radial(j*m.tau/3+i*.71)
                        b=add(add(a,d,.109 if key==one else .067),Z,.18 if key==one else .295)
                        base(key,("sage" if j%2 else "plant") if key==one else "leaf").tube(a,b,.079 if key==one else .047,5)
                    if key==two:
                        base(key,"grain").tube(a,add(a,Z,.059),.074,7)
            base(key,"lamp").box(p(u,start+length/2,2.11),(.063,length,.058))
            for v in (start+.24,depth-.44):
                tray.tube(p(u,v,2.13),p(u,v,3.393),.012,5)
    # 双棚北侧的供回管横跨中缝，以轻型管托固定。
    for v in (20.15,20.45):
        base("agri","steel").box((mid,v,state["agri_z"]+.065),(right-left,.072,.053))
    w=right-left
    air=base("agri","grp")
    air.box((mid,south+1.08,z-.08),(w,2.16,.16))
    air.box((mid,south+1.08,z+2.38),(w,2.16,.19))
    air.box((mid,south+2.11,z+1.15),(w,.1,2.3))
    air.box((mid,south,z+2.22),(w,.12,.14))
    for sign in (-1,1):
        air.box((mid+sign*(w/2-.16),south,z+1.08),(.32,.13,2.16))
        base("agri","trim").box((mid+sign*(w/2-.32),south-.072,z+1.08),(.062,.09,2.13))
    base("agri","lamp").box((mid,south-.079,z+2.22),(1.44,.05,.06))
    # 从巡检路上升至前室。按实测高差向南延伸或采用一级过渡。
    toe=sample_at(mid,south-.98)
    bottom=toe[2]+c.LANDSCAPE["lift"]
    steps=max(1,m.ceil((z-bottom)/.18))
    for i in range(steps):
        air.box((mid,south-(i+.5)*.98/steps,z-(z-bottom)*i/steps-.055),(1.47,.98/steps,.11))
    state["farm_steps"]=(steps,(z-bottom)/steps)
    return points


def build_station(mesh,key):
    """带保温外壳的处理站或电池舱。"""
    center,(w,d)=c.NEW_SITES[key]
    x,y,_=p=sample(mesh,center)
    feet=[sample(mesh,(x+i*(w/2-.20),y+j*(d/2-.20))) for i in (-1,1) for j in (-1,1)]
    z=max(q[2] for q in feet)+.31
    def obj(mat):
        return batch(key,mat)
    for q in feet:
        obj("carbon").tube(q,(*q[:2],z-.12),.147)
    obj("steel").box((x,y,z-.06),(w,d,.12))
    if key=="EQ-TREATMENT":
        obj("grp").box((x,y+.38,z+.92),(w-.17,1.38,1.84))
        for i,system in enumerate(("water","nutrient")):
            a=(x+(i-.5)*1.03,y-.69,z)
            obj("steel").tube(a,add(a,Z,1.69),.404,20)
            obj(system+"_band").tube(add(a,Z,1.17),add(a,Z,1.32),.414,20)
            obj("carbon").tube(add(a,Z,1.69),add(a,Z,1.85),.21)
        obj("carbon").box((x,y+1.075,z+.85),(.98,.055,1.7))
    else:
        obj("grp").box((x,y,z+1.06),(w-.22,d-.22,2.12))
        for i in (-1,0,1):
            a=(x+i*.93,y-d/2+.077,z+1.)
            obj("carbon").box(a,(.79,.072,1.70))
            for j in range(6):
                obj("deck").box(add(a,(0,-.049,.49-.135*j)),(.68,.05,.067))
            obj("power_band").box(add(a,(0,-.047,-.48)),(.52,.06,.078))
        obj("power_band").box((x,y,z+2.14),(w-.12,d-.12,.073))
    state[key]=z
    return p
