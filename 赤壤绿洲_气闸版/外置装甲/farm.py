"""两座生产棚。以原棚折线拱的平行线交点生成轨道，计量单位为米。

外拱为左右各六片同心滑甲。端墙从异形檐口下放，侧墙沿立轨收叠、
翻转。靠前室的内拱脚留出共用屋面，北侧跨接管从底座下通过。
"""
from math import ceil, cos, floor, hypot, pi, sin


def _bevel(a, b, c, d, r):
    r = min(r, (b-a)*.39, (d-c)*.39)
    return [(a+r,c),(b-r,c),(b,c+r),(b,d-r),
            (b-r,d),(a+r,d),(a,d-r),(a,c+r)]


def build(curves, emit):
    for k, inner in (('172',1),('173',-1)):
        _shed(curves[k],inner,emit)


def _shed(source, inner, emit):
    lower, upper = source['bbox']
    cx = (lower[0]+upper[0])*.5
    y0, z0 = lower[1:]
    length = upper[1]-y0
    half = length/2
    assert 2.5-1e-6 <= half <= 3.0
    edge = sorted(set((x-cx,z-z0) for x,y,z in source['v']
                      if y==y0 and (z-z0>2.3 or
                      (z-z0>2.28 and abs(abs(x-cx)-1.7)<1e-6))))
    assert len(edge)==15
    radius = edge[-1][0]
    spring = edge[0][1]
    side = upper[0]-cx
    # The mesh contains a 22 mm thick vertical skin and a single surface roof.
    ns = [(-1.,0.)]
    for (x,z),(u,v) in zip(edge,edge[1:]):
        L = hypot(v-z,u-x)
        ns.append(((z-v)/L,(u-x)/L))
    ns.append((1.,0.))
    miter = []
    for (a,b),(c,d) in zip(ns,ns[1:]):
        q = 1+a*c+b*d
        miter.append(((a+c)/q,(b+d)/q))
    miter[0],miter[-1]=(-1.,0.),(1.,0.)

    def profile(j, offset):
        x,z = edge[j]
        a,b = miter[j]
        return (x+a*offset, z+b*offset)

    def arch(sign,t,offset):
        i = t if sign<0 else 14-t
        j = min(13,int(i))
        x,z = profile(j,offset)
        u,v = profile(j+1,offset)
        return x+(u-x)*(i-j), z+(v-z)*(i-j)

    mode = 'fixed'
    def sweep(part,mat,rings):
        # All sections are convex. End caps use a fan about each end centroid.
        n = len(rings[0])
        vertices = [p for row in rings for p in row]
        k = len(vertices)-n
        faces = []
        for j in range(0,k,n):
            for i in range(n):
                a,b = j+i, j+(i+1)%n
                faces.append((a,b,b+n,a+n))
        for j in (0,k):
            mid = len(vertices)
            vertices.append(tuple(sum(axis)/n for axis in zip(*vertices[j:j+n])))
            for i in range(n):
                a,b = j+i,j+(i+1)%n
                faces.append((mid,b,a) if j==0 else (mid,a,b))
        emit(1,mode,part,mat,[(x+cx,y+y0,z+z0) for x,y,z in vertices],faces)

    def roof(sign,start,stop,section,mat,part='平行双轨'):
        rows = []
        for t in [start]+list(range(floor(start)+1,ceil(stop)))+[stop]:
            row = []
            for y,off in section:
                x,z = arch(sign,t,off)
                row.append((x,y,z))
            rows.append(row)
        sweep(part,mat,rows)

    def post(sign,a,b,section,mat,part='侧壁导轨'):
        sweep(part,mat,[[(sign*(side+off),y,z) for y,off in section] for z in (a,b)])

    def wall(sign,a,b,section,mat,part='侧壁收纳仓'):
        sweep(part,mat,[[(sign*(side+off),y,z) for z,off in section] for y in (a,b)])

    def ring(y,sgn,sign):
        # Quarter-turn return at the two gables. y and off denote distances
        # from the longitudinal end plane and the local roof facet.
        rim = [(y+sgn*u,d) for u,d in
               ((.100,.133),(.100,.166),(.146,.166),(.186,.091),
                (.186,-.025),(.132,-.025),(.132,.071))]
        roof(sign,0,7,rim,'titan','端面折角')
        post(sign,.115,spring,rim,'titan','端面折角')
        roof(sign,0,7,[(y+sgn*u,d) for u,d in
                       _bevel(.187,.218,.003,.081,.008)],'white','端面折角')
        post(sign,.115,spring,[(y+sgn*u,d) for u,d in
                              _bevel(.187,.218,.003,.081,.008)],'white','端面折角')

    def tracks(sign,y):
        # The first inward rail lands above the shared vestibule roof.
        front = sign==inner and y==0
        start = .545 if front else 0.
        foot = _bevel(y-.100,y+.100,.137,.157,.005)
        roof(sign,start,7,foot,'dark')
        if not front:
            post(sign,.119,spring,foot,'dark')
        for p in (-.053,.053):
            sec = _bevel(y+p-.031,y+p+.031,.157,.211,.009)
            roof(sign,start,7,sec,'white')
            if not front:
                post(sign,.119,spring,sec,'white')
        spine = _bevel(y-.014,y+.014,.158,.192,.005)
        roof(sign,start,7,spine,'chrome')
        for t in (.77,3.98,6.78):
            roof(sign,t-.124,t+.124,_bevel(y-.086,y+.086,.211,.222,.004),'titan','滑块与止挡')
            roof(sign,t-.051,t+.051,_bevel(y-.067,y+.067,.222,.232,.003),'orange','滑块与止挡')
        if front:
            return
        post(sign,.221,2.188,spine,'chrome','滑块与止挡')
        for z in (.234,2.137):
            post(sign,z-.075,z+.075,_bevel(y-.085,y+.085,.211,.231,.006),'titan','滑块与止挡')
            post(sign,z-.041,z+.041,_bevel(y-.056,y+.056,.231,.239,.003),'orange','滑块与止挡')
        for z1,z2,r,mat in ((.372,.822,.029,'orange'),(.822,.86,.032,'titan'),(.86,1.51,.014,'chrome')):
            post(sign,z1,z2,[(y+r*cos(i*pi/6),.199+r*sin(i*pi/6)) for i in range(12)],mat,'滑块与止挡')

    for sign in (-1,1):
        for y in (0.,half,length):
            tracks(sign,y)
        for y,sgn in ((0.,-1),(length,1)):
            ring(y,sgn,sign)
        for j in range(2):
            a,b = half*j+.100,half*(j+1)-.100
            if sign==inner and not j:
                # Cover the short length between the airlock and second hoop.
                roof(sign,0,.545,_bevel(2.163,b,.149,.181,.006),'white','前室收边')
                post(sign,.115,spring,_bevel(2.163,b,.144,.192,.007),'titan','前室收边')
                # Base of the low rail follows the flat vestibule roof with
                # 3 mm clearance. Its upper face traces the first roof facet.
                lip=[]
                for d in (.137,.195):
                    x,z=arch(sign,.545,d)
                    lip.append([(x,y,h) for y,h in ((-.10,2.478),(-.10,z),(2.163,z),(2.163,2.478))])
                sweep('前室收边','titan',lip)
                continue
            # Supply and return pipes at 20.15 and 20.45 m run below both
            # inner sills. Their swept envelope ends at base+0.189 m.
            base=.221 if sign==inner else .115
            wall(sign,a,b,_bevel(base,.351,.138,.225,.018),'white')
            wall(sign,a,b,_bevel(.351,.383,.144,.202,.007),'dark')
            wall(sign,a,b,_bevel(2.139,spring,.133,.211,.012),'titan')
            wall(sign,a,b,_bevel(2.168,2.267,.211,.232,.006),'white')
            for u in (a+.05,b-.32):
                wall(sign,u,u+.27,_bevel(.255,.287,.225,.232,.002),'orange')

    def end_bar(y,sgn,x0,x1,z1,z2,d1,d2,mat,part='端墙框架'):
        sweep(part,mat,[[(x,y+sgn*d,z) for z,d in _bevel(z1,z2,d1,d2,.006)] for x in (x0,x1)])

    for y,sgn in ((0.,-1),(length,1)):
        end_bar(y,sgn,-radius,radius,.115,.307,.137,.213,'white')
        end_bar(y,sgn,-radius+.055,radius-.055,1.525,1.59,.196,.215,'titan')
        end_bar(y,sgn,-.045,.045,.307,edge[7][1]-.027,.217,.233,'titan')
        for sign in (-1,1):
            x = sign*(radius-.20)
            end_bar(y,sgn,x-.128,x+.128,.207,.245,.213,.222,'orange')

    for mode,f in (('open',0.),('half',.5),('closed',1.)):
        for sign in (-1,1):
            for j in range(2):
                a,b = half*j+.100,half*(j+1)-.100
                front = sign==inner and j==0
                start = .545 if front else 0.
                span = 7-start
                # Parallel sliding leaves with shingled leading edges.
                width = span/6
                pitch = (.061 if f==0 else (span*f-width)/5)
                for h in range(6):
                    offset = .142+h*.015
                    t = start+h*pitch
                    stop = t+width+(.026 if f==1 and h<5 else 0.)
                    if h==5 and f==1: stop=7.
                    roof(sign,t,stop,_bevel(a,b,offset,offset+.011,.003),'white','分节弧甲')
                    roof(sign,stop-.056,stop,_bevel(a+.006,b-.006,offset+.011,offset+.014,.001),'titan','分节弧甲')
                    if h==5:
                        for u in (a+.035,b-.44):
                            roof(sign,stop-.182,stop-.085,_bevel(u,u+.405,offset+.011,offset+.016,.0015),
                                 'light' if f==1 else 'orange','止动灯')
                if front:
                    continue
                # 19 individually tilted louvres. Blades are packed edge-on
                # against the header in daylight and shingled when locked.
                count=19
                step=(2.139-.383)/count
                ang=(1.526 if f==0 else (1.15 if f==.5 else 0.))
                for h in range(count):
                    zz=2.139-(h+.5)*(.013 if f==0 else step)
                    dep=.187 if f<1 else .165+.014*(h%2)
                    sec=[(zz+v*cos(ang)-w*sin(ang),dep+v*sin(ang)+w*cos(ang))
                         for v,w in _bevel(-step*.515,step*.515,-.0045,.0045,.002)]
                    wall(sign,a,b,sec,'white' if h%5 else 'silver','翻转防尘百叶')
                if f==1:
                    wall(sign,a+.046,b-.046,_bevel(2.181,2.198,.232,.237,.0015),'light','止动灯')

        for y,sgn in ((0.,-1),(length,1)):
            # Release the shutter from the exact polygonal eave. Every
            # longitudinal seam follows the varying local head height.
            extent = (.064,.50,1.)[int(2*f)]
            for sign in (-1,1):
                for h in range(6):
                    rows=[]
                    dep=.140+h*.009
                    for t in range(8):
                        x,top=arch(sign,t,-.025)
                        height=(top-.307)*extent/6
                        z=top-height*h
                        lap=.004 if f==1 and h<5 else 0.
                        sec=_bevel(z-height-lap,z,dep,dep+.008,.0025)
                        rows.append([(x,y+sgn*d,u) for u,d in sec])
                    sweep('端墙降帘','white' if h!=5 else 'silver',rows)
            if f==1:
                end_bar(y,sgn,-1.54,1.54,.14,.161,.213,.22,'light','止动灯')
