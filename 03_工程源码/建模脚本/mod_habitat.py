"""主楼、西翼的连续舱壳、楼板、旋梯和室内陈设。由 run_stage2 注入网格工具。"""

def shell(key,p,directions,connected):
    main=key==c.CORE_ID
    floors=c.LEVELS[key]
    ap=apothem(key)
    side=c.SIDE_LEN/2
    h=c.STOREY
    wall=batch(key,"grp")
    n=len(directions)
    def outline(z,r):
        return ring(add(p,Z,z),r/m.cos(m.pi/n),n,angle=-m.pi/n)
    bottom=outline(0,ap-.28)
    wall.poly(bottom[::-1])
    wall.loft([bottom,outline(.28,ap)])
    for level in range(floors):
        origin=add(p,Z,level*h)
        for d in directions:
            t=cross(Z,d)
            mid=add(add(origin,d,ap),Z,h/2)
            def pt(x,z,v=0):
                return add(add(add(mid,t,x),Z,z),d,v)
            def frame(w,v):
                return [pt(a*w,b*v) for a,b in ((1,1),(-1,1),(-1,-1),(1,-1))]
            low=-h/2+(.28 if not level else 0)
            high=h/2
            outside=[pt(i*side,z) for i,z in ((1,high),(-1,high),(-1,low),(1,low))]
            entry=(not main and d[0]>.999) or (main and
                    ((level==0 and (abs(d[1])>.999 or d[0]<-.999)) or
                     (level==1 and abs(d[0])>.999)))
            solid=(main and ((level==2 and d[0]>.999) or
                    (level==0 and abs(d[0])<.99 and any(dot(v,d)>.999 for v in connected))))
            if entry:
                hole=profile(mid,t,c.CORRIDOR_SPEC["inner"])
                for k in range(4):
                    j=7*k
                    for i in range(j,j+6):
                        wall.poly([outside[k],hole[i+1],hole[i]])
                    wall.poly([outside[k],outside[(k+1)%4],hole[(j+7)%28],hole[j+6]])
                batch("reveal","carbon").loft([hole,[add(q,d,-.072) for q in hole]])
                if d[1]>.999 and not c.GARDEN_INSTALLED:
                    batch("north-cap","steel").loft([hole,[add(q,d,.125) for q in hole]],True)
            elif solid:
                wall.poly(outside)
            else:
                # 穿透外壳的窗洞，分色窗框和内侧压条。
                mid=add(mid,Z,.46)
                rim=frame(1.31,.70)
                for k in range(4):
                    wall.poly([outside[k-1],outside[k],rim[k],rim[k-1]])
                pane=frame(1.215,.61)
                batch("hull-window","carbon").loft([rim,[add(a,d,.068) for a in rim],
                    [add(a,d,.068) for a in pane],[add(a,d,-.05) for a in pane]],loop=True)
                batch("hull-window","mist").poly(pane)
                for x in (-.84,.84):
                    batch("hull-window","steel").box(pt(x,0,.024),(.034,.065,1.23),t,mul(d,-1))
                batch("hull-window","trim").box(pt(0,-.667,.078),(1.7,.021,.043),t,mul(d,-1))
            a=add(add(origin,d,ap),Z,.6)
            batch("hull-band","carbon").box(a,(2*side+.04,.071,.135),t,mul(d,-1))
            batch("hull-band","trim").box(add(a,d,.041),(2*side,.034,.047),t,mul(d,-1))
            b=add(add(a,t,side),d,-.02)
            batch("hull-band","steel").tube(add(b,Z,-.26),add(b,Z,h-.75),.074,8)
            batch("hull-band","lamp").box(add(add(a,d,.047),Z,-.043),(.83,.03,.017),t,mul(d,-1))
    if not main:
        roof=outline(floors*h+.45,ap-.26)
        wall.loft([outline(floors*h,ap),roof])
        wall.poly(roof)
        for z,r in ((.46,ap-.37),(.50,ap-.42)):
            pts=outline(floors*h+z,r)
            for a,b in zip(pts[-1:]+pts[:-1],pts):
                batch("west-roof","steel").tube(a,b,.033)
    else:
        wall.loft([outline(floors*h,ap),outline(floors*h+.82,ap)])
    for level in range(floors+int(main)):
        deck=add(p,Z,c.FLOOR_Z-c.DECK_Z+h*level)
        mat="deck" if main and level==0 else "oak"
        buf=batch("floor-"+key+str(level),mat)
        if main and level:
            pierced_floor(buf,deck,directions,ap)
        else:
            face=outline(deck[2]-p[2],ap)
            buf.loft([[add(v,Z,-.15) for v in face],face],True)
        if main and level<2:
            for sign in (-1,1):
                if level==0:
                    batch("walk","lamp").box(add(deck,(sign*.765,0,.004)),(.026,ap*2,.008))
                    batch("walk","lamp").box(add(deck,(-ap/2-.41,sign*.755,.004)),(ap-.82,.026,.008))
                else:
                    batch("walk","lamp").box(add(deck,(0,sign*.765,.004)),(ap*2,.026,.008))
        if level<floors:
            for offset in (1.,-1.):
                origin=add(deck,(0,offset*(2.86 if main else 1.43),2.61))
                if main and offset>0:
                    origin=add(origin,X,1.38)
                batch("downlight","carbon").box(origin,(2.98,.165,.073))
                batch("downlight","lamp").box(add(origin,Z,-.043),(2.90,.093,.018))


def pierced_floor(buf,deck,directions,ap):
    # 以梯井为射线原点，内外圈共享角序，射线恰好通过外墙每个角。
    spec=c.STAIR
    center=add(deck,(spec["x"],spec["y"],0.))
    vertices=ring(deck,ap/m.cos(m.pi/8),8,angle=-m.pi/8)
    angles={m.tau*i/48 for i in range(48)}
    angles.update(m.atan2(v[1]-center[1],v[0]-center[0])%m.tau for v in vertices)
    inner,outer=[],[]
    for angle in sorted(angles):
        if angle>m.tau-1e-6:
            continue
        direction=radial(angle)
        reach=min((ap-dot(sub(center,deck),d))/dot(direction,d) for d in directions if dot(direction,d)>1e-6)
        v=add(center,direction,spec["opening"])
        if inner and m.dist(inner[-1],v)<.0001:
            continue
        inner.append(v)
        outer.append(add(center,direction,reach))
    buf.loft([[add(v,Z,-.15) for v in outer],outer,inner,[add(v,Z,-.15) for v in inner]],loop=True)


def spiral():
    spec=c.STAIR
    center=(spec["x"],spec["y"],c.FLOOR_Z)
    r=spec["radius"]
    n=spec["risers"]
    levels=c.LEVELS[c.CORE_ID]
    h=c.STOREY
    steel,carbon,oak,light=[batch("spiral",k) for k in ("steel","carbon","oak","lamp")]
    carbon.tube(center,add(center,Z,h*levels+1.),spec["post"],20)
    def pt(a,rad,z):
        return add(add(center,radial(a),rad),Z,z)
    def wedge(a,b,z,thickness,inside,outside,buf):
        row=[pt(a,inside,z),pt(a,outside,z),pt(b,outside,z),pt(b,inside,z)]
        buf.loft([[add(q,Z,-thickness) for q in row],row],True)
    # 朝南的水平扇形平台连楼板。每层剩余 312° 分成 20 级，踏步在柱外展开。
    a0=m.radians(-66)
    step=m.radians(312)/n
    for floor in range(levels+1):
        z=floor*h
        for i in range(4):
            a=m.radians(-114+12*i)
            wedge(a,a+m.radians(12),z,.066,.092,spec["opening"]+.009,oak)
        if floor==levels:
            for i in range(n):
                a=a0+i*step
                q=pt(a,spec["opening"]+.035,z)
                steel.tube(q,add(q,Z,.97),.017)
                steel.tube(add(q,Z,.97),pt(a+step,spec["opening"]+.035,z+.97),.032)
            q=pt(a0+n*step,spec["opening"]+.035,z)
            steel.tube(q,add(q,Z,.97),.017)
            break
        for i in range(n):
            a=a0+i*step
            b=a+step
            top=z+h*(i+1)/n
            wedge(a,b,top,.054,.092,r,oak)
            wedge(a,a+.025,top+.003,.006,.25,r-.015,light)
            steel.tube(pt((a+b)/2,.07,top-.091),pt((a+b)/2,r-.058,top-.085),.038,8)
            q=pt(a+.013,r-.023,top)
            steel.tube(q,add(q,Z,.94),.016,7)
            for dz,rad in ((.53,.012),(.94,.031)):
                carbon.tube(add(q,Z,dz),pt(b+.013,r-.023,top+dz+(h/n if i<n-1 else 0.)),rad,8)
    state["stair"]=dict(flights=levels,risers=n,rise=h/n,diameter=2*r)


def observatory():
    z=c.FLOOR_Z+c.STOREY*c.LEVELS[c.CORE_ID]
    p=(0.,0.,z)
    r=apothem(c.CORE_ID)-.19
    def circle(a):
        return ring(add(p,Z,1.1+2.38*m.sin(a)),r*m.cos(a),32)
    bottom=ring(p,r,32)
    seat=circle(0)
    batch("star-base","carbon").loft([bottom,ring(add(p,Z,.48),r,32)])
    batch("star-glass","skylight").loft([ring(add(p,Z,.48),r,32),seat])
    ribs=batch("star-frame","steel")
    for i,v in enumerate(bottom):
        if i%2==0:
            ribs.tube(v,seat[i],.041)
        ribs.tube(seat[i-1],seat[i],.043)
        q=add(v,Z,.49)
        batch("star-base","trim").tube(add(bottom[i-1],Z,.49),q,.057)
    for j in range(1,8):
        upper=circle(m.pi*j/16)
        batch("star-glass","skylight").loft([seat,upper])
        for i,v in enumerate(upper):
            if i%2==0:
                ribs.tube(seat[i],v,.035,8)
            if j in (4,7):
                ribs.tube(upper[i-1],v,.028)
        seat=upper
    batch("star-glass","skylight").poly(seat)
    for i in range(16):
        p=radial(i*m.tau/16)
        a=add((0.,0.,z+.55),p,r-.04)
        batch("star-beacon","lamp").tube(a,add(a,Z,.14),.04)

def furnish(part,p,kind):
    """以本层地坪为原点。家具坐标和朝向不随地形振幅漂移。"""
    def out(mat):
        return batch(part,mat)
    def point(x,y,z):
        return add(p,(x,y,z))
    def box(mat,xyz,size,a=0.):
        out(mat).box(add(p,xyz),size,radial(a),radial(a+m.pi/2))
    def bar(mat,a,b,r=.023,n=9):
        out(mat).tube(add(p,a),add(p,b),r,n)
    def disk(mat,x,y,z,h,r):
        bar(mat,(x,y,z),(x,y,z+h),r,24)
    def plant(x,y,h=0):
        disk("ivory",x,y,h,.27,.16)
        disk("bark",x,y,h+.27,.015,.13)
        for i in range(9):
            d=radial(i*2.4)
            q=(x,y,h+.28)
            a=add(add(q,d,.22),Z,.29+.10*m.sin(i))
            bar("leaf",q,a,.013,6)
            side=cross(Z,d)
            mid=add(a,d,-.07)
            tip=add(add(a,d,.11),Z,.11)
            out("leaf" if i%2 else "sage").poly([add(q,Z,.11),add(mid,side,-.092),tip,add(mid,side,.092)])
    def chair(x,y,a=0.,w=.51,deep=.51,n=1):
        # 正面朝局部 X 正向。
        u,v=radial(a),radial(a+m.pi/2)
        def xyz(i,j,z):
            return add(add((x,y,z),u,i),v,j)
        for i in (-1,1):
            for j in (-1,1):
                bar("carbon",xyz(.42*deep*i,.415*w*j,0),xyz(.34*deep*i,.37*w*j,.38),.029)
        box("oak",xyz(0,0,.36),(deep,w,.08),a)
        for i in range(n):
            b=w*((i+.5)/n-.5)
            box("cloth",xyz(.018,b,.45),(deep-.05,w/n-.016,.12),a)
            box("cloth",xyz(-deep*.43,b,.675),(.113,w/n-.018,.48),a)
        if deep>.65:
            for j in (-1,1):
                box("cloth",xyz(0,j*w/2,.53),(deep,.108,.35),a)
                box("linen",xyz(-.13,j*(w/2-.21),.68),(.21,.33,.32),a)
    def tap(x,y,z):
        bar("steel",(x,y,z),(x,y,z+.28),.024)
        bar("steel",(x,y,z+.28),(x+.18,y,z+.28),.025)
        bar("steel",(x+.18,y,z+.28),(x+.18,y,z+.205),.022)
    def round_table(x,y,r,z):
        disk("carbon",x,y,0,.04,r*.52)
        disk("steel",x,y,.04,z-.08,.074)
        disk("oak",x,y,z-.045,.052,r)
    if kind=="gym":
        for x in (1.46,2.27):
            box("cloth",(x,.36,.018),(.68,2.05,.034))
            for y in (-.5,1.2):
                box("azure",(x,y,.04),(.61,.038,.01))
        # 健身单车，双侧飞轮、车架、曲柄、座管和把手。
        for y in (-.42,.73):
            bar("carbon",(2.94,y,.06),(3.77,y,.06),.052)
        bar("steel",(3.35,-.42,.1),(3.35,.73,.1),.057)
        bar("carbon",(3.35,-.42,.09),(3.35,-.24,1.04),.041)
        bar("trim",(3.35,-.34,.69),(3.35,.69,.19),.046)
        bar("steel",(3.35,.08,.28),(3.35,.73,1.18),.038)
        bar("carbon",(3.06,.73,1.18),(3.64,.73,1.18),.046)
        box("carbon",(3.35,-.24,1.04),(.31,.34,.086))
        bar("screen",(3.30,.47,.405),(3.4,.47,.405),.29,24)
        bar("trim",(3.29,.47,.405),(3.41,.47,.405),.214,24)
        for sign in (-1,1):
            q=(3.35+sign*.16,.068,.35)
            b=add(q,Y,.16*sign)
            bar("steel",(3.35,.068,.35),q)
            bar("steel",q,b)
            box("carbon",b,(.18,.105,.03))
        box("carbon",(2.27,-1.71,.24),(1.95,.59,.48))
        box("oak",(2.27,-1.71,.51),(1.99,.61,.06))
        for i in range(4):
            x=1.55+.47*i
            bar("steel",(x,-1.95,.68),(x,-1.47,.68),.031)
            for y in (-1.88,-1.54):
                bar("screen",(x,y-.052,.68),(x,y+.052,.68),.14,8)
        plant(1.65,2.89)
        for j in range(5):
            q=add(mul(radial(m.pi*1.25),3.93),radial(-m.pi/4),(j-2)*.57)
            box("oak",add(q,Z,.53),(.55,.53,1.06),-m.pi/4)
            box("steel",add(add(q,radial(m.pi*.25),.28),Z,.79),(.21,.027,.04),-m.pi/4)
    elif kind=="studio":
        for sign in (-1,1):
            a=sign*m.pi/4
            mid=(sign*2.54,-2.54,0)
            def work(x,y,z):
                return add(add(add(mid,radial(a),x),radial(a+m.pi/2),y),Z,z)
            box("oak",work(0,0,.76),(2.25,.84,.077),a)
            for i in (-1,1):
                for j in (-1,1):
                    bar("carbon",work(i*.96,j*.32,0),work(i*.96,j*.32,.734),.037)
            chair(*work(0,.74,0)[:2],a-m.pi/2)
            if sign<0:
                box("carbon",work(0,-.21,1.15),(1.04,.077,.61),a)
                box("azure",work(0,-.165,1.16),(.95,.02,.5),a)
                for k in range(5):
                    box("screen",work(-.2,-.147,1.32-.08*k),(.37+.06*(k%3),.012,.035),a)
                box("ivory",work(0,.21,.815),(.53,.2,.036),a)
                box("carbon",work(0,-.21,.86),(.18,.15,.13),a)
            else:
                box("sage",work(.3,0,.81),(1.07,.72,.02),a)
                for j in range(3):
                    q=work(.1+.22*j,0,.824)
                    disk("ivory",*q[:2],q[2],.14+.07*j,.101)
                for j in range(4):
                    box("linen",work(-.58,.04,.815+.033*j),(.46,.51,.033),a+.035*j)
        box("oak",(0,-4.04,.51),(2.35,.41,1.02))
        for h in (.18,.61):
            for j in range(19):
                box(("cloth","linen","brick","ivory","sage")[j%5],(-1.+j*.111,-3.88,h+.145),
                    (.097,.27,.23+.04*(j%4)))
        plant(-1.36,-3.7)
    elif kind=="media":
        box("linen",(1.12,.06,.011),(4.18,4.53,.021))
        chair(-.61,0.,0.,3.04,.93,4)
        for sign in (-1,1):
            chair(.48,sign*2.29,-sign*.97,.93,.81)
            box("carbon",(3.57,sign*1.73,.77),(.39,.37,1.54))
            for z in (.47,1.09):
                bar("steel",(3.35,sign*1.73,z),(3.4,sign*1.73,z),.145,20)
                bar("screen",(3.344,sign*1.73,z),(3.35,sign*1.73,z),.112,20)
            plant(2.59,sign*2.63)
        box("carbon",(4.185,0,1.39),(.16,3.16,1.86))
        box("screen",(4.09,0,1.39),(.045,3.05,1.755))
        # 屏幕上以小型天体图形呼应火星主题。
        bar("brick",(4.055,.39,1.4),(4.069,.39,1.4),.61,44)
        for j in range(20):
            y=1.41*m.cos(39*j)
            z=1.4+.76*m.sin(14*j)
            if m.hypot(y-.39,z-1.4)>.64:
                bar("lamp",(4.058,y,z),(4.068,y,z),.008+.004*(j%3))
        box("oak",(3.85,0,.25),(.62,2.85,.50))
        round_table(1.04,-.12,.6,.46)
        box("ivory",(1.01,-.07,.485),(.35,.24,.036),.36)
    elif kind=="sky":
        disk("linen",.93,-.2,.004,.016,1.67)
        round_table(.92,-.15,.54,.46)
        for i,a in enumerate((0,1.55,3.4,4.85)):
            x,y,_=add((.92,-.15,0.),radial(a),1.26)
            chair(x,y,a+m.pi,.92,.79)
        q=(-1.93,-1.9,1.18)
        for i in range(3):
            bar("steel",q,add((*q[:2],0.),radial(i*m.tau/3),.57),.036)
        d=unit((-.64,-.6,.74))
        bar("carbon",q,add(q,Z,.31),.084)
        q=add(q,Z,.29)
        for mat,a,b,r in (("steel",-.33,.54,.158),("trim",.54,.65,.175),
                          ("screen",.65,.66,.143),("carbon",-.55,-.33,.074)):
            bar(mat,add(q,d,a),add(q,d,b),r,18)
        plant(-2.89,-.42)
    elif kind=="galley":
        for face in (2,3,4):
            a=face*m.pi/3
            u=radial(a)
            v=cross(Z,u)
            def at(q,t,z):
                return add(add((0,0,z),u,q),v,t)
            for i in range(-1,2):
                box("oak",at(2.68,i*.77,.435),(.65,.749,.87),a)
                box("steel",at(2.34,i*.77,.68),(.042,.32,.048),a)
            box("ivory",at(2.67,0,.89),(.756,2.35,.074),a)
            if face==2:
                box("screen",at(2.66,0,.94),(.57,1.14,.026),a)
                for i in (-1,1):
                    q=at(2.66,.26*i,.95)
                    disk("steel",*q[:2],q[2],.012,.206)
                    disk("carbon",*q[:2],q[2]+.012,.014,.18)
            if face==3:
                box("steel",at(2.7,0,.94),(.45,.72,.03),a)
                box("screen",at(2.7,0,.956),(.385,.656,.012),a)
                tap(-2.96,0,.92)
            if face==4:
                box("carbon",at(2.67,-.75,1.15),(.48,.58,.45),a)
                box("port",at(2.42,-.75,1.15),(.035,.49,.29),a)
        round_table(.38,-.14,.72,.764)
        for j in range(4):
            a=(j+.5)*m.pi/2
            q=add((.38,-.14,0),radial(a),1.04)
            chair(*q[:2],a+m.pi)
            disk("ivory",.38+.48*m.cos(a),-.14+.48*m.sin(a),.775,.023,.139)
        for j in range(5):
            disk("fruit",.38+.125*m.cos(1.27*j),-.14+.125*m.sin(1.27*j),.78,.104,.071)
        plant(1.65,1.87)
        plant(1.67,-1.91)
    elif kind=="suite":
        # 分离卧室与卫浴，两扇开门共用连廊门厅。
        box("ivory",(-.36,1.177,1.33),(.10,4.18,2.66))
        box("ivory",(-.36,3.37,1.33),(.10,.24,2.66))
        for j in (-1,1):
            y=j*.925
            x=.87 if j<0 else 1.27
            for lo,hi in ((-.36,x-.525),(x+.525,apothem("WING-01"))):
                box("ivory",((lo+hi)/2,y,1.33),(hi-lo,.09,2.66))
            box("ivory",(x,y,2.41),(1.06,.09,.5))
            for side in (-1,1):
                box("oak",(x+side*.52,y,1.08),(.06,.133,2.16))
            box("oak",(x,y,2.165),(1.09,.14,.065))
        box("linen",(-1.75,-.52,.013),(2.59,2.29,.025))
        box("oak",(-1.94,-.47,.20),(2.1,1.58,.4))
        box("cloth",(-2.98,-.47,.57),(.117,1.73,1.14))
        box("ivory",(-1.94,-.47,.506),(2.02,1.56,.222))
        box("cloth",(-1.56,-.47,.642),(1.33,1.596,.087))
        box("sage",(-1.05,-.47,.694),(.21,1.60,.024))
        for y in (-.853,-.087):
            box("linen",(-2.56,y,.692),(.442,.66,.142))
        for i in (-1,0,1):
            q=add((-1.34,2.31,.83),radial(m.pi/6),i*.56)
            box("oak",q,(.548,.59,1.66),m.pi/6)
        plant(1.96,-1.79)
        # 玻璃淋浴隔间、洗手台、镜面和坐便器。
        box("deck",(.31,2.412,.072),(1.07,1.044,.144))
        box("mist",(.836,2.412,1.19),(.022,1.044,2.11))
        box("mist",(.015,1.9,1.19),(.48,.022,2.11))
        bar("steel",(-.214,2.45,.16),(-.214,2.45,2.07))
        bar("steel",(-.214,2.45,2.07),(.132,2.45,2.07))
        disk("steel",.132,2.45,2.,.063,.16)
        box("oak",(1.66,2.18,.436),(1.08,.54,.872),-m.pi/6)
        disk("ivory",1.66,2.18,.872,.146,.208)
        tap(1.50,2.35,.864)
        box("steel",(1.805,2.41,1.55),(.85,.058,.91),-m.pi/6)
        box("azure",(1.782,2.37,1.55),(.78,.042,.85),-m.pi/6)
        disk("ivory",2.63,1.38,.012,.42,.271)
        disk("steel",2.63,1.38,.432,.019,.186)
        box("ivory",(2.975,1.38,.42),(.197,.48,.84))


def build(key,p,normals,connected):
    shell(key,p,normals,connected)
    main=key==c.CORE_ID
    if main:
        spiral()
        observatory()
    for i,kind in enumerate(("gym","studio","media","sky") if main else ("galley","suite")):
        furnish(kind,(p[0],p[1],c.FLOOR_Z+c.STOREY*i),kind)
