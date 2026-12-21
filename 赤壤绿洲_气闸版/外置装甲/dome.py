"""Normal-coordinate dome ribs, nested petals and port saddle. Units in metres."""
from math import sin, cos, pi, sqrt, hypot, asin, ceil, dist

def build(curves,emit):
    for key in ('2','194'):
        star=key=='194'
        body=curves[key]
        lo,hi=body['bbox']
        cx=(lo[0]+hi[0])/2
        r=(hi[1]-lo[1])/2
        z=min(v[2] for v in body['v'] if v[2]>lo[2]+.1) if star else lo[2]
        top=hi[2]
        limit=7*pi/16 if star else pi/2
        h=(top-z)/sin(limit)
        L=lo[2]-z
        # 't' is the ellipse parameter in radians, continued on the glazed drum in metres.
        def point(a,t,n):
            # Account for the real geodesic mesh, whose radius varies across the cut triangles.
            if not star:n=.146+(n-.123)*.49
            if t<0:
                u,v=r+n,t
            elif t>limit:
                u,v=r*cos(t),top-z+n
            else:
                c,s=cos(t),sin(t)
                b=hypot(h*c,r*s)
                u,v=r*c+n*h*c/b,h*s+n*r*s/b
            return cx+u*cos(a),u*sin(a),z+v
        title='星厅' if star else '温室'
        mode='fixed'
        def solid(part,mat,vs,fs):
            emit(0,mode,title+' · '+part,mat,vs,fs)
        def slab(part,mat,fn,nu,nv):
            vs=[];fs=[]
            for k in range(2):
                for j in range(nv+1):
                    for i in range(nu+1):
                        vs.append(fn(i/nu,j/nv,k))
            m=nu+1;N=m*(nv+1)
            for j in range(nv):
                for i in range(nu):
                    a=i+j*m;b=a+N
                    fs.extend([(a,a+m,a+m+1,a+1),(b,b+1,b+m+1,b+m)])
            for a,b,step,count in [(0,1,1,nu),(nu,nu+m,m,nv),(N-1,N-2,-1,nu),(N-m,N-2*m,-m,nv)]:
                for j in range(count):
                    fs.append((a,b,b+N,a+N))
                    a+=step;b+=step
            solid(part,mat,vs,fs)
        def tube(part,mat,p,q,rad,count=12):
            length=dist(p,q)
            a,b,c=[(y-x)/length for x,y in zip(p,q)]
            l=hypot(a,b)
            u=(-b/l,a/l,0) if l>1e-8 else (1,0,0)
            v=(b*u[2]-c*u[1],c*u[0]-a*u[2],a*u[1]-b*u[0])
            vs=[];fs=[]
            for o in (p,q):
                for j in range(count):
                    t=2*pi*j/count
                    vs.append(tuple(o[k]+rad*(u[k]*cos(t)+v[k]*sin(t)) for k in range(3)))
            for i in range(count):
                j=(i+1)%count
                fs.append((i,j,j+count,i+count))
            for j in range(1,count-1):
                fs.extend([(0,j+1,j),(count,count+j,count+j+1)])
            solid(part,mat,vs,fs)
        def interp(a,b,t):return a+(b-a)*t
        def radial(t,n):
            return point(0,t,n)[0]-cx
        def band(part,mat,a,b,x,y,inner,outer,nu=None,nv=None,bevel=0):
            def f(u,v,w):
                t=interp(x,y,v)
                n=interp(inner,outer,w)
                cut=w*bevel/max(.2,radial(t,n))
                return point(interp(a+cut,b-cut,u),t,n)
            slab(part,mat,f,nu or max(1,ceil((b-a)*18)),nv or max(1,ceil((y-x)*22)))
        def ann(part,mat,x,y,n,m):
            for j in range(8):band(part,mat,j*pi/4,(j+1)*pi/4,x,y,n,m)
        # Broad portal bay aligned to the west transfer neck.
        angles=[pi-.49+i*.98 if i<2 else pi+.49+(i-1)*(2*pi-.98)/7 for i in range(9)]
        if star:angles=[pi/8+i*pi/4 for i in range(9)]
        hub=limit-.018 if star else 1.433
        if star:ann('承力底座','titan',L,L+.076,.139,.197)
        else:
            for j in range(8):
                left=angles[j];right=angles[j+1]
                band('承力底座','titan',left,right,0,.046 if j==0 else .076,.139,.197)
        ann('底座镶条','silver',L+.015,L+.043,.198,.205)
        ann('顶锁 · 内环','dark',hub-.022,hub+.032,.135,.185)
        ann('顶锁 · 轴承','chrome',hub+.032,hub+.047,.144,.18)
        ann('顶锁 · 驱动冠','titan',hub-.033,hub+.039,.186,.199)
        ann('顶锁 · 发光环','orange',hub+.036,hub+.042,.137,.143)
        ann('顶锁 · 外唇','silver',hub-.042,hub-.023,.143,.164)
        for i,(a,b) in enumerate(zip(angles,angles[1:])):
            for t1,t2 in ([(L,0),(0,hub)] if star else [(0,hub)]):
                for part,mat,w1,w2,n1,n2 in [
                    ('主肋 · 梯形腹板','titan',.083,.051,.137,.190),
                    ('主肋 · 背脊','silver',.049,.039,.19,.204),
                    ('主肋 · 轨芯','dark',.041,.041,.13,.137)]:
                    def rib(u,v,w):
                        t=interp(t1,t2,v);n=interp(n1,n2,w)
                        return point(a+(2*u-1)*interp(w1,w2,w)/radial(t,n),t,n)
                    slab(part,mat,rib,2,max(2,ceil((t2-t1)*25)))
            for t in ([.14,.69,hub-.125] if not star else [.17,.72,hub-.125]):
                da=.111/radial(t,.17)
                band('关节 · 抱箍','dark',a-da,a+da,t-.023,t+.023,.129,.202,4,2,.012)
                for side in (-1,1):
                    ang=a+side*da*.70
                    tube('关节 · 六角销','chrome',point(ang,t,.125),point(ang,t,.141),.029,6)
                band('关节 · 标线','orange',a-da*.43,a+da*.43,t-.011,t+.011,.125,.129,3,1)
            # Crown dogs, paired piston guides and bright hinge caps, visible from below.
            mid=(a+b)/2
            band('顶锁 · 棘爪','white',mid-.128,mid+.128,hub-.055,hub+.024,.128,.145,5,4,.009)
            band('顶锁 · 销座','orange',mid-.062,mid+.062,hub-.03,hub+.011,.124,.128,3,2)
            for side in (-1,1):
                ang=mid+side*.088
                tube('顶锁 · 销钉','titan',point(ang,hub,.123),point(ang,hub,.135),.017,8)
                for low,high in [(.18,.38),(hub-.345,hub-.152)]:
                    def track(t):return point(a+side*.137/radial(t,.166),t,.166)
                    for j in range(2):
                        start=interp(low,high,j/2);end=interp(low,high,(j+1)/2)
                        tube('伸缩缸','orange' if not j else 'chrome',track(start),track(end),.031 if not j else .018)
                    for t in (low,high):
                        tube('耳轴','titan',point(a,t,.167),track(t),.034,10)
                        ang=a+side*.137/radial(t,.166)
                        tube('耳轴销','silver',point(ang,t,.129),point(ang,t,.206),.027,8)
            for mode in ['open','half','closed']:
                port=not star and i==0
                # Each parked leaf shows four stepped edges; deployed blades have a dark lap underneath.
                if star:
                    spans=[(L+.064,L+.25)] if mode=='open' else ([(.52+.033*(i%2),hub)] if mode=='half' else [(L+.06,0),(0,hub)])
                    if mode=='half':spans.insert(0,(L+.066,L+.183))
                else:
                    spans=[(.016,.18)] if mode=='open' else ([(.55+.042*(i%2),hub-(.325 if i%2 else .135)),(.016,.078)] if mode=='half' else [(.016,hub)])
                for start,stop in spans:
                    steps=max(1,ceil((stop-start)/.24)) if mode!='open' else 4
                    for s in range(steps):
                        x=interp(start,stop,s/steps);y=interp(start,stop,(s+1)/steps)
                        depth=.164+(s%2)*.009
                        # Wrap around the existing entrance. Rows are split at the horizontal lintel and sill.
                        def sector(part,mat,tx,ty,n1,n2,margin,corner=False):
                            if ty<=tx:return
                            cuts=[tx,ty]
                            if port:
                                for zz in [.217, .91,1.24,2.21,2.78]:
                                    tt=asin(zz/4.17)
                                    if tx+1e-5<tt<ty-1e-5:cuts.append(tt)
                            cuts.sort()
                            for l,j in zip(cuts,cuts[1:]):
                                cut=port and .217<4.17*sin((l+j)/2)<2.78
                                for side in ([-1,1] if cut else [0]):
                                    def face(u,v,w):
                                        t=interp(l,j,v);n=interp(n1,n2,w)
                                        radius=radial(t,n)
                                        dv=min(t-tx,ty-t)*3.8
                                        cham=max(0,.053-dv) if corner else 0
                                        inset=(margin+cham+w*.007)/radius
                                        left=a+inset;right=b-inset
                                        if side:
                                            zz=(4+n)*sin(t)
                                            k=min(1,max(0,(zz-.91)/.33))
                                            cr=.699-k*.143
                                            dz=max(0,abs(zz-1.56)-.65)
                                            width=.65+sqrt(max(0,cr*cr-dz*dz))
                                            angle=asin(width/radius)
                                            if side==1:left=pi+angle+margin*.08
                                            else:right=pi-angle-margin*.08
                                        return point(interp(left,right,u),t,n)
                                    slab(part,mat,face,6 if cut else 16,max(2,ceil((j-l)*29)))
                        sector('花瓣 · 搭接底衬','dark',x,y,.149,.16,.031)
                        gap=min(.004,(y-x)*.09)
                        sector('花瓣 · 陶瓷盾','white',x+gap,y-gap,depth,depth+.022,.061,True)
                        # The underside stays legible in zenith and lounge views.
                        sector('花瓣 · 隔热内衬','silver' if s%3==1 else 'white',x+gap*1.7,y-gap*1.7,.138,.149,.087,True)
                        if s==0 or s==steps-1:
                            sector('花瓣 · 锁边','titan',x,x+gap*1.5,.132,.149,.055)
                        if mode=='half' and s==steps-1 and not star and stop>1:
                            band('伸展前缘','titan',a+.043,b-.043,y-.032,y,.125,.137,18,3,.012)
                            band('伸展前缘','chrome',a+.068,b-.068,y-.034,y-.027,.121,.125,16,2)
                            for sign in (-1,1):
                                ang=mid+sign*.105
                                band('伸展前缘','orange',ang-.056,ang+.056,y-.022,y-.006,.12,.125,4,2,.006)
                        if mode=='closed':
                            for ang in (a,b):
                                ang+= (.106 if ang==a else -.106)/radial((x+y)/2,.17)
                                t=interp(x,y,.5)
                                band('闭锁灯','light',ang-.009,ang+.009,t-.028,t+.028,.126,.136,2,3)
                                band('闭锁灯','light',ang-.009,ang+.009,t-.028,t+.028,.196,.203,2,3)
                if mode=='closed':
                    if port:
                        # Narrow flashing shoe, returned along the rounded-square sleeve and flange.
                        for side in (-1,1):
                            def collar(u,v,w):
                                zz=.224+v*1.09
                                radius=4.147+w*.011
                                dz=max(0,.91-zz)
                                def yside(cr):return .65+sqrt(max(0,cr**2-dz**2))
                                xf=sqrt(max(0,radius**2-3.978**2-zz**2))
                                yy=min(yside(.677),max(yside(.551),xf))
                                yy+=u*.238
                                return cx-sqrt(radius**2-yy**2-zz**2),side*yy,z+zz
                            slab('接口 · 折边压片','titan',collar,4,100)
                    band('顶锁 · 光导','light',a+.038,b-.038,hub+.024,hub+.033,.124,.136)
                    band('顶锁 · 快门','titan',a-.002,b+.002,hub+.015,pi/2-.023,.146,.163,14,6)
                    band('顶锁 · 快门','silver',a+.013,b-.013,hub+.02,pi/2-.034,.135,.146,14,6)
                mode='fixed'
        mode='closed'
        tube('顶锁 · 栓芯','dark',(cx,0,top+.126),(cx,0,top+.174),.106,48)
        tube('顶锁 · 信标','light',(cx,0,top+.123),(cx,0,top+.126),.049,32)
