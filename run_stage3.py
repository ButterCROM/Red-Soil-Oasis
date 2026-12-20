"""Rhino 9 MCP 入口。DRY_RUN=True 时只在内存中构建和验证。"""
from time import perf_counter
started = perf_counter()

import csv
import io
import runpy
from contextlib import nullcontext, redirect_stdout
from pathlib import Path
from tempfile import NamedTemporaryFile

import Rhino as R
import Rhino.Geometry as G
import Rhino.DocObjects as D
from System import Guid

root = Path(__file__).resolve().parent
dry = globals().get("DRY_RUN", False)
with redirect_stdout(io.StringIO()):
    previous = runpy.run_path(str(root/"run_stage2.py"), init_globals={
        "DRY_RUN": True, "LIBRARY_ONLY": globals().get("LIBRARY_ONLY",False)})
# runpy 返回浅拷贝；函数仍绑定自己的全局命名空间。
stage = previous["build"].__globals__
config = stage["c"]
state = stage["state"]
bindings = dict(stage["shared"])
equipment = stage["load"]("mod_equipment", terrain=stage["terrain"], **bindings)
survey = stage["load"]("mod_survey", **bindings)
enrichment = stage["load"]("mod_enrichment", sample=equipment.sample_ground,
                           basis=stage["basis"],refresh=lambda: refresh_enrichment(), **bindings)


extras = dict(bindings,sample=equipment.sample_ground)
entrance=stage["load"]("mod_entrance",**extras)
agriculture=stage["load"]("mod_agriculture",**extras)
utilities=stage["load"]("mod_utilities",**extras)


def build_landscape():
    state.setdefault("equipment_error",0.)
    stage["build"]("terrain",enrichment.build_paths_and_craters,stage["terrain_mesh"])


def build_equipment():
    global eq_coords
    eq_coords = stage["build"]("equipment",equipment.build_equipment,stage["terrain_mesh"])
    state["equipment_top"] = {
        key: max(buf.mesh.GetBoundingBox(True).Max.Z
                 for (group,part,_),buf in stage["batches"].items()
                 if group == "equipment" and part == key)
        for key in eq_coords
    }
    if set(eq_coords) != set(config.EQUIPMENT) or state["fallback"] or state["equipment_error"] > config.STAGE_TOL:
        raise ValueError(("外设贴地校验未通过",state["fallback"],state["equipment_error"],state.get("equipment_misses")))
    build_extra_equipment()
    mesh=stage["terrain_mesh"]
    def add_sites():
        extra=agriculture.build_agriculture(mesh)
        return extra
    eq_coords.update(stage["build"]("greenhouse",add_sites))
    stage["build"]("core",entrance.build_entrance,mesh)
    def network():
        for key in ("EQ-STORAGE","EQ-TREATMENT"):
            eq_coords[key]=agriculture.build_station(mesh,key)
        utilities.build_utilities(mesh)
    stage["build"]("equipment",network)
    for key in config.NEW_SITES:
        state["equipment_top"][key]=max(buf.mesh.GetBoundingBox(True).Max.Z
            for (_,part,_),buf in stage["batches"].items() if part==key)
    if state["fallback"] or state["equipment_error"]>config.STAGE_TOL:
        raise ValueError("新增设备贴地超差")


def build_extra_equipment():
    global eq_coords
    start = perf_counter()

    extra = stage["build"]("equipment",enrichment.build_solar_and_extra_buildings,stage["terrain_mesh"])
    state["equipment_top"].update({
        key: max(buf.mesh.GetBoundingBox(True).Max.Z
                 for (group,part,_),buf in stage["batches"].items()
                 if group=="equipment" and part==key)
        for key in extra
    })
    eq_coords.update(extra)

    if state["fallback"] or state["equipment_error"]>config.STAGE_TOL:
        raise ValueError("新增构筑物的地形采样失败")


def build_survey():
    global core_coords, leg_survey_data, objects, rows
    t = perf_counter()
    core_coords = {**stage["centers"], config.GH_ID: config.CABINS[config.GH_ID][0]}
    leg_survey_data = stage["leg_survey_data"]
    objects, rows = survey.build_survey_coords(core_coords,leg_survey_data,eq_coords)
    if set(eq_coords)!=set(config.EQUIPMENT)|set(config.ENRICHMENT)|set(config.NEW_SITES):
        raise ValueError("外设放样编号不完整")
    assert len(rows) == 1+len(core_coords)+len(eq_coords)+len(leg_survey_data)
    assert all(g.IsValid for _,g in objects)
    stage["times"]["survey"] = perf_counter()-t


if not globals().get("LIBRARY_ONLY",False):

    build_landscape()

    build_equipment()
    build_survey()

config.STAGE_LAYERS = {**config.STAGE_LAYERS, "equipment":config.EQUIPMENT_LAYER}
report = root/"survey_report.csv"


def write_survey(doc):
    lm = stage["lm"]
    index = lm.index(config.PREVIEW_LAYER)
    context = lm.LayerContext(config.PREVIEW_LAYER) if doc.Layers[index].IsVisible else nullcontext(index)
    with context:
        lm.clear_layer(config.PREVIEW_LAYER)
        ids = set()
        for name,geom in objects:
            attr = D.ObjectAttributes()
            attr.Name = name
            attr.LayerIndex = index
            oid = doc.Objects.Add(geom,attr)
            if oid == Guid.Empty:
                raise RuntimeError("施工坐标写入失败 "+name)
            ids.add(oid)
    if ids != {obj.Id for obj in lm.objects(config.PREVIEW_LAYER)}:
        raise RuntimeError("施工坐标对象数量不符")


def publish(doc,groups=None,parts=None,metadata=None):
    lm = stage["lm"]
    lm.bind(doc,config)
    lm.init_layers()
    targets = list(config.LAYERS) if groups is None else [
        *(config.STAGE_LAYERS[g] for g in groups),config.PREVIEW_LAYER]
    for name in targets:
        layer = doc.Layers[lm.index(name)]
        if (layer.IsLocked or (not layer.IsVisible and name!=config.PREVIEW_LAYER)
                or any(o.IsReference or o.IsLocked for o in lm.objects(name))):
            raise RuntimeError("图层不可写入 "+name)
    from System.IO import File,FileMode,FileAccess,FileShare
    if report.exists():
        File.Open(str(report),FileMode.Open,FileAccess.ReadWrite,FileShare.Read).Dispose()
    # 未知对象不可随脚本一起清理。
    for obj in lm.objects(config.PREVIEW_LAYER):
        if not (obj.Name or "").startswith(("LEG-","WING-","CORE-","GH-","GARDEN-","FARM-","EQ-","SUB-","ORIGIN","原点测量标志","+X ","+Y ")):
            raise ValueError("施工层存在手工对象，请先移至安全图层")
    previous_values={k:doc.Strings.GetValue(k) for k in (metadata or {})}
    original={name:{o.Id:o for o in lm.objects(name)} for name in targets}
    redraw = doc.Views.RedrawEnabled
    temp = None
    try:
        with NamedTemporaryFile(dir=root,suffix=".csv.tmp",mode="w",encoding="utf-8-sig",
                                newline="",delete=False) as handle:
            temp = Path(handle.name)
            writer = csv.writer(handle)
            writer.writerow(("编号","类型","X(m)","Y(m)","Z(m)","伸缩量ΔH(m)"))
            writer.writerows(rows)
        doc.Views.RedrawEnabled = False
        counts,_,materials = stage["publish"](doc,groups,parts=parts)
        write_survey(doc)
        if groups is None:
            overview(doc)
        for key,value in (metadata or {}).items():
            doc.Strings.SetString(key,value)
            if doc.Strings.GetValue(key)!=value:
                raise RuntimeError("文档状态写入失败 "+key)
        temp.replace(report)
    except Exception:
        for key,value in previous_values.items():
            if value is None:
                doc.Strings.Delete(key)
            else:
                doc.Strings.SetString(key,value)
        # 删除这轮新增的对象，再按原 ID 恢复上一代。失败时不替换 CSV。
        for name,old in original.items():
            live={o.Id:o for o in lm.objects(name)}
            for oid in live.keys()-old.keys():
                doc.Objects.Delete(oid,True)
            for oid in old.keys()-live.keys():
                if not doc.Objects.Undelete(old[oid]):
                    raise RuntimeError("无法恢复对象 "+str(oid))
        raise
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
        doc.Views.RedrawEnabled = redraw
        if redraw:
            doc.Views.Redraw()
    return counts, len(lm.objects(config.PREVIEW_LAYER)), materials


def camera(doc,i=0,save=False):
    view=next(v for v in doc.Views if v.MainViewport.IsPerspectiveProjection)
    doc.Views.ActiveView=view
    vp=view.MainViewport
    mode=R.Display.DisplayModeDescription
    if vp.DisplayMode.Id!=mode.RenderedId:
        vp.DisplayMode=mode.GetDisplayMode(mode.RenderedId)
    vp.ConstructionPlaneGridVisible=False
    vp.ConstructionPlaneAxesVisible=False
    vp.WorldAxesVisible=False
    name,eye,target,lens=config.VIEWS[i]
    vp.SetCameraLocations(G.Point3d(*target),G.Point3d(*eye))
    vp.CameraUp=G.Vector3d.ZAxis
    vp.Camera35mmLensLength=lens
    vp.Name=name
    if save and doc.NamedViews.Add(name,vp.Id)<0:
        raise RuntimeError("无法创建视图 "+name)


def overview(doc):
    for i in reversed(range(len(config.VIEWS))):
        camera(doc,i,True)


def refresh_enrichment():
    import scriptcontext as sc
    doc = globals().get("__rhino_doc__", sc.doc)
    ops = runpy.run_path(str(root/"live_ops.py"),init_globals={"__rhino_doc__":doc})
    return ops["refresh_enrichment"]()


if not globals().get("LIBRARY_ONLY",False):
    written=None
    if not dry:
        import json
        import scriptcontext as sc
        doc=globals().get("__rhino_doc__",sc.doc)
        live=runpy.run_path(str(root/"live_ops.py"),init_globals={"__rhino_doc__":doc})
        written=publish(doc,metadata={"Oasis.State.v1":json.dumps(live["defaults"],ensure_ascii=False),
                                      "Oasis.Flow.v1":json.dumps(state["overlay"])})
        live["sync"]()
        live["overlay"]()
        live["lighting"]()
        callback=sc.sticky.get(live["session"]+("refresh",))
        if callback:
            callback()
        doc.Views.Redraw()
    elapsed = perf_counter()-started
    times = stage["times"]
    message = (f"modules={times} overhead={elapsed-sum(times.values()):.6f}s total={elapsed:.6f}s "
               f"{'PASS' if elapsed<=config.TIME_LIMIT else 'OVER TIME'}\n"
               f"equipment_z={ {key:round(p[2],6) for key,p in eq_coords.items()} } "
               f"terrain_error={state['equipment_error']:.9g}m fallback={state['fallback']} "
               f"edge_retries={state.get('equipment_edge_retries',0)}\n"
               f"survey_points={len(rows)} csv={report} layers={written}")
    print(message)
    if not dry:
        R.RhinoApp.WriteLine(message)
