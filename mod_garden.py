"""地球记忆花园。以架空地板为局部原点，入口朝南。"""

def furnish(p):
    f=c.FURNITURE
    def at(x,y,z=0):
        return add(p,(x,y,z))
    def obj(mat):
        return batch(c.GARDEN_ID+":inside",mat)
    def solid(base,profiles,mat,n=16):
        obj(mat).loft([ring(add(base,Z,h),r,n) for h,r in profiles],True)
    tree,table,crate=(at(*f[name]) for name in ("tree","table","crate"))
    solid(tree,[(0,.49),(.055,.49),(.095,.63),(.34,.65),(.38,.67)],"linen",24)
    solid(tree,[(.38,.59),(.396,.59)],"bark")
    solid(tree,[(.05,.50),(.085,.59)],"lamp")
    trunk=add(tree,Z,.38)
    obj("bark").tube(trunk,add(trunk,Z,1.14),.10)
    for i in range(9):
        d=radial(2.4*i)
        b=add(add(tree,d,.62 if i<6 else .26),Z,1.65+.10*(i%3)+.13*(i//6))
        obj("bark").tube(add(tree,Z,.87+.06*i),b,.048,7)
        solid(b,[(-.23,.19),(-.06,.41),(.17,.37),(.31,.16)],("leaf","sage","plant")[i%3],8)
        for side in (-1,1):
            fruit=add(add(b,d,.31),Z,-.13*side)
            solid(fruit,[(-.05,.022),(0,.058),(.05,.022)],"fruit",7)
    for i in range(7):
        d=radial(2.82+.195*i)
        a=add(tree,d,1.04)
        obj("carbon").box(add(a,Z,.19),(.29,.17,.38),d,cross(Z,d))
        obj("oak").box(add(a,Z,.413),(.48,.201,.064),d,cross(Z,d))
        obj("linen").box(add(add(a,d,.21),Z,.59),(.063,.23,.31),d,cross(Z,d))
    solid(table,[(0,.33),(.1,.13),(.7,.12),(.73,.59)],"carbon")
    r=f["diameter"]/2
    solid(table,[(.73,r),(.78,r)],"oak",32)
    solid(table,[(.78,.13),(.91,.20)],"sage")
    for i in range(f["seats"]):
        d=radial(m.tau*i/f["seats"])
        side=cross(Z,d)
        a=add(table,d,r+.28)
        obj("oak").box(add(a,Z,.435),(.44,.47,.066),d,side)
        obj("linen").box(add(add(a,d,.19),Z,.657),(.064,.465,.39),d,side)
        for j in (-1,1):
            b=add(a,side,.16*j)
            obj("carbon").tube(b,add(b,Z,.404),.034,8)
        solid(add(table,d,.57),[(.782,.102),(.811,.129)],"grp")
        solid(add(table,d,.12),[(.90,.035),(.95,.063),(1.,.027)],"fruit",7)
    obj("carbon").tube(add(table,Z,2.18),add(table,Z,2.75),.016)
    solid(table,[(2.12,.34),(2.17,.34),(2.29,.09)],"grain")
    solid(table,[(2.10,.29),(2.12,.29)],"lamp")
    obj("oak").box(add(crate,Z,.32),(.53,.72,.64))
    for j in range(3):
        obj("grain").box(add(crate,Z,.68+.079*j),(.54,.74,.057))
        for k in (-1,1):
            solid(add(crate,(.115*k,.205*(j-1),.91)),[(-.06,.055),(.01,.098),(.10,.047)],"plant",6)
    obj("lamp").box(at(0,-2.7,2.66),(1.4,.12,.074))
    # 北窗下的层板和分株，白橡木地板分缝。
    obj("oak").box(at(0,2.97,.14),(3.12,.27,.058))
    for i in (-1,0,1):
        a=at(.49*i,2.94,.169)
        solid(a,[(0,.093),(.14,.123)],"linen")
        for j in range(5):
            v=add(a,Z,.12)
            obj("sage").tube(v,add(add(v,radial(m.tau*j/5),.085),Z,.18),.031,5)
    for i in range(-9,10):
        y=i*.326
        obj("bark").box(at(0,y,.002),(2*(c.SIDE_LEN-abs(y)/m.sqrt(3)-.02),.007,.003))
