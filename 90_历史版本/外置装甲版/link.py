"""赤壤绿洲 | 波纹连廊、立面观察窗与六角采光口的外装甲。

坐标单位为米。输入为 Rhino 实测的网格顶点，输出各自水密的装甲零件。
"""
from math import pi, sin, cos, hypot, dist


def build(curves,emit):
    modes = ('open','half','closed')

    def sweep(rows, closed=False):
        """沿横截面扫掠。封端只用于平面凸多边形。"""
        n=len(rows[0])
        verts=[p for row in rows for p in row]
        faces=[]
        m=len(verts)
        for i in range(len(rows) if closed else len(rows)-1):
            a=i*n
            b=(a+n)%m
            for j in range(n):
                k=(j+1)%n
                faces.append((a+j,a+k,b+k,b+j))
        if not closed:
            for j in range(1,n-1):
                faces.extend([(0,j+1,j),(m-n,m-n+j,m-n+j+1)])
        emit(cat,mode,part,mat,verts,faces)

    def box(u,v,r,s,a,b,ch=.0):
        # 沿局部法线挤出，四角切斜。
        if ch:
            corners=((u+ch,r),(v-ch,r),(v,r+ch),(v,s-ch),
                     (v-ch,s),(u+ch,s),(u,s-ch),(u,r+ch))
        else:
            corners=((u,r),(v,r),(v,s),(u,s))
        sweep([[P(x,y,z) for x,y in corners] for z in (a,b)])

    def piston(x,base,tip,d,rad,reverse=False):
        # 同轴液压缸、密封圈和活塞，以行程方向确定伸出端。
        nonlocal mat
        if reverse:
            base,tip=tip,base
        section=[(cos(i*pi/5),sin(i*pi/5)) for i in range(10)]
        for mat,k,u,v in [('orange',1.,0,.51),('titan',1.11,.51,.59),
                          ('chrome',.57,.59,.946),('silver',.89,.946,1)]:
            sweep([[P(x+rad*k*a,base+(tip-base)*t,d+rad*k*b)
                    for a,b in section] for t in (u,v)])

    cat=2
    for key in ('22','276','21','0','304'):
        data=curves[key]
        lo,hi=data['bbox']
        axial=0 if (hi[0]-lo[0])>(hi[1]-lo[1]) else 1
        across=1-axial
        y0=(hi[across]+lo[across])/2
        z0=(hi[2]+lo[2])/2
        a,b=lo[axial],hi[axial]
        if key=='0':
            b-=.101  # 温室套筒处的原软接头
        # 波峰截面四段平直、四段圆弧。参数 s 沿右上象限展开。
        h=abs(data['v'][0][2]-z0)
        r=(hi[across]-lo[across])/2-h
        corner=h+pi*r/2
        end=corner+h
        stations=[h+i*pi*r/24 for i in range(13)]

        def P(x,s,d):
            t=abs(s)
            if t<=h:
                y,z=h+r+d,t
            elif t<corner:
                theta=(t-h)/r
                y,z=h+(r+d)*cos(theta),h+(r+d)*sin(theta)
            else:
                y,z=end-t,h+r+d
            y=y0+side*y
            z=z0+(z if s>=0 else -z)
            return (x,y,z) if axial==0 else (y,x,z)

        def wrap(start,stop,xl,xr,low,high,bevel=0):
            # 斜切外侧棱，轴向厚度与玻璃法向间隙彼此独立。
            shape=[(xl,low),(xr,low)]
            if bevel:
                shape.extend([(xr,high-bevel),(xr-bevel,high),
                              (xl+bevel,high),(xl,high-bevel)])
            else:
                shape.extend([(xr,high),(xl,high)])
            ts=[start]+[v for v in stations if start+1e-6<v<stop-1e-6]+[stop]
            sweep([[P(x,sz*s,d) for x,d in shape] for s in ts])

        # 长跨采用三个等距环，短跨采用两道主环及两端窄接箍。
        mid=(a+b)*.5
        if b-a>3.6:
            axes=[a+.087,mid,b-.087]
        else:
            axes=[mid-.98,mid+.98]
        marks=[a]+axes+[b]
        mode='fixed'
        side=1
        for xc in axes+[a+.022,b-.022]:
            big=xc in axes
            w=.077 if big else .021
            # 以整圈闭合环带实现上、下斜切和中央沉槽。
            part='斜切钛合金环箍'
            for mat,shape in [
                ('titan',[(-w,.170),(w,.170),(w,.216),(.73*w,.237),(-.73*w,.237),(-w,.216)]),
                ('silver',[(-.46*w,.237),(.46*w,.237),(.46*w,.244),(-.46*w,.244)])]:
                rows=[]
                for side,sgn in [(1,1),(-1,1),(-1,-1),(1,-1)]:
                    ts=stations if side*sgn>0 else stations[::-1]
                    for t in ts:
                        rows.append([P(xc+off,sgn*t,d) for off,d in shape])
                sweep(rows,True)
            if big:
                for side in [-1,1]:
                    mat='orange'
                    part='分离锁与油路'
                    for y in (-.49,.49):
                        box(xc-.069,xc+.069,y-.078,y+.078,.216,.248,.029)
        for side in [-1,1]:
            # 环内的反向收折檐与下侧承托导轨。
            mode='fixed'
            part='上翻檐与滑道'
            for sz in [-1,1]:
                mat='dark'
                wrap(end-.245,end,a+.001,b-.001,.131,.156,.009)
                mat='white'
                wrap(end-.207,end-.012,a+.004,b-.004,.156,.169,.009)
            for i,(l,u) in enumerate(zip(marks,marks[1:])):
                x1=l+(.046 if i==0 else .08)
                x2=u-(.046 if i==len(marks)-2 else .08)
                if x2-x1<.095:
                    continue
                # 左侧铰座与小型活塞，活塞沿平直段伸缩。
                for mode in modes:
                    k=modes.index(mode)
                    part='折叠盾作动器'
                    if x2-x1>.45:
                        piston(x1+.043,.614,(.333,.197,.039)[k],.207,.032)
                    for sz in (1,-1):
                        # 上下两组套叠片沿圆弧导轨向腰线汇合。
                        start=(1.24 if sz==1 else 1.67, .756 if sz==1 else 1.09, 0.)[k]
                        stop=end-.214
                        part='弧盾拼缝衬板'
                        mat='dark'
                        wrap(start,stop,l+.001,u-.001,.131,.140)
                        part='弧形伸缩盾'
                        spans=([start,stop] if k==0 else
                               [start,(start+stop)*.5,stop] if k==1 else
                               [start,.58,1.274,stop])
                        for j,(p,q) in enumerate(zip(spans,spans[1:])):
                            mat='white' if sz>0 or j!=len(spans)-2 else 'silver'
                            wrap(p+.011,q-.011,l+.011,u-.011,.141,.166,.012)
                        if sz>0:
                            # 上翻倾斜端唇，外挑保持在 250 mm 内。
                            mat='titan'
                            part='上翻盾端唇'
                            lip=.226 if k==0 else .184
                            for x0,x3 in [(x1+.092 if x2-x1>.45 else x1,x2)]:
                                sweep([[P(x,start+t,d) for t,d in
                                        [(0,.167),(.088,.167),(.068,.189),(.006,lip)]]
                                        for x in [x0,x3]])
                            mat='light' if k==2 else 'orange'
                            part='侧缘锁定信号'
                            xc=(x1+x2)*.5
                            w=min(.19,(x2-x1)*.23)
                            wrap(start+.119,start+.153,xc-w,xc+w,.167,.181,.005)

    cat=3
    for key in ['176','111']:
        vertices=curves[key]['v']
        for i in range(0,len(vertices),4):
            a,b,c,d=vertices[i:i+4]
            center=tuple((s+t)/2 for s,t in zip(a,c))
            w=dist(a,b)/2
            h=dist(a,d)/2
            ux,uy=(a[0]-b[0])/(2*w),(a[1]-b[1])/(2*w)
            def P(x,y,z):
                return (center[0]+ux*x+uy*z,center[1]+uy*x-ux*z,center[2]+y)
            mode='fixed'
            part='斜切防辐射窗框'
            mat='titan'
            # 直角内缘包住整块窗，外缘倒角，防止四角漏光。
            for sign in (-1,1):
                cx=sign*(w+.051)
                box(cx-.062,cx+.062,-h-.104,h+.111,.129,.194,.056)
            box(-w-.034,w+.034,-h-.102,-h+.005,.127,.187,.031)
            box(-w-.041,w+.041,h-.005,h+.115,.128,.193,.031)
            mat='silver'
            box(-w+.067,w-.067,-h-.083,-h-.039,.188,.216,.018)
            part='防护眉檐'
            mat='white'
            # 顶檐为唯一超出普通装甲限制的零件，最大进深 395 mm。
            sweep([[P(x,y,z) for x,z in [(-w-.102,.13),(w+.102,.13),
                      (w+.102,.269),(w+.005,.395),(-w-.005,.395),(-w-.102,.269)]]
                   for y in [h+.117,h+.186]])
            for mode in modes:
                k=modes.index(mode)
                f=(0,.5,1.)[k]
                top=h+.073
                bot=h+.009-(2*h+.028)*f
                # 独立套片和深色背衬，缩入窗楣或依序落下。
                mat='dark'
                part='复合折盾背衬'
                box(-w-.006,w+.006,bot,top,.133,.149)
                mat='white'
                part='横向复合折盾'
                count=(1,3,6)[k]
                pitch=(top-bot)/count
                for j in range(count):
                    y=bot+j*pitch
                    box(-w+.005,w-.005,y+.006,y+pitch-.006,.149,.18,min(.034,pitch*.17))
                mat='titan'
                part='下锁梁'
                box(-w+.019,w-.019,bot,bot+.057,.181,.208,.023)
                for sign in (-1,1):
                    part='窗盾液压锁'
                    piston(sign*(w+.046),h+.075,h-(.187+.33*f),.217,.027)
                    part='闭合锁灯'
                    mat='light' if k==2 else 'orange'
                    x=sign*(w-.18)
                    box(x-.094,x+.094,bot+.012,bot+.044,.208,.222,.011)

    # 花园顶六边形采光口，以屋面法向为 Z，六瓣向心收口。
    poly=curves['114']['v']
    center=tuple(sum(t)/6 for t in zip(*poly))
    def Q(p,t,z):
        return (center[0]+(p[0]-center[0])*t,center[1]+(p[1]-center[1])*t,center[2]+z)
    def ring(t,u,l,h):
        sweep([[Q(p,a,b) for a,b in [(t,l),(u,l),(u,h),(t,h)]] for p in poly],True)
    mode='fixed'
    part='天窗六边压环'
    mat='titan'
    ring(.967,1.048,.127,.213)
    mat='silver'
    ring(.983,1.027,.214,.234)
    for mode in modes:
        k=modes.index(mode)
        lower=(.903,.691,.053)[k]
        part='天窗密封衬垫'
        mat='dark'
        ring(lower,.972,.131,.145)
        part='天窗六瓣伸缩片'
        for a,b in zip(poly,poly[1:]+poly[:1]):
            def strip(u,v,s,l,h):
                pts=[tuple((1-e)*x+e*y for x,y in zip(a,b)) for e in [s,1-s]]
                sweep([[Q(p,t,z) for p,t in [(pts[0],u),(pts[0],v),(pts[1],v),(pts[1],u)]]
                       for z in [l,h]])
            mat='white'
            strip(lower+.005,.965,.008,.145,.186)
            mat='light' if k==2 else 'orange'
            strip(lower+.017,lower+.039,.389,.186,.201)
        if k==2:
            part='天窗中心锁'
            mat='titan'
            sweep([[Q(p,.071,z) for p in poly] for z in [.151,.213]])
