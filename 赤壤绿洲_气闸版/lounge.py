"""赤壤绿洲 / 首层起居厅 · Rhino Python 3, geometry in metres."""
import Rhino as R, Rhino.Geometry as G, Rhino.DocObjects as D
import System, os, random, json, math
from System.Drawing import Color
from math import sin,cos,pi,radians as rad,hypot,sqrt
d=__rhino_doc__
P=G.Point3d
pre='ORBIT/'
layers=['内饰_天顶与墙面','内饰_流线家具','内饰_灯光与全息']
def source():
    return {o.Name:o for o in d.Objects.FindByLayer(d.Layers.FindName('03_核心舱体'))}
base=source()
bb=lambda name:base['Outpost2/'+name].Geometry.GetBoundingBox(True)
Z=bb('floor-CORE-010/deck').Max.Z
H=bb('floor-CORE-011/oak').Min.Z-Z
Ri=bb('CORE-01/grp').Max.X
assert abs(Ri-4.34558)<.001 and abs(H-3.45)<.001 and d.ModelUnitSystem==R.UnitSystem.Meters
S=.615*Ri
C=.65*Ri
W=.908*Ri
A=2*pi
# Local +Y points south. The stair axis is (2.04,-2.04).
def xyz(x,y,z):return P(-x,-y,Z+z)
def pol(a,r,z):return (r*cos(a),r*sin(a),z)
def xy(a,r,t,z):return (r*cos(a)-t*sin(a),r*sin(a)+t*cos(a),z)
def mix(a,b,t):return a+(b-a)*t
def span(a,b,n):return [mix(a,b,i/n) for i in range(n+1)]
def powr(x,p):return math.copysign(abs(x)**p,x)
def gap(p):return hypot(p[0]-2.04,p[1]+2.04)
def arc(a,b,r,z,n=96):return [pol(t,r,z) for t in span(rad(a),rad(b),n)]
parts={}
roles={}
lamps=[]
def mesh(k):
    if k not in parts:parts[k]=G.Mesh()
    return parts[k]
def grid(k,rows,loop=False,wrap=False,caps=False,rev=False):
    m=mesh(k)
    v=m.Vertices.Count
    n=len(rows);w=len(rows[0])
    for row in rows:
        for x,y,z in row:m.Vertices.Add(-x,-y,Z+z)
    for i in range(n-1+int(wrap)):
        a=v+i*w;b=v+((i+1)%n)*w
        for j in range(w-1+int(loop)):
            l=(j+1)%w
            f=(a+j,b+j,b+l,a+l)
            m.Faces.AddFace(*(f[::-1] if rev else f))
    if caps:
        for a,flip in [(v,rev),(v+(n-1)*w,not rev)]:
            row=rows[0 if a==v else -1]
            x,y,z=[sum(t)/w for t in zip(*row)]
            b=m.Vertices.Add(-x,-y,Z+z)
            for j in range(w):
                f=(b,a+j,a+(j+1)%w)
                m.Faces.AddFace(*(f[::-1] if flip else f))
def sweep(k,profile,a=0,b=360,n=144,closed=True,cap=False,fn=pol):
    full=b-a==360
    grid(k,[[fn(t,r,z) for r,z in profile] for t in span(rad(a),rad(b),n)[:n+int(not full)]],closed,full,cap)
def ring(k,r,z,w,a=0,b=360,n=176,h=None):
    sweep(k,[(r+w*cos(t),z+(h or w)*sin(t)) for t in span(0,A,12)[:-1]],a,b,n,cap=b-a!=360)
def lathe(k,profile,fn=pol,n=128):
    grid(k,[[fn(t,r,z) for t in span(0,A,n)[:-1]] for r,z in profile],True,False,True,True)
def rod(k,points,r,sides=8,loop=False):
    rows=[]
    for i,p in enumerate(points):
        u=points[(i+1)%len(points) if loop else min(i+1,len(points)-1)]
        v=points[i-1 if loop else max(i-1,0)]
        x,y,z=[a-b for a,b in zip(u,v)]
        l=hypot(x,y,z)
        x/=l;y/=l;z/=l
        h=hypot(x,y)
        a,b=(-y/h,x/h) if h>.000001 else (1.,0.)
        w=r[i] if isinstance(r,list) else r
        rows.append([(p[0]+w*(a*cos(t)+b*z*sin(t)),p[1]+w*(b*cos(t)-a*z*sin(t)),p[2]-w*h*sin(t)) for t in span(0,A,sides)[:-1]])
    grid(k,rows,True,loop,not loop)
def pillow(k,fn,e=.52,f=.55,n=36,l=18):
    rows=[]
    for b in span(-pi/2+.0005,pi/2-.0005,l):
        c=powr(cos(b),f)
        rows.append([fn(c*powr(cos(t),e),c*powr(sin(t),e),powr(sin(b),f)) for t in span(0,A,n)[:-1]])
    grid(k,rows,True,False,True,True)
def dot(k,p,r):
    x,y,z=p;m=mesh(k);v=m.Vertices.Count
    for a,b,c in [(r,0,0),(0,r,0),(-r,0,0),(0,-r,0),(0,0,r),(0,0,-r)]:
        m.Vertices.Add(-x-a,-y-b,Z+z+c)
    for i in range(4):
        j=(i+1)%4
        m.Faces.AddFace(v+i,v+j,v+4);m.Faces.AddFace(v+j,v+i,v+5)
def lamp(group,p,c,intensity):
    lamps.append((group,p,c,intensity))
# RGB, roughness, metallic, transmission, emission
palette={
 'ash':('394457',.31,.32),'ink':('121a2b',.24,.47),'carbon':('192233',.35,.49),
 'pearl':('edf1fa',.27,.08),'linen':('c7d1e1',.81,0),'mist':('dbe3ed',.86,0),
 'dusk':('8497b4',.82,0),'piping':('98a6bc',.53,0),'velvet':('2c3e56',.95,0),
 'weft':('485d78',.94,0),'glass':('334c72',.12,.18,.57),'mirror':('132741',.1,.68),
 'night':('070d21',.41,.16,0,'050b1c'),'rim':('8198b7',.24,.64),
 'ice':('d8f3ff',.2,0,0,'c3e7ff'),'cyan':('74daff',.2,0,0,'44cfff'),
 'glint':('95beee',.24,.12,0,'426ea6'),'trail':('6986ae',.36,0,0,'344c77'),
 'amber':('ffdfb5',.22,0,0,'ffbe78'),'champagne':('edd5ba',.32,.24,0,'744827'),
 'bronze':('9f7257',.36,.36,0,'633317'),'slate':('081733',.18,.18,0,'071432'),
 'ocean':('174886',.28,.24,0,'123970'),'flame':('ff7218',.28,0,.23,'ff590b'),
 'honey':('ffaf28',.26,0,.14,'ff920f'),'core':('ffe398',.22,0,0,'ffd967'),
 'smoke':('f25410',.35,0,.69,'b42705'),'petal':('e35936',.56,0,0,'441008'),
 'sage':('46796c',.66,0),'copper':('ce9164',.25,.6),'lip':('e1e8f4',.27,.1,0,'604637')}
for j in range(5):palette['veil'+str(j)]=('8bcbff',.2,0,.33+j*.14,'4c95ec')
def K(layer,name,mat,role=''):
    k=(layer,name,mat)
    roles[k]=role
    return k
def L(name,mat):return K(2,name,mat)
def B(name,mat,role=''):return K(0,name,mat,role)
def F(name,mat,role=''):return K(1,name,mat,role)
def col(h):return Color.FromArgb(*(int(h[i:i+2],16) for i in (0,2,4)))
def material(key):
    rgb,rough,metal,trans,emit=(*palette[key],0,None)[:5] if len(palette[key])==3 else (*palette[key],None)[:5]
    m=D.Material();m.Name='ORBIT.'+key
    m.ToPhysicallyBased();p=m.PhysicallyBased
    p.BaseColor=R.Display.Color4f(col(rgb));p.Metallic=metal;p.Roughness=rough
    if trans:p.Opacity=1-trans;p.OpacityIOR=1.07
    if emit:p.Emission=R.Display.Color4f(col(emit))
    if key in ('linen','mist','dusk'):p.Sheen=.04;p.Specular=.08
    if key in ('velvet','ink','glass','slate','carbon','ocean'):
        p.Specular=.018;p.Metallic=.0;p.ReflectiveIOR=1.02
    if key=='night':
        p.Specular=0;p.Metallic=0;p.Roughness=1;p.BaseColor=R.Display.Color4f(col('010315'))
    if key=='ash':p.Metallic=.13;p.Roughness=.38
    if key=='pearl':p.Specular=.21;p.Roughness=.37
    p.SynchronizeLegacyMaterial()
    return m
def seating():
    a,b=78,254
    # Floating toe kick, continuous lower lip and a re-entrant back section
    sweep(F('月弧 · 地脚','ink','foot'),[(1.81,0),(S-.15,0),(S-.13,.13),(1.79,.13)],a,261,160,cap=True)
    def soft(k,profile,start,end,w=.065):
        rows=[]
        mid=sum(r for r,z in profile)/len(profile)
        zh=sum(z for r,z in profile)/len(profile)
        for t in span(start,end,192):
            s=min(1,(t-start)/3,(end-t)/3)
            q=1-sqrt(max(0,1-(1-s)**2))
            rows.append([pol(rad(t),mix(r,mid,w*q),mix(z,zh,.58*q)) for r,z in profile])
        grid(k,rows,True,False,True)
    soft(F('月弧 · 流线底托','pearl'),[(1.70,.09),(S-.065,.09),(S-.024,.10),(S,.134),(S,.183),(S-.009,.21),(S-.035,.225),(1.69,.247),(1.65,.232),(1.63,.20),(1.63,.16),(1.65,.118)],a-2,257,.44)
    soft(F('月弧 · 环抱背壳','pearl'),[(S-.25,.213),(S-.105,.213),(S-.064,.246),(S-.064,.529),(S-.049,.558),(S-.018,.578),(S,.608),(S,.68),(S-.008,.72),(S-.03,.752),(S-.068,.774),(S-.12,.78),(S-.17,.775),(S-.206,.75),(S-.222,.704),(S-.256,.38)],a-2,b+2,.46)
    sweep(F('月弧 · 内凹腰槽','bronze'),[(S-.062,.222),(S-.061,.555)],a,b,152,False)
    for t in span(rad(a+.3),rad(b-.3),162):
        rod(F('月弧 · 163道竖肋','champagne'),[pol(t,S-.056,z) for z in [.223,.25,.51,.554]],[.009,.015,.015,.009],10)
    ring(L('月弧 · 2800K洗墙','amber'),S-.033,.23,.014,a,b)
    ring(L('月弧 · 漫反射','lip'),S-.041,.551,.01,a,b)
    ring(L('月弧 · 踢脚灯','amber'),S-.147,.075,.009,a,259)
    for j,(t,u) in enumerate(zip([80,100,120,140,160,180,200,220,240],[100,120,140,160,180,200,220,240,265])):
        def seat(x,y,z):
            chaise=max(0,(y+.3)/1.3) if j==8 else 0
            return pol(rad((t+u)/2+(u-t-.16)*y/2),2.006+.395*x+chaise*(.08*x+.052),.323+.097*z-.009*(x*x+y*y))
        pillow(F('月弧 · '+('贵妃榻' if j==8 else '座垫%02d'%(j+1)),'linen'),seat,.36 if j<8 else .59,.54,56,24)
        if j==8:
            pillow(F('贵妃榻 · 延伸托盘','pearl'),lambda x,y,z:pol(rad(252.5+12.5*y),2.054+.466*x,.17+.082*z),.58,.53,64,24)
            pillow(F('贵妃榻 · 内收底脚','ink','foot'),lambda x,y,z:pol(rad(252.5+10.5*y),2.054+.325*x,.074+.074*z),.48,.52,56,20)
        rod(F('座垫 · 滚边','piping'),[seat(powr(cos(q),.36 if j<8 else .59),powr(sin(q),.36 if j<8 else .59),0) for q in span(0,A,88)[:-1]],.004,6,True)
    for j,t in enumerate([89,104,119,134,149,164,179,194,209,224,239]):
        h=.19+.016*sin(j*7.3)
        def back(x,y,z):return pol(rad(t+7.19*y+z*.64*sin(j*3.8)),2.25+.125*x+.064*z+.012*sin(5*y+2*j)*z*z,.582+h*z+.02*y*cos(j*3))
        pillow(F('羽绒靠包 %02d'%(j+1),['mist','linen','mist','dusk','linen'][j%5]),back,.55,.57,44,24)
    for t in (115,186,228):
        pillow(F('亚麻腰枕','dusk' if t!=186 else 'mist'),lambda x,y,z:pol(rad(t+6*y),2.016+.105*x+.04*z,.53+.134*z+.026*y),.56,.66)
    for t in [104,165,225,249]:
        lamp('暖槽',pol(rad(t),S+.095,.30),'ffb56d',.16)

def ceiling():
    top=H-.052
    # Blended return around the spiral stair
    def dr(t):return abs((math.degrees(t)+45+180)%360-180)
    def cr(t):return C-1.33*(.5+.5*cos(pi*min(1,dr(t)/51)))
    def outer(t):
        a=rad(dr(t));D=hypot(2.04,2.04)
        if dr(t)<25:return D*cos(a)-sqrt(max(0,1.22**2-(D*sin(a))**2))
        return W+.01
    ts=[rad(x) for x in span(-225,135,720)[:-1]]
    grid(B('天穹 · 午夜蓝','night'),[[pol(t,cr(t)*r,top-.062*r*r) for t in ts] for r in span(.001,1,24)],True,False,False,True)
    grid(B('天穹 · 内凹反射槽','ink'),[[pol(t,cr(t)+x,z) for x,z in [(0,top-.062),(0,H-.149),(.015,H-.181),(.042,H-.195)]] for t in ts],False,True,rev=True)
    grid(B('天穹 · 环形吊顶','rim'),[[pol(t,mix(cr(t)+.042,outer(t),q),H-.195-.066*sin(q*pi/2)) for q in span(0,1,12)] for t in ts],False,True)
    for shift,z,r,c in [(-.005,H-.176,.024,'ice'),(.043,H-.199,.006,'glint'),(.078,H-.206,.005,'ink')]:
        rod(L('天穹 · 6500K环带',c),[pol(t,cr(t)+shift,z) for t in ts],r,12,True)
    rng=random.Random(691)
    for j in range(2250):
        t=rng.uniform(0,A);r=C*sqrt(rng.random())
        if r>cr(t)-.045:continue
        z=top-.062*(r/cr(t))**2-.009
        size=.003+.019*rng.random()**6
        dot(L('星尘',['trail','glint','ice','cyan'][rng.choices([0,1,2,3],[6,3,2,1])[0]]),pol(t,r,z),size)
        if size>.0105 and j%4==0:
            x,y,_=pol(t,r,z)
            for a in [0,pi/2]:
                rod(L('星芒','ice'),[(x+u*cos(a),y+u*sin(a),z) for u in [-.025,0,.025]],[.0006,.003,.0006],5)
    for j in range(8):
        points=[]
        for t in span(.15+j*.79,.77+j*.83,70):
            r=1.2+.18*j+.13*sin(3*t)
            if r<cr(t)-.06:points.append(pol(t,r,top-.062*(r/cr(t))**2-.012))
        if len(points)>2:rod(L('偏心星轨','trail'),points,.0027,6)
    for j in range(82):
        a=rad(rng.uniform(14,43));r=rng.uniform(C-.19,C-.045)
        bottom=rng.uniform(2.10,2.78)
        radius=rng.uniform(.0025,.008)
        for i in range(5):
            rod(L('光瀑 %d'%(i+1),'veil'+str(i)),[pol(a,r,mix(top-.07,bottom,(i+q)/5)) for q in (0,1)],[radius*(1-i*.15),radius*(.85-i*.15)],6)
    for t in [42,137,218,285]:
        lamp('星环',pol(rad(t),cr(rad(t))-.40,H-.335),'c5deff',.58)
def walls():
    # Door axes local 0,90,270. Leave the NW stair quadrant completely open.
    for j,(a,b) in enumerate([(18,72),(108,252)]):
        sweep(B('弧幕 · 烟晶玻璃','glass','foot'),[(W,0),(W+.014,0),(W+.014,H-.265),(W,H-.265)],a,b,144,cap=True)
        for t in span(a,b,round((b-a)/14)):
            rod(B('弧幕 · 细框','carbon','foot'),[pol(rad(t),W-.015,z) for z in [0,H-.265]],.021,12)
        for z,r,key in [(.038,.038,'carbon'),(.086,.007,'glint'),(H-.327,.043,'carbon'),(H-.316,.021,'ice'),(H-.387,.007,'glint')]:
            ring(B('弧幕 · 边槽',key,'foot' if z==.038 else ''),W-(.053 if key!='carbon' else .006),z,r,a,b,152)
    for a in (0,90,270):
        sweep(B('门楣 · 靛蓝内衬','carbon'),[(W-.02,2.18),(W+.014,2.18),(W+.014,H-.26),(W-.02,H-.26)],a-18,a+18,64,cap=True)
        ring(L('门楣 · 周界光槽','ice'),W-.051,H-.316,.021,a-18,a+18,64)
        ring(L('门楣 · 导航','glint'),W-.033,2.215,.009,a-14,a+14,36)
        for i in range(3):
            ring(L('门楣 · 识别灯','cyan'),W-.036,2.39+.042*i,.007,a-2+i*.38,a+2-i*.38,12)
    for j,angle in enumerate([46,136,224]):
        t=rad(angle)
        def wall(x,y,z):return pol(t-x/W,W-y,z+1.58)
        def loop(w,h,r,depth):
            return [wall(sx*(w-r)+r*cos(u),depth,sz*(h-r)+r*sin(u)) for i,(sx,sz) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]) for u in span(i*pi/2,(i+1)*pi/2,24)]
        for y,r,mat in [(.055,.064,'ink'),(.115,.029,'glint'),(.133,.020,'ice')]:
            rows=[]
            for i,(sx,sz) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
                for u in span(i*pi/2,(i+1)*pi/2,24):
                    rows.append([wall(sx*.66+(.67+r*cos(v))*cos(u),y+r*sin(v),sz*.189+(.67+r*cos(v))*sin(u)) for v in span(0,A,16)[:-1]])
            grid(L('轨道窗 %d'%(j+1),mat),rows,True,True,rev=True)
        for depth,w,h,c in [(.065,.968,.566,'carbon'),(.099,.924,.52,'slate')]:
            grid(L('星图 %d'%(j+1),c),[[wall(x,depth,z) for z in (-h,h)] for x in span(-w,w,58)])
        rod(L('星图边线','glint'),loop(.922,.52,.055,.106),.008,8,True)
        # Globe with geodesic graticule, orbits and telemetry
        cx=-.19 if j!=2 else .16
        grid(L('行星暗面','ocean'),[[wall(cx+r*cos(u),.112,r*sin(u)) for u in span(0,A,80)[:-1]] for r in [.001,.356]],True)
        for r,w,mat in [(.359,.006,'cyan'),(.375,.002,'glint'),(.417,.002,'trail')]:
            rod(L('电离层',mat),[wall(cx+r*cos(u),.121,r*sin(u)) for u in span(0,A,96)[:-1]],w,6,True)
        for q in range(-4,5):
            for b in [0,1]:
                uv=[(.355*cos(u)*sin(q*.31),.355*sin(u)) for u in span(-pi/2,pi/2,36)]
                rod(L('经纬网','glint'),[wall(cx+(y if b else x),.125,(x if b else y)) for x,y in uv],.0019,5)
        rng=random.Random(13+j)
        for i in range(860):
            x,y=rng.uniform(-1,1),rng.uniform(-1,1)
            if x*x+y*y<.94 and sin(x*9+j)+sin(y*7-2*x)+.5*cos(13*x+y*11)+.25*sin(30*y)>0.55:
                dot(L('点阵陆地','ice' if i%4 else 'cyan'),wall(cx+.35*x,.132,.35*y),rng.uniform(.003,.009))
        for i in range(3):
            rod(L('卫星轨迹','cyan' if i==0 else 'trail'),[wall(cx+.53*cos(q),.142,.13*sin(q)+.19*cos(q+i*.18)) for q in span(0,A,100)[:-1]],.003,5,True)
        for i in range(32):
            x=.449+i*.012 if cx<0 else -.82+i*.012
            rod(L('频谱','glint' if i%4 else 'ice'),[wall(x,.134,z) for z in [-.32,-.30+.11*rng.random()]],.003,5)
        for i in range(9):
            x=.48 if cx<0 else -.82
            rod(L('遥测','glint' if i%3 else 'cyan'),[wall(u,.134,.31-.041*i) for u in [x,x+rng.uniform(.076,.32)]],.004,5)
        for i in range(36):dot(L('标尺','glint'),wall(-.82+i*.047,.132,-.455),.005)
def table():
    lathe(F('海雾 · 地毯','velvet','rug'),[(1.54,.004),(1.575,.009),(1.576,.012),(1.563,.015),(1.54,.015)])
    for r in [1.47,1.489,1.55]:ring(F('海雾 · 缝线','weft'),r,.016,.002)
    lathe(F('月石 · 下层','pearl','rugfoot'),[(.27,.015),(.35,.015),(.405,.026),(.48,.064),(.557,.115),(.582,.14),(.585,.157),(.567,.17),(.49,.179)])
    lathe(F('月石 · 暗腰','ink'),[(.415,.177),(.452,.186),(.465,.238)])
    ring(L('月石 · 间接照明','cyan'),.452,.205,.008)
    lathe(F('月石 · 上层','pearl'),[(.38,.221),(.51,.233),(.63,.263),(.675,.295),(.68,.31),(.676,.323),(.66,.34),(.613,.355),(.525,.366),(.476,.365),(.469,.352)])
    ring(F('月石 · 嵌条','rim'),.68,.308,.003)
    lathe(F('月石 · 黑晶','mirror'),[(.455,.352),(.469,.353),(.468,.364),(.46,.366)])
    ring(L('月石 · 内嵌光圈','glint'),.459,.367,.003)
    def place(x,y):return lambda t,r,z:(x+r*cos(t),y+r*sin(t),.366+z)
    lathe(F('花器 · 蓝釉','ocean'),[(.054,0),(.08,.018),(.095,.08),(.086,.124),(.049,.183),(.042,.22),(.048,.239)],place(-.14,.046))
    rng=random.Random(32)
    for i in range(12):
        a=2.4*i;r=.04+.013*i
        x=-.14+cos(a)*r;y=.046+sin(a)*r;z=.786-.012*i+rng.uniform(-.03,.03)
        rod(F('枝叶','sage'),[(-.14,.046,.586),(x,y,z)],.003,6)
        for j in range(5):
            u=j*A/5
            pillow(F('珊瑚花','petal' if i%4 else 'amber'),lambda X,Y,T:(x+.025*cos(u)+X*.027,y+.025*sin(u)+Y*.024,z+T*.021+.009*X),1,1,10,6)
        dot(F('花蕊','honey'),(x,y,z+.018),.018)
    for x,y in [(.19,.12),(.24,-.091)]:
        lathe(F('茶碟','rim'),[(.066,0),(.107,.009),(.109,.013)],place(x,y),48)
        lathe(F('瓷杯','pearl'),[(.042,.013),(.058,.041),(.062,.10),(.058,.101),(.056,.093)],place(x,y),48)
        lathe(F('红茶','bronze'),[(.054,.093),(.055,.094)],place(x,y),48)
def hearth():
    a=rad(31);r=2.17
    def pos(x,y,z):return xy(a,r+y,-x,z)
    def fn(t,u,z):return pos(u*cos(t),.42*u*sin(t),z)
    lathe(F('雾焰 · 内收底座','carbon','foot'),[(.81,0),(.858,.017),(.873,.043),(.857,.064),(.753,.092),(.52,.114),(.42,.182),(.415,.24)],fn)
    for u,z,radius in [(.868,.059,.013),(.609,.119,.008),(.479,.19,.006)]:
        rod(L('雾焰 · 冰蓝悬浮环','cyan'),[fn(t,u,z) for t in span(0,A,124)[:-1]],radius,10,True)
    lathe(F('雾焰 · 椭圆黑陶','ink'),[(.37,.213),(.51,.225),(.67,.248),(.85,.302),(.969,.37),(1.036,.433),(1.045,.465),(1.032,.486),(.994,.495),(.93,.486),(.874,.451),(.798,.418)],fn)
    rod(F('雾焰 · 唇边','copper'),[fn(t,1.028,.487) for t in span(0,A,124)[:-1]],.007,8,True)
    lathe(L('雾化盘','flame'),[(.756,.417),(.778,.425),(.739,.432)],fn)
    rng=random.Random(488)
    for i in range(93):
        x=rng.uniform(-.79,.79);y=rng.uniform(-.216,.216)*sqrt(1-(x/.8)**2)
        h=rng.uniform(.112,.51)*(1-.33*abs(x));w=rng.uniform(.026,.083)
        phase=rng.uniform(0,A);dx=rng.uniform(-.134,.134)
        for m,f in [(rng.choice(['smoke','flame','honey']),1),('core',.45)]:
            grid(L('雾焰 · 水雾',m),[[pos(x+dx*q*f+.049*q*sin(q*8+phase)*f+w*scale*f*cos(t),y+.63*w*scale*f*sin(t)-.021*(1-f),.434+h*q*f) for t in span(0,A,10)[:-1]] for q,scale in [(0,.53),(.15,.95),(.3,.89),(.5,.61),(.66,.42),(.85,.22),(1,.035)]],True,False,True,True)
    for i in range(90):dot(L('雾焰 · 金尘','honey'),pos(rng.uniform(-.8,.8),rng.uniform(-.16,.16),rng.uniform(.5,.98)),rng.uniform(.002,.008))
    for x in [-.45,.45]:lamp('水雾',pos(x,-.155,.657),'ff832c',.24)

def build():
    for f in (ceiling,walls,seating,table,hearth):f()
    for k,m in parts.items():
        m.Normals.ComputeNormals();m.Compact()
        if not m.IsValid:raise ValueError((k,m.IsValidWithLog()))
def layer(name,parent=None):
    old=d.Layers.FindName(name)
    if old:return old
    ll=D.Layer();ll.Name=name
    if parent:ll.ParentLayerId=parent.Id
    return d.Layers[d.Layers.Add(ll)]
def mats():
    ids={}
    for key in palette:
        m=material(key)
        old=next((t for t in d.Materials if not t.IsDeleted and t.Name==m.Name),None)
        if old:
            ids[key]=old.MaterialIndex
            if not d.Materials.Modify(m,ids[key],True):raise RuntimeError(key)
        else:ids[key]=d.Materials.Add(m)
    return ids
def show():
    root=layer('08_核心舱内饰')
    ls=[layer(name,root).Index for name in layers]
    ids=mats()
    for name,obj in base.items():
        if name.startswith('Outpost2/gym/') and not obj.IsHidden:
            assert d.Objects.Hide(obj.Id,True)
        if name.startswith(('Outpost2/downlight/','Outpost2/walk/')) and not obj.Attributes.GetUserString('ORBIT.retain'):
            m=G.Mesh();save=G.Mesh()
            for part in obj.Geometry.SplitDisjointPieces():
                pt=part.GetBoundingBox(True).Center
                (save if abs(pt.X)<4.35 and abs(pt.Y)<4.35 and Z-.01<pt.Z<Z+H else m).Append(part)
            if save.Vertices.Count:
                at=obj.Attributes.Duplicate()
                at.LayerIndex=ls[0];at.Name=pre+'归档/'+name
                at.Visible=False
                assert d.Objects.AddMesh(save,at)!=System.Guid.Empty
                at=obj.Attributes.Duplicate();at.SetUserString('ORBIT.retain','1')
                assert d.Objects.ModifyAttributes(obj.Id,at,True)
                assert d.Objects.Replace(obj.Id,m)
        if name=='Outpost2/floor-CORE-010/deck':
            at=obj.Attributes.Duplicate()
            if not at.GetUserString('ORBIT.original'):at.SetUserString('ORBIT.original',str(at.MaterialIndex))
            at.MaterialSource=D.ObjectMaterialSource.MaterialFromObject;at.MaterialIndex=ids['ash']
            assert d.Objects.ModifyAttributes(obj.Id,at,True)
    old={o.Name:o for i in ls for o in d.Objects.FindByLayer(d.Layers[i]) or [] if o.Attributes.GetUserString('ORBIT.generated')=='1'}
    for k,m in parts.items():
        group,label,mat=k
        at=D.ObjectAttributes();at.Name=pre+label+'/'+mat;at.LayerIndex=ls[group]
        at.MaterialSource=D.ObjectMaterialSource.MaterialFromObject;at.MaterialIndex=ids[mat]
        at.ColorSource=D.ObjectColorSource.ColorFromObject;at.ObjectColor=col(palette[mat][0])
        at.SetUserString('ORBIT.generated','1');at.SetUserString('ORBIT.role',roles[k] or '-')
        if at.Name in old:
            oid=old.pop(at.Name).Id
            assert d.Objects.Replace(oid,m)
            assert d.Objects.ModifyAttributes(oid,at,True)
        else:assert d.Objects.AddMesh(m,at)!=System.Guid.Empty
    for o in old.values():d.Objects.Delete(o.Id,True)
    existing={q.LightGeometry.Name:q.Index for q in d.Lights if not q.IsDeleted}
    for i,(group,p,c,intensity) in enumerate(lamps):
        q=G.Light();q.LightStyle=G.LightStyle.WorldPoint;q.Location=xyz(*p)
        q.Name=pre+group+'/%02d'%i
        q.Diffuse=col(c);q.Specular=col(c)
        q.Intensity={'星环':1.12,'暖槽':.21,'水雾':.46}[group]
        q.PowerWatts={'星环':28.,'暖槽':3.2,'水雾':7.5}[group]
        q.SetAttenuation(1,0,1);q.ShadowIntensity=.55
        at=D.ObjectAttributes();at.Name=q.Name;at.LayerIndex=ls[2]
        if q.Name in existing:assert d.Lights.Modify(existing[q.Name],q)
        else:assert d.Lights.Add(q,at)>=0
    print('installed',len(parts),len(lamps))
def install():
    build()
    undo=d.BeginUndoRecord('ORBIT 深空起居厅')
    prev=d.Views.RedrawEnabled
    try:
        d.Views.RedrawEnabled=False;show()
    finally:
        if undo:d.EndUndoRecord(undo)
        d.Views.RedrawEnabled=prev
        d.Views.Redraw()
def cam(x=-.937,y=-4.302,z=1.35,tx=-.31,ty=-.32,tz=1.2,lens=22):
    view=d.Views.ActiveView
    v=view.ActiveViewport
    v.SetCameraLocations(xyz(tx,ty,tz),xyz(x,y,z));v.CameraUp=G.Vector3d.ZAxis
    v.Camera35mmLensLength=lens
    v.ConstructionPlaneVisible=False;v.ConstructionGridVisible=False;v.WorldAxesVisible=False
    v.DisplayMode=R.Display.DisplayModeDescription.GetDisplayMode(R.Display.DisplayModeDescription.RenderedId)
    view.Redraw()
def snap(w=1000,h=720,file='test.png'):
    cap=R.Display.ViewCapture()
    cap.Width=w;cap.Height=h;cap.ScaleScreenItems=False;cap.DrawAxes=False
    cap.DrawGrid=False;cap.DrawGridAxes=False
    img=cap.CaptureToBitmap(d.Views.ActiveView)
    try:img.Save(os.path.join(os.path.dirname(path),file),System.Drawing.Imaging.ImageFormat.Png)
    finally:img.Dispose()

def qa():
    """Project the built meshes onto the walking plane. Sample at <10 mm.
    Clearance is reduced by 5 mm for sampling, plus 1 mm for projection."""
    docobs=[o for ll in d.Layers if not ll.IsDeleted for o in d.Objects.FindByLayer(ll) or []]
    installed=[o for o in docobs if o.Attributes.GetUserString('ORBIT.generated')=='1']
    bad=[o.Name for o in docobs if not o.Geometry.IsValid]
    spiral=[o.Geometry for o in docobs if (o.Name or '').startswith('Outpost2/spiral/')]
    obstacles=G.Mesh()
    for m in spiral:obstacles.Append(m)
    radius=0;bottom=100;top=-100;touch=[];foot={};maxf=0
    portals=[0,90,270]
    contact=[]
    for o in installed:
        m=o.Geometry;box=m.GetBoundingBox(True)
        bottom=min(bottom,box.Min.Z);top=max(top,box.Max.Z)
        rr=max(hypot(v.X,v.Y) for v in m.Vertices)
        radius=max(radius,rr)
        if o.Attributes.LayerIndex==d.Layers.FindName(layers[1]).Index:maxf=max(maxf,rr)
        role=o.Attributes.GetUserString('ORBIT.role')
        if role in ('foot','rug','rugfoot'):
            foot[o.Name]=round(box.Min.Z-Z-(.015 if role=='rugfoot' else 0),6)
        if box.Min.Z<Z+2.055 and '海雾' not in o.Name:
            obstacles.Append(m)
        for s in spiral:
            if G.BoundingBox.Intersection(s.GetBoundingBox(True),box).IsValid:
                if G.Intersect.Intersection.MeshMeshFast(m,s):touch.append(o.Name)
        for hull in ('CORE-01/grp','reveal/carbon','hull-window/mist','floor-CORE-011/oak'):
            if G.Intersect.Intersection.MeshMeshFast(m,base['Outpost2/'+hull].Geometry):contact.append((o.Name,hull))
    # XY clearance to a continuous loop, bending around the inside of the NW stair.
    # Compress vertical coordinates instead of collapsing the triangles.
    obstacles.Transform(G.Transform.Scale(G.Plane.WorldXY,1,1,.00002))
    R0=3.225;R1=1.69;dst=hypot(2.04,2.04)
    delta=math.acos((dst**2+R0**2-R1**2)/(2*dst*R0))
    beta=math.acos((dst**2+R1**2-R0**2)/(2*dst*R1))
    route=[pol(t,R0,0) for t in span(-pi/4+delta,7*pi/4-delta,2050)]
    route += [(2.04+R1*cos(t),-2.04+R1*sin(t),0) for t in span(3*pi/4+beta,3*pi/4-beta,800)]
    def clearance(track):
        vals=[]
        for x,y,z in track:
            p=P(-x,-y,0)
            near=obstacles.ClosestPoint(p)
            vals.append((p.DistanceTo(near),round(-x,3),round(-y,3)))
        c,x,y=min(vals)
        return [round(2*(c-.006),4),x,y]
    routes={'loop':clearance(route)}
    for a in portals:routes[str((a+180)%360)]=clearance([pol(rad(a),r,0) for r in span(R0,Ri,140)])
    lights=[l for l in d.Lights if not l.IsDeleted and (l.LightGeometry.Name or '').startswith(pre)]
    result=dict(floor=Z,clear=H,inradius=Ri,limit=.92*Ri,highest=top,lowest=bottom,radius=radius,furniture_radius=maxf,
                meshes=len(installed),lights=len(lights),bad=bad,stair_contacts=touch,hull_contacts=contact,
                offsets=foot,clear_width_xy=routes,hidden_gym=sum(o.IsHidden for o in docobs if (o.Name or '').startswith('Outpost2/gym/')),
                layer_counts={ll.Name:len(d.Objects.FindByLayer(ll) or []) for ll in d.Layers if not ll.IsDeleted},
                model_objects=len(docobs),weather=d.Strings.GetValue('Orbit.Weather'))
    print(json.dumps(result,ensure_ascii=False))
    return result
