"""生成正式放样几何与 CSV 行。世界坐标和尺寸来自拍板配置。"""
import Rhino.Geometry as G


def build_survey_coords(core_coords, leg_survey_data, eq_coords):
    s = c.SURVEY_SPEC
    origin = c.ORIGIN
    objects = []
    rows = []
    digits = s["digits"]

    def line(name,a,b):
        objects.append((name,G.LineCurve(G.Point3d(*a),G.Point3d(*b))))

    def label(name,text,p):
        objects.append((name,G.TextDot(text,G.Point3d(*p))))

    def row(key,category,p,delta=""):
        values = [f"{v:.{digits}f}" for v in p]
        rows.append((key,category,*(f"{v:.6f}" for v in p),delta))
        return f"[{key}: {', '.join(values)}]"

    for d,name in ((X,"+X 东"),(Y,"+Y 北")):
        end = add(origin,d,s["axis"])
        line(name,add(origin,d,-s["axis"]),end)
        label(name,name,end)
    for d in (X,Y):
        line("原点测量标志",add(origin,d,-s["cross"]),add(origin,d,s["cross"]))
    objects.append(("ORIGIN",G.Point(G.Point3d(*origin))))
    label("ORIGIN",row("ORIGIN","基准点",origin),add(origin,Z,s["leader"]))

    for key,p in core_coords.items():
        height = c.CABINS[key][1]+c.GREENHOUSE_SPEC["base"] if key==c.GH_ID else c.STOREY*c.LEVELS.get(key,1)
        if key==c.CORE_ID:
            height+=4.1
        end = add(p,Z,height+s["leader"])
        line(key,p,end)
        label(key,row(key,"舱体中心",p),end)
    for key,p in eq_coords.items():
        end = p[0],p[1],state["equipment_top"][key]+s["leader"]
        line(key,p,end)
        kinds={"FARM-01":"叶菜棚","FARM-02":"块茎棚","EQ-STORAGE":"储能配电舱","EQ-TREATMENT":"处理站",
               "SUB-BRICK-01":"制砖工坊",c.PV_KEYS[0]:"北光伏塔",c.PV_KEYS[1]:"南光伏塔"}
        label(key,row(key,kinds.get(key,"外设接地中心"),p),end)
    for data in leg_survey_data:
        key = data["id"]
        p = tuple(data[axis] for axis in ("x","y","z"))
        length = f"{data['delta_h']:.{digits}f}"
        row(key,"支腿接地点",p,f"{data['delta_h']:.6f}")
        objects.append((key,G.Point(G.Point3d(*p))))
        label(key+" 标注",f"L{key.rsplit('-',1)[1]} Z:{p[2]:.{digits}f} ΔH:{length}",
              add(p,Z,s["leg_label"]))
    if len({r[0] for r in rows}) != len(rows):
        raise ValueError("放样编号重复")
    return objects, rows
