"""南门西侧六级砌阶接铰接梯，东侧货运升降台独立装卸。"""

def build_entrance(mesh):
    e=c.ENTRY
    steel,deck,accent,edge,light=[batch("entrance",k) for k in ("steel","deck","trim","carbon","lamp")]
    def hit(x,y):
        return sample(mesh,(x,y))
    def support(x,y,z):
        p=hit(x,y)
        if p[2]+.09>=z:
            raise ValueError("平台下净空不足")
        edge.tube(p,add(p,Z,.08),.16)
        steel.tube(add(p,Z,.08),(x,y,z),.094)
    def slab(x,y,z,w,d):
        deck.box((x,y,z-.07),(w,d,.14))
    def rail(a,b):
        """栏杆的立柱落在对应踏步或平台上。"""
        for p in (a,b):
            steel.tube(p,add(p,Z,1.),.029,7)
        for h,part in ((.51,steel),(1.,accent)):
            part.tube(add(a,Z,h),add(b,Z,h),.031,8)
    fx,fy=e["foot"]
    w=e["width"]
    z=c.FLOOR_Z
    by=e["landing"]
    door=c.DOOR_Y
    low,high=by-w/2,by+w/2
    n=e["masonry"]
    step=e["tread"]
    # 上端转台向东接短梯。最低层与地形逐点相交，砌块交错排布。
    assert abs(low-fy-n*step)<.08
    step=(low-fy)/n
    b=hit(fx,fy)[2]+c.LANDSCAPE["lift"]
    landing=b+n*e["rise"]
    for j in range(n):
        front=fy+j*step
        v=front+step/2
        top=b+(j+1)*e["rise"]
        first=min(hit(fx+i*w/2,front+u*step)[2] for i in (-1,0,1) for u in (0,1))
        row=0
        while top-row*e["rise"]>first:
            cuts=(-.5,-.1667,.1667,.5) if row%2==0 else (-.5,-.3333,0,.3333,.5)
            for k,(x1,x2) in enumerate(zip(cuts,cuts[1:])):
                mat="brick" if (k+j+row)%3 else "clay"
                batch("entrance",mat).box((fx+w*(x1+x2)/2,v,top-(row+.5)*e["rise"]),
                                            (w*(x2-x1)-.005,step-.005,e["rise"]-.004))
            row+=1
        edge.box((fx,front+.031,top+.003),(w,.033,.008))
    slab(fx,by,landing,w,w)
    for side in (-1,1):
        u=fx+side*(w/2-.048)
        rail((u,fy+.5*step,b+e["rise"]),(u,low-.5*step,landing))
        support(u,high-.08,landing-.14)
    rail((fx-w/2+.048,low,landing),(fx-w/2+.048,high,landing))
    rail((fx-w/2+.048,high,landing),(fx+w/2,high,landing))
    # 两节梯梁及横向铰轴。展开状态下踏板水平，短梯不占用停车台。
    start=fx+w/2
    stop=-e["threshold_half"]
    count=max(6,2*m.ceil((z-landing)/(2*e["rise"])))
    going=(stop-start)/count
    rise=(z-landing)/count
    if min(going,rise)<.08:
        raise ValueError("南门折梯长度或落差不足")
    for i in range(count):
        x=start+(i+.5)*going
        h=landing+(i+1)*rise
        deck.box((x,by,h-.035),(going-.006,w,.07))
        accent.box((x-going/2+.022,by,h+.003),(.034,w,.006))
        for y in (by-.33,by,by+.33):
            edge.box((x,y,h+.003),(going*.59,.036,.006))
    for sign in (-1,1):
        y=by+sign*(w/2-.047)
        def joint(i):
            return (start+going*i,y,landing+rise*i)
        for i,j in ((0,count//2),(count//2,count)):
            a,q=joint(i),joint(j)
            edge.tube(add(a,Z,-.066),add(q,Z,-.066),.076,10)
            rail(a,q)
        for i in (0,count//2,count):
            q=add(joint(i),Z,-.066)
            accent.tube(add(q,Y,-.087),add(q,Y,.087),.117,14)
            steel.tube(add(q,Y,-.095),add(q,Y,.095),.06,14)
    nose=door-.27
    half=e["threshold_half"]
    slab(0,(nose+low)/2,z,2*half,nose-low)
    def threshold(y,half,bottom):
        return [(x,y,z+h) for x,h in ((-half,0),(half,0),(bottom,-.14),(-bottom,-.14))]
    deck.loft([threshold(nose,half,half),threshold(door,c.CORRIDOR_SPEC["walkway"]/2,.71)],True)
    rail((-half,low,z),(half,low,z))
    for side in (-1,1):
        support(side*(half-.11),low+.115,z-.14)
        light.box((side*.765,(nose+low)/2,z+.004),(.022,nose-low,.008))
    # 货梯平台向南接装卸坡道，西侧平层接南门。
    x,y=e["lift"]
    a,d=e["lift_size"]
    pad=max(hit(x+i*a/2,y+j*d/2)[2] for i in (-1,1) for j in (-1,1))+.14
    slab(x,y,pad,a,d)
    slab((half+x-a/2)/2,by,z,x-a/2-half,w)
    for v in (high,low):
        rail((half,v,z),(x-a/2,v,z))
    for sign in (-1,1):
        for i in (-1,1):
            u,v=x+i*(a/2-.06),y+sign*(d/2-.065)
            edge.box((u,v,(pad+z+1.32)/2),(.094,.094,z+1.32-pad))
            pt=hit(u,v)
            steel.tube(pt,(u,v,pad),.095)
        accent.box((x,y+sign*(d/2-.065),z+1.29),(a,.12,.12))
    accent.box((x,y,pad+.056),(a-.21,d-.21,.112))
    light.box((x,y-.65,pad+.116),(a-.32,.046,.008))
    # 装货短坡连接南侧路面和静止货盘。
    left,right=x-.57,x+.57
    lip=y-d/2+.105
    toe=y-d/2-.77
    steel.poly([add(hit(u,toe),Z,c.LANDSCAPE["lift"]+.006) for u in (left,right)]
               +[(u,lip,pad+.112) for u in (right,left)])
    for sign in (-1,1):
        steel.tube((x+a*.44,y+sign*.75,pad),(x+a*.44,y-sign*.75,z),.039)
    # 停车台西缘与归家步道的过渡。
    p=c.EQUIPMENT["EQ-ROVER"][0]
    px,py=p[0]-c.ROVER_SIZE[0]/2,p[1]+e["exit_y"]
    top=state["parking_z"]
    toe=hit(px-1.12,py)[2]+c.LANDSCAPE["lift"]
    parking_steps=max(1,m.ceil(abs(top-toe)/e["rise"]))
    for i in range(parking_steps):
        slab(px-1.12*(i+.5)/parking_steps,py,top+(toe-top)*i/parking_steps,1.12/parking_steps,1.18)
    state["entry"]=dict(masonry=n,risers=count,rise=rise,going=going,threshold=z,
                        travel=z-pad,parking=top-toe,foot=b,landing=landing)
