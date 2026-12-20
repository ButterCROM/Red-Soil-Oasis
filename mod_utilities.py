"""按路径弧长敷设管线，交叉道路处下穿。投影和箭头只在视口绘制。"""

def build_utilities(mesh):
    endpoints={k:v[0] for k,v in {**c.CABINS,**c.EQUIPMENT,**c.NEW_SITES}.items()}
    endpoints.update({k:s["center"] for k,s in c.ENRICHMENT.items()})
    hub=c.PV["collector"]
    treatment=endpoints["EQ-TREATMENT"]
    endpoints.update(collector=hub,core=(2.5,-2.5),dome=(endpoints[c.GH_ID][0],3.38),
                     west=(4.70,20.5),east=(10.30,20.5),mix=add(treatment,(.51,-.69,0)),
                     filter=add(treatment,(.51,-1.08,0)),
                     charger=add(endpoints["EQ-ROVER"],(2.30,.96,0)))
    def ground(pt):
        return sample(mesh,pt)
    stand=batch("rack:field","steel")
    box=batch("combiner","carbon")
    def tube(a,b,r,mat,n=7):
        if m.dist(a,b)>.0001:
            batch("net",mat).tube(a,b,r,n)
    box.box(add(ground(hub),Z,.48),(.55,.72,.96))
    lines={k:list(paths) for k,paths in c.NETWORK.items()}
    # 塔内立管从两侧伸缩梁根部接入汇流柜。
    for key in c.PV_KEYS:
        g=ground(endpoints[key])
        tube(add(g,Z,.32),add(g,Z,c.PV["height"]-1.),.059,"power")
    overlay=state["overlay"]={}
    for k,(mat,routes) in enumerate(lines.items()):
        marks=overlay[mat]=[]
        height=.32+k*.14
        for idx,route in enumerate(routes):
            pts=[endpoints[v][:2] if isinstance(v,str) else v for v in route]
            nodes=[]
            for a,b in zip(pts,pts[1:]):
                n=max(1,m.ceil(m.dist(a,b)/.84))
                nodes.extend(((a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n),i==0) for i in range(n))
            nodes.append((pts[-1],True))
            last=None
            for j,(pt,corner) in enumerate(nodes):
                g=ground(pt)
                buried=c.path_clearance(g)<.45
                at=add(g,Z,-height if buried else height)
                if mat=="water" and idx>=3 and not buried:
                    at=add(at,Z,.13)
                if mat=="nutrient" and pt[1]>=16:
                    at=(*pt,state["agri_z"]+.14)
                indoor=(3.0<pt[0]<12.01 and 16<=pt[1]<=21)
                if not buried and not indoor and (corner or j%3==0) and (mat!="nutrient" or pt[1]<16):
                    stand.tube(g,at,.039,6)
                if last is not None:
                    a,prev,sunk=last
                    tube(a,at,.049,mat)
                    if corner:
                        tube(add(at,sub(a,at),.14),at,.068,mat+"_band")
                    # 仅绘制埋管段的虚线。所有箭头按路径方向排列。
                    marks.append((prev,g,sunk or buried,j%4==1))
                last=at,g,buried
                if j in (0,len(nodes)-1) and isinstance(route[0 if j==0 else -1],str):
                    port=route[0 if j==0 else -1]
                    z={"core":c.DECK_Z,"dome":endpoints[c.GH_ID][2],"west":state["agri_z"]+.62,
                       "east":state["agri_z"]+.62,"charger":state["parking_z"]+.49,
                       "EQ-TREATMENT":state["EQ-TREATMENT"]+.42,"EQ-STORAGE":state["EQ-STORAGE"]+.44,
                       "mix":state["EQ-TREATMENT"]+.84,"filter":state["EQ-TREATMENT"]+.52}.get(port)
                    if z is not None:
                        tube(at,(*pt,z),.063,mat)
    # 沿槽边卧管，在槽底开口端接入，避开横向支腿。
    for k in ("FARM-01","FARM-02"):
        x,y,_=endpoints[k]
        u=x+(1.09 if k=="FARM-01" else -1.09)
        z=state["agri_z"]
        supply,back=c.NETWORK["nutrient"]
        mains=(supply[3],back[4]) if k=="FARM-02" else (supply[-1],back[1])
        for j,(x0,_) in enumerate(mains):
            v=y+.36+j*.73
            tube((x0,v,z+.14),(u,v,z+.14),.032,"nutrient")
            tube((u,v,z+.14),(u,v,z+(.53 if k=="FARM-01" else .25)),.032,"nutrient")
    return overlay
