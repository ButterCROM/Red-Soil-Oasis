"""在 Rhino 9 中执行。检查真实文档、道路、通道、材质和 CSV，结束后恢复火星白昼。"""
import csv
import runpy
from pathlib import Path
from time import perf_counter
import Rhino.Geometry as G
import scriptcontext as sc

root=Path(__file__).resolve().parent
doc=globals().get("__rhino_doc__",sc.doc)

def load(name):
    return runpy.run_path(str(root/(name+".py")),init_globals={"__rhino_doc__":doc})

ops=load("live_ops")
session=ops["session"]
if not sc.sticky.get(session+("dispatch",)):
    load("control_panel")
panel=sc.sticky[session+("dispatch",)]
c=ops["config"]
lm=ops["lm"]
layers={**ops["layers"],"survey":c.PREVIEW_LAYER}
csv_file=root/"survey_report.csv"
results=[]
samples=[]
worst={}
clock=perf_counter()
rounds=globals().get("ROUNDS",3)


def capture():
    return {layer:{(o.Name,str(o.Id)) for o in lm.objects(name)} for layer,name in layers.items()}


def read_points():
    with csv_file.open(encoding="utf-8-sig",newline="") as handle:
        rows=list(csv.DictReader(handle))
    by_id={row["编号"]:row for row in rows}
    assert len(rows)==len(by_id)==ops["status"]()["points"]
    assert set(by_id)=={"ORIGIN",*c.CABINS,*c.EQUIPMENT,*c.ENRICHMENT,*c.NEW_SITES,
                        *("LEG-%02d"%i for i in range(1,ops["status"]()["legs"]+1))}
    dots=[o.Geometry.Text for o in lm.objects(c.PREVIEW_LAYER) if isinstance(o.Geometry,G.TextDot)]
    assert len(dots)==len(rows)+2
    for key,row in by_id.items():
        if key.startswith("LEG-"):
            assert any(t.startswith("L"+key[-2:]+" ") for t in dots),key
        else:
            assert any(t.startswith("["+key+": ") for t in dots),key
    return by_id


def walk():
    # 肩宽、携物宽度以及全宽的水平扫线。检验成品门口，不依赖生成参数。
    start=c.CABINS["WING-02"][0][1]-ops["engine"]["apothem"]("WING-02")-.37
    end=c.CABINS[c.GARDEN_ID][0][1]-2.03
    rays=[G.Ray3d(G.Point3d(x,start,c.FLOOR_Z+h),G.Vector3d.YAxis)
          for x in (-.79,-.43,0.,.43,.79) for h in (.026,.92,1.52,1.98)]
    for group in ("core","corridors"):
        for obj in lm.objects(layers[group]):
            if not (obj.Name or "").startswith("Outpost2/"):
                continue
            for ray in rays:
                t=G.Intersect.Intersection.MeshRay(obj.Geometry,ray)
                assert t<0 or t>=end-start,(obj.Name,ray.Position,t)
    return len(rays)


def geometry():
    snap=capture()
    for layer,name in layers.items():
        objs=lm.objects(name)
        assert objs and all(o.Geometry.IsValid for o in objs)
        if layer!="survey":
            assert len({o.Name for o in objs})==len(objs),name
    assert not ops["state"]["fallback"]
    assert ops["state"].get("seam_error",0.)<=c.STAGE_TOL
    by_id=read_points()
    mesh=ops["find"]("terrain","terrain","soil").Geometry
    errors=[]
    tx,ty=c.ENTRY["lift"]
    w,d=c.ENTRY["lift_size"]
    for key,row in by_id.items():
        if key not in c.CABINS and key!="ORIGIN":
            p=G.Point3d(*(float(row[k]) for k in ("X(m)","Y(m)","Z(m)")))
            errors.append(p.DistanceTo(mesh.ClosestPoint(p)))
            if key.startswith("LEG-"):
                pad=c.LEGS_SPEC["foot"]
                assert c.path_clearance((p.X,p.Y))>pad,("垫脚侵入道路",key)
                dist2=max(0,abs(p.X-tx)-w/2)**2+max(0,abs(p.Y-ty)-d/2)**2
                assert dist2>(pad+.1)**2,("货梯贴近垫脚",key)
    assert max(errors)<=c.STAGE_TOL
    return snap,by_id,max(errors)


def public_routes():
    """用实际网格检查东西步道、旋梯、地板接缝与观景点。"""
    import math
    models=[o for g in ("core","corridors","greenhouse") for o in lm.objects(layers[g])
            if (o.Name or "").startswith("Outpost2/")]
    mesh=G.Mesh()
    for obj in models:
        mesh.Append(obj.Geometry)
    intersect=G.Intersect.Intersection.MeshRay
    def ray(x,y,z,d):
        return intersect(mesh,G.Ray3d(G.Point3d(x,y,z),d))
    count=0
    support=0
    width=c.CORRIDOR_SPEC["walkway"]
    for level,left,right in ((0,-c.WING_OFFSET+1.70,.75),(1,-c.WING_OFFSET+.12,c.DOME_X+.81)):
        h=c.FLOOR_Z+level*c.STOREY
        for y in (-width/2+.005,-.41,0.,.41,width/2-.005):
            for z in (.026,.42,.92,1.41,1.98):
                hit=ray(left,y,h+z,G.Vector3d.XAxis)
                assert hit<0 or hit>right-left,("东西步道受阻",level+1,left+hit,y,h+z)
                count+=1
            # 沿全线向下探测楼板，含法兰内外和平台边缘。
            n=math.ceil((right-left)/.09)
            for i in range(n+1):
                x=left+(right-left)*i/n
                hit=ray(x,y,h+.09,-G.Vector3d.ZAxis)
                assert .078<hit<.092,("地板缺口或高差",level+1,x,y,hit)
                support+=1
    stair=c.STAIR
    n=stair["risers"]
    clearance=[]
    for floor in range(c.LEVELS[c.CORE_ID]):
        for i in range(n):
            angle=math.radians(-66+312*(i+.5)/n)
            z=c.FLOOR_Z+(floor+(i+1)/n)*c.STOREY
            for radius in (.46,.79):
                x=stair["x"]+radius*math.cos(angle)
                y=stair["y"]+radius*math.sin(angle)
                below=ray(x,y,z+.05,-G.Vector3d.ZAxis)
                head=ray(x,y,z+.05,G.Vector3d.ZAxis)
                assert abs(below-.05)<c.STAGE_TOL and head>=1.95,("旋梯",floor,i,below,head)
                clearance.append(head+.05)
    for floor in range(c.LEVELS[c.CORE_ID]+1):
        for x in (-.27,0.,.27):
            d=ray(stair["x"]+x,.52,c.FLOOR_Z+floor*c.STOREY+1.43,G.Vector3d.YAxis)
            assert d<0 or d>1.18,("梯口",floor,x,d)
    assert ray(c.DOME_X,0.,c.FLOOR_Z+c.STOREY+1.56,G.Vector3d.ZAxis)>1.3
    assert len(ops["state"]["spans"])==5
    assert ops["state"]["entry"]["masonry"]==c.ENTRY["masonry"]
    assert ops["state"]["entry"]["risers"]%2==0
    return dict(east_west=count,deck=support,spiral=len(clearance),minimum=min(clearance))


def solar_steps():
    """从两座塔的成品网格读取尺寸，验证动作顺序、复位和无关对象。"""
    before=capture()
    pv=c.PV
    for key in c.PV_KEYS:
        (x,y,_)=c.ENRICHMENT[key]["center"]
        for sign in (-1,1):
            panel=(x+sign*(pv["radius"]+pv["inset"]),y)
            assert c.path_clearance(panel)>pv["radius"],("光伏盘展开侵入道路",key)
    def widths():
        result=[]
        for key in c.PV_KEYS:
            pieces=[ops["find"]("equipment",key,k).Geometry for k in ("cell","solar")]
            assert all(g.IsValid for g in pieces)
            box=pieces[0].GetBoundingBox(True)
            box.Union(pieces[1].GetBoundingBox(True))
            result.append(box.Diagonal.X)
        assert abs(result[0]-result[1])<c.STAGE_TOL
        return result[0]
    def protected():
        return {(o.Name,o.Id):o.Geometry.DataCRC(0) for layer in layers.values() for o in lm.objects(layer)
                if not (o.Name or "").startswith(tuple("Outpost2/"+k+"/" for k in c.PV_KEYS))}
    original=protected()
    stamp=csv_file.stat().st_mtime_ns
    assert c.PV_MODE=="展开" and not ops["set_solar"]("停放")["ok"]
    values=[widths()]
    for mode in ("收盘","停放","收盘","展开"):
        action("双塔"+mode,"set_solar",mode,ui=True)
        assert ops["status"]()["solar"]==mode
        if mode=="停放":
            assert not ops["set_solar"]("展开")["ok"]
        values.append(widths())
        assert before==capture() and original==protected() and stamp==csv_file.stat().st_mtime_ns
    assert values[0]>values[1]>values[2]
    assert abs(values[1]-values[2]-2*c.PV["stroke"])<c.STAGE_TOL
    assert values[:2]==values[-1:-3:-1]
    return values


def action(label,name,*args,ui=False,display=False):
    old=capture()
    stamp=csv_file.stat().st_mtime_ns
    r=panel(name,*args) if ui else ops[name](*args)
    assert r["ok"],r["summary"]
    worst[label]=max(worst.get(label,0.),r["seconds"])
    results.append((label,r["seconds"]))
    if display:
        assert old==capture() and stamp==csv_file.stat().st_mtime_ns
        if name=="toggle_utility_highlight":
            for k in c.COLORS:
                o=ops["find"]("equipment","net",k)
                rgb=o.GetMaterial(True).DiffuseColor
                expected=c.COLORS[k] if k==args[0] else c.MATERIALS[k][0]
                assert (rgb.R,rgb.G,rgb.B)==expected
        if name=="toggle_night_warm_lights":
            assert bool(args[0])!=doc.Lights.Skylight.Enabled
    return old


try:
    action("初始装配","reset_default")
    base,default_rows,err=geometry()
    print("通行扫线",walk(),"初始误差",err,"接缝",ops["state"]["seam_error"])
    print("默认入口",ops["state"]["entry"])
    print("通行验收",public_routes())
    print("光伏盘片外宽",solar_steps())
    assert not ops["add_wing_module"]("north")["ok"]
    assert not ops["move_equipment"]("EQ-WIND-01",0.,0.)["ok"]
    assert base==capture()
    for i in range(rounds):
        print("第",i+1,"轮")
        old=action("改坡","set_terrain_slope",2.,ui=True)
        slope,points,err=geometry()
        assert slope["corridors"]==old["corridors"]
        for group,prefix in (("core","Outpost2/entrance/"),("greenhouse",("Outpost2/FARM-","Outpost2/agri/"))):
            clean=lambda s:{a for a in s[group] if not a[0].startswith(prefix)}
            assert clean(slope)==clean(old)
        assert points["LEG-01"]!=default_rows["LEG-01"]
        action("水循环","toggle_utility_highlight","water",display=True)
        old=action("拆花园","set_garden_installed",False,ui=True)
        empty,reduced,err2=geometry()
        assert len(reduced)==50 and all(reduced[k]==points[k] for k in reduced)
        assert all(old[k]==empty[k] for k in ("terrain","equipment","greenhouse"))
        assert ops["find"]("core","north-cap","steel")
        assert not any("GARDEN-01" in k[0] for g in empty.values() for k in g)
        assert ops["set_garden_installed"](False)["ok"] and empty==capture()
        action("装花园","set_garden_installed",True,ui=True)
        again,reinstalled,err3=geometry()
        assert reinstalled==points
        public_routes()
        assert c.HIGHLIGHT=="water" and c.TERRAIN_AMP==2.
        action("供电","toggle_utility_highlight","power",display=True)
        action("营养液","toggle_utility_highlight","nutrient",ui=True,display=True)
        action("取消高亮","toggle_utility_highlight",None,display=True)
        action("夜景","toggle_night_warm_lights",True,ui=True,display=True)
        action("重置","reset_default")
        final,rows,err4=geometry()
        assert rows==default_rows and c.TERRAIN_AMP==1.2 and not c.NIGHT_WARM_MODE
        assert [len(final[k]) for k in final]==[len(base[k]) for k in base]
        samples.append((max(err,err2,err3,err4),doc.Materials.Count,len(list(doc.RenderMaterials))))
    assert len({r[1:] for r in samples})==1,samples
finally:
    if not results or results[-1][0]!="重置":
        ops["reset_default"]()
print("各轮最大误差与材质数",samples)
print("最慢时间",worst)
print("合计",perf_counter()-clock,"通过" if max(worst.values())<=c.TIME_LIMIT else "存在超时")
