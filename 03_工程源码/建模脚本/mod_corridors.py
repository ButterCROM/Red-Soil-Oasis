"""分层连廊。西侧双层，东侧二层，南北首层，东端与膜面开口共边。"""

def build_corridors():
    s = c.CORRIDOR_SPEC
    depth,r = s["thickness"],s["inner"]
    for a,b,route_id,(p,q,axis) in routes():
        side = cross(Z,axis)
        span = dot(sub(q,p),axis)
        assert span > 2*depth and abs(span-c.GAPS.get(b,c.GAPS["WING-01"]))<c.STAGE_TOL
        assert s["flange"] <= min(c.SIDE_LEN/2,s["height"]-c.MODULE_SPEC["bevel"],
                                  c.MODULE_SPEC["height"]-s["height"]-c.MODULE_SPEC["bevel"])
        state.setdefault("spans",[]).append(span)
        route = b in c.GAPS
        steps = s["folds"]*2
        batch(route_id,"bellows").loft([profile(add(p,axis,depth+(span-2*depth)*i/steps),side,
                                        s["outer" if i%2 else "inner"]) for i in range(steps+1)])
        for wall,sign in ((p,1),(q,-1)):
            front = add(wall,axis,sign*depth)
            back = add(front,axis,-sign*s["seal"])
            v = mul(side,sign)
            for mat,part,start,end,rad in (("steel","flange",wall,back,s["flange"]),
                                          ("carbon","seal",back,front,s["outer"])):
                batch(part,mat).loft([profile(start,v,rad),profile(end,v,rad),
                                     profile(end,v,r),profile(start,v,r)],loop=(part!="flange"))
            if not route:
                batch("hatch","grp").loft([profile(add(wall,axis,sign*.012),v,r),profile(back,v,r)],True)
            # 螺栓避开微藻支架中线。
            outline = profile(back,v,(s["outer"]+s["flange"])/2)
            for i,bolt in enumerate(outline):
                if i%7 in (0,2,4,6):
                    batch("bolt","carbon").tube(bolt,add(bolt,axis,sign*s["seal"]*.6),s["seal"]*.64,6)
        if route:
            mid = mul(add(p,q),.5)
            deck = (*mid[:2],mid[2]-s["height"]+c.FLOOR_Z-c.DECK_Z-.045)
            batch("walk","deck").box(deck,(span,s["walkway"],.09),axis,side)
            for sign in (-1,1):
                batch("guide","lamp").box(add(add(deck,side,.77*sign),Z,.048),(span,.026,.006),axis,side)
        if b == c.GH_ID:
            rim = state["seam"]
            projected = [add(v,axis,-dot(sub(v,q),axis)) for v in rim]
            shell = batch("transition","grp")
            # 过渡套沿洞口包边，中央保留完整净空。
            shoulder=[add(v,axis,min(.011,.5*dot(sub(w,v),axis))) for v,w in zip(projected,rim)]
            for i in range(len(rim)):
                shell.poly([shoulder[i-1],shoulder[i],rim[i],rim[i-1]])
                batch("transition","steel").tube(rim[i-1],rim[i],c.GREENHOUSE_SPEC["strut"],8)
            seat = batch("adapter","steel")
            seat.loft([projected,shoulder])
