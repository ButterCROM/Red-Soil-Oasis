"""Rhino 9 Python 3. MCP 可用 runpy.run_path 注入 __rhino_doc__，再调用顶层函数。"""
import csv
import json
from contextlib import contextmanager
import math
import runpy
from copy import deepcopy
from pathlib import Path
from time import perf_counter
from functools import wraps
from System.IO import File, FileMode, FileAccess, FileShare
import Rhino as R
import scriptcontext as sc
from System.Drawing import Color

doc = globals().get("__rhino_doc__", sc.doc)
root = Path(__file__).resolve().parent
assembly = runpy.run_path(str(root/"run_stage3.py"), init_globals={"LIBRARY_ONLY":True})
assembly = assembly["publish"].__globals__
engine = assembly["stage"]
config = engine["c"]
lm = engine["lm"]
lm.bind(doc,config)
layers = config.STAGE_LAYERS
state = engine["state"]
batches = engine["batches"]
build = engine["build"]
fields = ("GARDEN_INSTALLED","HIGHLIGHT","AIRLOCK","ACTIVE_SCENE","NIGHT_WARM_MODE","TERRAIN_AMP","EXTRA_WINGS","CABINS","CORRIDORS","EQUIPMENT","PV_MODE")
session = ("oasis.v1",doc.RuntimeSerialNumber)
key_state="Oasis.State.v1"
key_flow="Oasis.Flow.v1"
armor_root="08_外置防护装甲"
armor_groups=("装甲_穹顶花瓣","装甲_农业滑轨壳","装甲_连廊护甲","装甲_窗洞百叶与驱动件")
armor_modes={"open":"采光","half":"半掩","closed":"全封"}
weather_armor={"day":"open","night":"half","dust_storm":"closed","solar_storm":"closed"}



def snapshot():
    return {name:deepcopy(getattr(config,name)) for name in fields}


defaults = snapshot()


def restore(values):
    for name,value in values.items():
        setattr(config,name,deepcopy(value))
    config.CORRIDORS=[tuple(pair) for pair in config.CORRIDORS]
    config.update_routes()


def find(group,part,mat):
    name = f"Outpost2/{part}/{mat}"
    return next(obj for obj in lm.objects(layers[group]) if obj.Name == name)


def log(message):
    print(message)
    R.RhinoApp.WriteLine(message)


def sync():
    active=R.RhinoDoc.ActiveDoc
    if active is None or active.RuntimeSerialNumber!=session[1]:
        raise ValueError("目标文档已切换，请回到原模型")
    owner=sc.sticky.get(("oasis.owner",str(root)),session[1])
    if owner!=session[1] and R.RhinoDoc.FromRuntimeSerialNumber(owner) is not None:
        raise ValueError("此工程的放样文件已由另一个文档接管")
    lm.bind(doc,config)
    raw=doc.Strings.GetValue(key_state)
    if raw:
        restore(json.loads(raw))


def status():
    sync()
    n=28+6*(int(config.GARDEN_INSTALLED)+len(config.EXTRA_WINGS))
    return dict(doc=doc.Name,amp=config.TERRAIN_AMP,garden=config.GARDEN_INSTALLED,
                night=config.NIGHT_WARM_MODE,scene=config.ACTIVE_SCENE,highlight=config.HIGHLIGHT,
                door=config.AIRLOCK,solar=config.PV_MODE,legs=n,points=1+len(config.CABINS)+len(config.EQUIPMENT)+
                len(config.ENRICHMENT)+len(config.NEW_SITES)+n,last=sc.sticky.get(session+("last",)))


def overlay():
    # 在文档中仅存储路径数据，绘制事件不创建可选择或导出的模型对象。
    key=session+("draw",)
    prev=sc.sticky.pop(key,None)
    pipe=R.Display.DisplayPipeline
    if prev is not None:
        pipe.PostDrawObjects -= prev
    kind=config.HIGHLIGHT
    if not kind:
        return
    import Rhino.Geometry as G
    color=Color.FromArgb(220,*config.COLORS[kind])
    raw=doc.Strings.GetValue(key_flow)
    if not raw:
        return
    arrows=[]
    dashes=[]
    for a,b,under,arrow in json.loads(raw)[kind]:
        h=.13 if under else .52+list(config.COLORS).index(kind)*.14
        u,v=(G.Point3d(x,y,z+h) for x,y,z in (a,b))
        if under:
            dashes.extend((G.Line(u,u+(v-u)*.33),G.Line(u+(v-u)*.55,u+(v-u)*.88)))
        if arrow:
            arrows.append(G.Line(u,v))
    def draw(sender,e):
        if e.RhinoDoc is None or e.RhinoDoc.RuntimeSerialNumber!=session[1]:
            return
        for line in dashes:
            e.Display.DrawLine(line,color,3)
        for line in arrows:
            e.Display.DrawArrow(line,color,0,.24)
    pipe.PostDrawObjects += draw
    sc.sticky[key]=draw


def operation(fn):
    @wraps(fn)
    def run(*args,**kwargs):
        start=perf_counter()
        busy=session+("busy",)
        if sc.sticky.get(busy):
            return dict(name=fn.__name__,seconds=0.,ok=False,summary="文档忙，请稍后重试")
        sc.sticky[busy]=True
        ok=False
        previous=None
        old=None
        try:
            sync()
            old=doc.Views.RedrawEnabled
            previous=snapshot()
            doc.Views.RedrawEnabled=False
            summary=fn(*args,**kwargs)
            value=json.dumps(snapshot(),ensure_ascii=False)
            if fn.__name__!="set_armor_state" and doc.Strings.GetValue(key_state)!=value:
                doc.Strings.SetString(key_state,value)
            sc.sticky[("oasis.owner",str(root))]=session[1]
            ok=True
        except Exception as exc:
            if previous is not None:
                restore(previous)
            summary=f"未执行，{exc}"
            if not isinstance(exc,ValueError):
                import traceback
                traceback.print_exc()
        finally:
            sc.sticky.pop(busy,None)
            if old is not None:
                doc.Views.RedrawEnabled=old
                if old:
                    doc.Views.Redraw()
        result=dict(name=fn.__name__,seconds=perf_counter()-start,ok=ok,summary=summary)
        log(f"{fn.__name__}  {result['seconds']:.6f} s  {summary}")
        sc.sticky[session+("last",)]=result
        update=sc.sticky.get(session+("refresh",))
        if update:
            update()
        return result
    return run


sync()



@contextmanager
def _switch_armor(mode,optional=False):
    """固定件留在类别层。先核对整套图层，切换失败时恢复已改的可见性。"""
    if mode not in armor_modes:
        raise ValueError("装甲支持 open / half / closed")
    table=doc.Layers
    if optional and table.FindByFullPath(armor_root,-1)<0:
        yield False
        return
    def layer(path):
        i=table.FindByFullPath(path,-1)
        if i<0:
            raise ValueError("缺少图层 "+path)
        return table[i]
    if not layer(armor_root).IsVisible:
        raise ValueError("请先显示 "+armor_root)
    changes=[]
    for group in armor_groups:
        path=armor_root+"::"+group
        if not layer(path).IsVisible:
            raise ValueError("请先显示 "+group)
        for posture in armor_modes:
            leaf=layer(path+"::"+posture)
            visible=posture==mode
            if leaf.IsVisible!=visible:
                if table.CurrentLayerIndex==leaf.Index or leaf.IsReference:
                    raise ValueError("无法切换当前或引用图层 "+leaf.FullPath)
                changes.append((leaf.Index,visible))
    def show(i,visible):
        leaf=table[i]
        leaf.IsVisible=visible
        if not table.Modify(leaf,i,True) or table[i].IsVisible!=visible:
            raise RuntimeError("图层切换失败 "+leaf.FullPath)
    history=[]
    try:
        for i,visible in changes:
            history.append((i,not visible))
            show(i,visible)
        yield True
        if doc.Strings.GetValue("Armor.State")!=mode:
            doc.Strings.SetString("Armor.State",mode)
    except Exception:
        for i,visible in reversed(history):
            if table[i].IsVisible!=visible:
                show(i,visible)
        raise


@operation
def set_armor_state(mode="open"):
    """仅切换当前模型的装甲预置姿态，不改天气或重建基地。"""
    with _switch_armor(mode):
        return "外置装甲 · "+armor_modes[mode]


def lighting(mode=None):
    night = config.NIGHT_WARM_MODE
    settings = doc.RenderSettings
    ambient = config.AMBIENT["night" if night else config.ACTIVE_SCENE]
    settings.AmbientLight = Color.FromArgb(*ambient)
    doc.RenderSettings = settings
    doc.Lights.Skylight.Enabled = not night
    if doc.Layers.FindName("08_核心舱内饰"):
        mode=mode or doc.Strings.GetValue("Orbit.Weather")
        if not night: mode="day"
        elif mode not in ("dust_storm","solar_storm"): mode="night"
        _lounge_lights(mode)


def _lounge_lights(mode):
    factors={"day":(.54,.46,.64),"night":(1.,1.,1.),"dust_storm":(1.12,1.32,1.14),
             "solar_storm":(1.26,1.18,1.06)}
    values={"星环":(0,1.12,28.),"暖槽":(1,.21,3.2),"水雾":(2,.46,7.5)}
    for obj in list(doc.Lights):
        if obj.IsDeleted: continue
        light=obj.LightGeometry
        name=(light.Name or "").split("/")
        if len(name)!=3 or name[0]!="ORBIT" or name[1] not in values: continue
        i,power,watts=values[name[1]]
        k=factors[mode][i]
        light.Intensity=power*k
        light.PowerWatts=watts*k
        if not doc.Lights.Modify(obj.Index,light):
            raise RuntimeError(light.Name)
    doc.Strings.SetString("Orbit.Weather",mode)


@operation
def set_weather(mode="day"):
    """场景曝光与起居厅灯光预设，不改动舱壳及舷窗材质。"""
    if mode not in weather_armor:
        raise ValueError("支持 day / night / dust_storm / solar_storm")
    if not doc.Layers.FindName("08_核心舱内饰"):
        raise ValueError("请先打开深空起居厅模型")
    posture=weather_armor[mode]
    with _switch_armor(posture,optional=True) as linked:
        config.NIGHT_WARM_MODE=mode!="day"
        lighting(mode)
    return "起居厅照明 · "+mode+("   装甲"+armor_modes[posture] if linked else "")


def paint(targets):
    render={r.Name:r for r in doc.RenderMaterials if (r.Name or "").startswith("Outpost2.")}
    history=[]
    try:
        for group in targets:
            layer=layers[group]
            for obj in lm.objects(layer):
                if not (obj.Name or "").startswith("Outpost2/"):
                    continue
                mat=obj.Name.split("/")[-1]
                if mat not in targets[group]:
                    continue
                if obj.IsLocked or obj.IsReference:
                    raise ValueError("对象不可写入 "+obj.Name)
                attr=obj.Attributes.Duplicate()
                idx=attr.MaterialIndex
                history.append((obj.Id,attr.Duplicate(),R.DocObjects.Material(doc.Materials[idx])))
                engine["material"](doc,mat,"Outpost2."+mat,idx,render)
                attr.ObjectColor=Color.FromArgb(*engine["material_values"](mat)[0])
                if mat=="port":
                    modes=R.Display.DisplayModeDescription
                    if config.NIGHT_WARM_MODE:
                        attr.SetDisplayModeOverride(modes.GetDisplayMode(modes.RenderedId))
                    else:
                        attr.RemoveDisplayModeOverride()
                if not doc.Objects.ModifyAttributes(obj.Id,attr,True):
                    raise RuntimeError("显示颜色更新失败 "+mat)
    except Exception:
        for oid,attr,material in history:
            doc.Materials.Modify(material,attr.MaterialIndex,True)
            doc.Objects.ModifyAttributes(oid,attr,True)
        raise


def windows():
    paint({"core":("port","lamp"),"greenhouse":("lamp",),"corridors":("lamp",)})


def earth():
    paint({"terrain":("soil","rock","rim","scree")})



def read_survey():
    with assembly["report"].open(encoding="utf-8-sig",newline="") as handle:
        rows = list(csv.DictReader(handle))
    positions = {r["编号"]:tuple(float(r[k]) for k in ("X(m)","Y(m)","Z(m)")) for r in rows}
    required=(*config.EQUIPMENT,*config.ENRICHMENT,*config.NEW_SITES)
    if len(positions)!=len(rows) or not set(required).issubset(positions):
        raise ValueError("放样表有缺项或重复编号，请重置后再试")
    if not all(math.isfinite(x) for p in positions.values() for x in p):
        raise ValueError("放样表含无效坐标")
    assembly["eq_coords"] = {key:positions[key] for key in required}
    engine["leg_survey_data"] = [
        dict(id=r["编号"],x=positions[r["编号"]][0],y=positions[r["编号"]][1],
             z=positions[r["编号"]][2],delta_h=float(r["伸缩量ΔH(m)"]))
        for r in rows if r["类型"]=="支腿接地点"]
    state["equipment_top"] = {}
    for obj in lm.objects(layers["equipment"])+lm.objects(layers["greenhouse"]):
        if (obj.Name or "").startswith("Outpost2/"):
            key = obj.Name.split("/")[1]
            top = obj.Geometry.GetBoundingBox(True).Max.Z
            state["equipment_top"][key] = max(state["equipment_top"].get(key,top),top)


def existing_seam():
    # 过渡段的外端顶点与 ETFE 开口共边。法兰端位于轴向零点。
    transition = find("corridors","transition","grp").Geometry
    _,origin,axis = engine["ports"](config.CORE_ID,config.GH_ID)
    side = engine["cross"](engine["Z"],axis)
    def local(p,d):
        return engine["dot"](engine["sub"](p,origin),d)
    points = {(v.X,v.Y,v.Z) for v in transition.Vertices}
    adapter=find("corridors","adapter","steel").Geometry
    start={(v.X,v.Y,v.Z) for v in adapter.Vertices}
    rim = [v for v in points-start if local(v,axis)>config.STAGE_TOL]
    if len(rim)<len(engine["profile"](origin,side,config.CORRIDOR_SPEC["throat"])):
        raise ValueError("无法读取温室接缝，请先重置")
    state["seam"] = sorted(rim,key=lambda v:math.atan2(v[2]-origin[2],local(v,side)))
    film = engine["Batch"]()
    film.mesh = find("greenhouse","ETFE","film").Geometry
    batches["greenhouse","ETFE","film"] = film


def rebuild(*groups,prepare=False):
    # Excel 独占 CSV 时先终止，避免模型和清单分别对应两个版本。
    if assembly["report"].exists():
        handle = File.Open(str(assembly["report"]),FileMode.Open,FileAccess.ReadWrite,FileShare.Read)
        handle.Dispose()
    # 缓存已通过网格与贴地校验的独立几何。命中时仍重写目标层并重新生成放样。
    signature=tuple((p.name,p.stat().st_mtime_ns) for p in sorted(root.glob("*.py")))
    stamp=(signature,groups,json.dumps((config.TERRAIN_AMP,config.AIRLOCK,config.GARDEN_INSTALLED,
              config.EXTRA_WINGS,config.EQUIPMENT,config.CABINS,config.PV_MODE),sort_keys=True))
    cache=sc.sticky.setdefault(session+("mesh-cache",str(root)),{})
    cached=cache.get(stamp) if "legs" in groups else None
    if prepare and cached:
        return
    batches.clear()
    state.clear()
    state["fallback"] = 0
    engine["times"].clear()
    if cached:
        surfaces,metrics,legs,coords=cached
        state.update(deepcopy(metrics))
        for key,mesh in surfaces.items():
            buf=engine["Batch"]()
            buf.mesh=mesh
            batches[key]=buf
        engine["leg_survey_data"]=deepcopy(legs)
        engine["centers"]={k:p for k,(p,_) in config.CABINS.items() if k!=config.GH_ID}
        assembly["eq_coords"]=deepcopy(coords)
        engine["terrain_mesh"]=surfaces.get(("terrain","terrain","soil"))
        if engine["terrain_mesh"] is None:
            engine["terrain_mesh"]=find("terrain","terrain","soil").Geometry
    else:
        construct(groups)
    assembly["build_survey"]()
    if not cached and "legs" in groups:
        if len(cache)>=12:
            cache.pop(next(iter(cache)))
        cache[stamp]=({k:v.mesh for k,v in batches.items() if k[0] in groups or
                       (k[0] in ("core","greenhouse") and "equipment" in groups)},deepcopy(state),
                      deepcopy(engine["leg_survey_data"]),deepcopy(assembly["eq_coords"]))
        # 默认全装配已包含同振幅的全部贴地部件，不必再次采样。
        if set(groups)==set(layers):
            sloped=("terrain","legs","equipment")
            chosen={k:v for k,v in cache[stamp][0].items() if k[0] in sloped or
                    k[1] in ("entrance","agri","FARM-01","FARM-02")}
            cache[(signature,sloped,stamp[2])]=(chosen,*cache[stamp][1:])
    if not prepare:
        commit(groups)


def prepare_presets():
    """面板启动时预生成常用坡度，禁止写入模型或 CSV。"""
    sync()
    saved=snapshot()
    start=perf_counter()
    try:
        restore(defaults)
        rebuild("terrain","core","greenhouse","legs","corridors","equipment",prepare=True)
        for amp in (1.2,1.6,2.0):
            config.TERRAIN_AMP=amp
            rebuild("terrain","legs","equipment",prepare=True)
    finally:
        restore(saved)
        batches.clear()
        state.clear()
        state["fallback"]=0
    elapsed=perf_counter()-start
    log(f"准备地形方案 {elapsed:.4f} s")
    return elapsed


def construct(groups):
    if "equipment" not in groups or "legs" not in groups:
        read_survey()
    if "terrain" in groups:
        terrain = build("terrain",engine["terrain"].build_terrain)
    else:
        terrain = find("terrain","terrain","soil").Geometry
    engine["terrain_mesh"] = terrain
    if "terrain" in groups:
        assembly["build_landscape"]()
    core,gh = engine["core"],engine["gh"]
    if "core" in groups:
        _,engine["centers"] = build("core",core.build_core_modules)
    else:
        engine["centers"] = {k:p for k,(p,_) in config.CABINS.items() if k!=config.GH_ID}
    if "greenhouse" in groups:
        build("greenhouse",gh.build_greenhouse)
    if "legs" in groups:
        mounts = core.leg_layout()+gh.leg_layout()
        engine["leg_survey_data"] = build("legs",engine["legs"].build_hydraulic_legs,terrain,mounts)
        if state["fallback"] or state["error"]>config.STAGE_TOL:
            raise ValueError("支腿超出有效地形")
    if "corridors" in groups:
        if "greenhouse" not in groups:
            existing_seam()
        build("corridors",engine["corridors"].build_corridors)
        engine["verify_joints"]()
    if "equipment" in groups:
        assembly["build_equipment"]()


def commit(groups):
    actual=list(groups)
    if "equipment" in groups:
        for g in ("core","greenhouse"):
            if g not in actual:
                actual.append(g)
    def replace(g,name):
        if g=="core" and name.startswith("Outpost2/entrance/"):
            return "equipment" in groups
        if g=="greenhouse" and name.startswith(("Outpost2/FARM-","Outpost2/agri/")):
            return "equipment" in groups
        return g in groups
    metadata={key_state:json.dumps(snapshot(),ensure_ascii=False)}
    if "equipment" in groups:
        metadata[key_flow]=json.dumps(state["overlay"])
    assembly["publish"](doc,actual,parts=replace,metadata=metadata)
    if "equipment" in groups:
        try:
            overlay()
        except Exception as exc:
            log("模型与放样已更新，管线投影需重新开启 "+str(exc))


@operation
def refresh_enrichment():
    rebuild("terrain","legs","equipment")
    return "道路、管线和放样同步完成"


@operation
def set_garden_installed(enable=True):
    if bool(enable)==config.GARDEN_INSTALLED:
        return "花园状态保持不变"
    config.set_garden(enable)
    rebuild("core","corridors","legs")
    return ("已安装花园" if enable else "北口已封闭")+f"，放样 {len(assembly['rows'])} 点"


@operation
def set_airlock(mode="参观"):
    if mode not in ("参观","密闭","内门","外门"):
        raise ValueError("南气闸支持外门、密闭、内门及参观")
    if (mode,config.AIRLOCK) in (("外门","内门"),("内门","外门")):
        raise ValueError("切换前请先密闭双门")
    config.AIRLOCK=mode
    batches.clear()
    build("core",engine["core"].build_core_modules)
    for k in list(batches):
        if not k[1].startswith("door-"):
            del batches[k]
    engine["publish"](doc,["core"],parts=lambda g,n:n.startswith("Outpost2/door-"))
    return "南气闸 · "+mode


@operation
def set_solar(mode):
    """仅替换两塔的材质网格。相邻状态逐步切换，基础和放样坐标保持不变。"""
    modes=config.PV_MODES
    if mode not in modes:
        raise ValueError("光伏塔支持展开、收盘、停放")
    old=modes.index(config.PV_MODE)
    target=modes.index(mode)
    if old==target:
        return "光伏塔已处于"+mode+"状态"
    if abs(old-target)>1:
        raise ValueError("请先收盘再缩臂" if target==2 else "请先伸臂再开盘")
    model=assembly["enrichment"]
    ground=model.Ground(find("terrain","terrain","soil").Geometry)
    state.setdefault("equipment_error",0.)
    state.setdefault("fallback",0)
    config.PV_MODE=mode
    batches.clear()
    def towers():
        for key in config.PV_KEYS:
            s=config.ENRICHMENT[key]
            model.tower(ground,ground.hit(s["center"]),s,lambda mat:engine["batch"](key,mat))
    build("equipment",towers)
    layer=doc.Layers[lm.index(layers["equipment"])]
    objects={obj.Name:obj for obj in lm.objects(layers["equipment"])}
    changes=[]
    for (_,key,mat),buf in batches.items():
        obj=objects.get(f"Outpost2/{key}/{mat}")
        if not obj or obj.IsLocked or obj.IsReference or layer.IsLocked or not layer.IsVisible:
            raise ValueError("光伏塔不可写入，请检查版本及图层状态")
        if mat!="concrete":
            changes.append((obj.Id,obj.Geometry.DuplicateMesh(),buf.mesh))
    applied=[]
    try:
        for oid,previous,new in changes:
            if not doc.Objects.Replace(oid,new):
                raise RuntimeError("光伏塔网格替换失败")
            applied.append((oid,previous))
    except Exception:
        for oid,previous in reversed(applied):
            if not doc.Objects.Replace(oid,previous):
                raise RuntimeError("光伏塔恢复失败，请重置")
        raise
    return {(0,1):"圆盘已径向收拢",(1,2):"双臂已缩回塔身",
            (2,1):"双臂已伸出，圆盘保持收拢",(1,0):"四盘已展开"}[old,target]


@operation
def toggle_utility_highlight(system=None,enable=True):
    kind=system if enable else None
    if kind is not None and kind not in config.COLORS:
        raise ValueError("可用 power / water / nutrient / None")
    config.HIGHLIGHT=kind
    paint({"equipment":tuple(config.COLORS)})
    overlay()
    return {None:"恢复灰管与色环","power":"电力","water":"供水与回水","nutrient":"营养液与回液"}[kind]


@operation
def switch_scene(scene="polar"):
    if scene not in config.SCENES:
        raise ValueError("场景支持 mars / polar")
    config.ACTIVE_SCENE = scene
    earth()
    lighting()
    return config.SCENES[scene][0]+"，更新地表、岩石及环境光"


@operation
def add_wing_module(direction="north"):
    aliases = dict(zip(("north","northeast","east","southeast","south","southwest","west","northwest"),
                       ("N","NE","E","SE","S","SW","W","NW")))
    key = aliases.get(direction.lower(),direction.upper())
    if key=="N":
        raise ValueError("北口预留给地球记忆花园，请使用 set_garden_installed(True)")
    if key in config.EXTRA_WINGS:
        return key+" 已扩建"
    name = config.add_wing(key)
    rebuild("core","corridors","legs")
    return f"{name} {config.CABINS[name][0]}，新增连廊，支腿共 {len(engine['leg_survey_data'])} 根"


@operation
def set_terrain_slope(amp=2.2):
    amp = float(amp)
    if not math.isfinite(amp) or amp<0:
        raise ValueError("振幅须为非负有限值")
    config.TERRAIN_AMP = amp
    rebuild("terrain","legs","equipment")
    return f"振幅 {amp:g} m，支腿和外设重新贴地，放样 {len(assembly['rows'])} 点"


@operation
def move_equipment(eq_id="EQ-WIND-01",new_x=-14.0,new_y=30.0):
    if eq_id not in config.EQUIPMENT:
        raise ValueError("未知外设 "+str(eq_id))
    old,r = config.EQUIPMENT[eq_id]
    p = float(new_x),float(new_y),old[2]
    limit = config.TERRAIN_SIZE/2-r
    if any(not math.isfinite(p[i]) or abs(p[i]-config.ORIGIN[i])>limit for i in (0,1)):
        raise ValueError(f"中心距地形边缘至少 {r} m")
    extras = {key:(s["center"],s["radius"]) for key,s in config.ENRICHMENT.items()}
    for key,(q,radius) in {**config.CABINS,**config.EQUIPMENT,**extras}.items():
        if key!=eq_id and config.distance(p,q)<r+radius:
            raise ValueError(f"与 {key} 冲突，中心距至少 {r+radius:.2f} m")
    if config.distance(p)<config.CORE_LIMIT+r:
        raise ValueError(f"距原点至少 {config.CORE_LIMIT+r:g} m")
    for key,(q,size) in config.NEW_SITES.items():
        if math.hypot(*(max(0,abs(q[i]-p[i])-size[i]/2) for i in (0,1)))<r:
            raise ValueError("与 "+key+" 冲突")
    config.EQUIPMENT[eq_id] = (p,r)
    config.update_routes()
    errors = config.validate(wind_center_only=True)[2]
    if errors:
        raise ValueError(f"{errors}，风机中心应在 +Y 和 R={config.WIND_BAND} m 内")
    warning = ""
    if eq_id.startswith("EQ-WIND"):
        low,high = config.WIND_BAND
        excess = max(low+r-config.distance(p),config.distance(p)+r-high)
        if excess>0:
            warning = f"，占位圆越界 {excess:.3f} m，整圆安全中心半径 {low+r}～{high-r} m"
    rebuild("terrain","equipment")
    return f"{eq_id} {assembly['eq_coords'][eq_id]}{warning}"


@operation
def toggle_night_warm_lights(enable=True):
    mode="night" if enable else "day"
    with _switch_armor(weather_armor[mode],optional=True):
        config.NIGHT_WARM_MODE = bool(enable)
        windows()
        lighting(mode)
    return "暖色舷窗及水培灯带，夜间环境光" if enable else "恢复白昼照明"


@operation
def reset_default():
    restore(defaults)
    with _switch_armor("open",optional=True):
        rebuild("terrain","core","greenhouse","legs","corridors","equipment")
        lighting("day")
    assembly["camera"](doc)
    return f"默认火星白昼，放样 {len(assembly['rows'])} 点"
