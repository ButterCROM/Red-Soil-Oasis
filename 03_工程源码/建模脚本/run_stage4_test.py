"""Rhino 9 MCP 压测。每个操作完成后独立核验未涉及图层和放样表。"""
import csv
import runpy
from pathlib import Path
import Rhino as R
import scriptcontext as sc

root = Path(__file__).resolve().parent
doc = globals().get("__rhino_doc__",sc.doc)
ops = runpy.run_path(str(root/"live_ops.py"),init_globals={"__rhino_doc__":doc})
config, lm, log = ops["config"],ops["lm"],ops["log"]
layers = dict(ops["layers"],survey=config.PREVIEW_LAYER)
report = root/"survey_report.csv"
results = []


def capture():
    return {group:sorted((str(obj.Id),obj.Geometry.DataCRC(0)) for obj in lm.objects(layer))
            for group,layer in layers.items()}


def verify_material(group,part,key):
    obj = ops["find"](group,part,key)
    mat = obj.GetMaterial(True)
    color,_,_,emission = ops["engine"]["material_values"](key)
    assert (mat.DiffuseColor.R,mat.DiffuseColor.G,mat.DiffuseColor.B)==color
    assert (mat.EmissionColor.R,mat.EmissionColor.G,mat.EmissionColor.B)==emission


def verify(name,before,groups):
    after = capture()
    for group,layer in layers.items():
        assert after[group],layer
        if group not in groups:
            assert before[group]==after[group],("越层重建",layer)
        objs = lm.objects(layer)
        assert all(obj.Geometry.IsValid for obj in objs),layer
        assert len({obj.Name for obj in objs})==len(objs) or group=="survey",layer
    with report.open(encoding="utf-8-sig",newline="") as stream:
        rows = list(csv.DictReader(stream))
    by_id = {r["编号"]:r for r in rows}
    assert len(rows)==len(by_id)==50+7*(int(config.GARDEN_INSTALLED)+len(config.EXTRA_WINGS))
    for key,(p,_) in {**config.CABINS,**config.EQUIPMENT}.items():
        row = by_id[key]
        assert abs(float(row["X(m)"])-p[0])<1e-6 and abs(float(row["Y(m)"])-p[1])<1e-6
    if "legs" in groups:
        assert ops["state"]["error"]<=config.STAGE_TOL and not ops["state"]["fallback"]
    if "equipment" in groups:
        assert ops["state"]["equipment_error"]<=config.STAGE_TOL
        for key,p in ops["assembly"]["eq_coords"].items():
            assert abs(float(by_id[key]["Z(m)"])-p[2])<1e-6
    if name=="add_wing_module":
        assert config.EXTRA_WINGS==["NW"] and len(config.CORRIDORS)==5
    if name=="set_terrain_slope":
        assert config.TERRAIN_AMP==2.0
    if name=="move_equipment":
        assert config.EQUIPMENT["EQ-WIND-01"][0][:2]==(-14.,30.)
    if name=="switch_scene":
        assert config.ACTIVE_SCENE=="polar"
    if name=="toggle_night_warm_lights":
        assert config.NIGHT_WARM_MODE and not doc.Lights.Skylight.Enabled
    if name=="reset_default":
        assert ops["snapshot"]()==ops["defaults"]
        assert not any("WING-03" in (o.Name or "") for o in doc.Objects)
        for group in ("terrain","core","legs","greenhouse","corridors","equipment"):
            for obj in lm.objects(layers[group]):
                mesh = obj.Geometry
                if mesh.IsClosed:
                    assert mesh.SolidOrientation()!=-1,obj.Name
                if obj.Name=="Outpost2/terrain/soil":
                    assert all(n.Z>0 for n in mesh.FaceNormals)
                if obj.Name=="Outpost2/EQ-DRONE/grp":
                    assert mesh.FaceNormals[10].Z>0, obj.Name
    verify_material("terrain","terrain","soil")
    verify_material("core","portholes","port")
    verify_material("greenhouse","lights","lamp")
    verify_material("equipment","EQ-ROVER","rover_glass")


def bench(name,args,groups):
    before = capture()
    data = ops[name](*args)
    results.append(data)
    try:
        assert data["ok"],data["summary"]
        verify(name,before,groups)
    except Exception:
        data["ok"] = False
        raise


try:
    bench("switch_scene",("polar",),())
    bench("add_wing_module",("northwest",),("core","corridors","legs","survey"))
    bench("set_terrain_slope",(2.0,),("terrain","core","greenhouse","legs","equipment","survey"))
    bench("move_equipment",("EQ-WIND-01",-14.,30.),("terrain","core","greenhouse","equipment","survey"))
    bench("toggle_night_warm_lights",(True,),())
finally:
    try:
        bench("reset_default",(),tuple(layers))
    finally:
        log("操作  |  秒  |  ≤3.0s  |  状态")
        for item in results:
            fast = item["seconds"]<=config.TIME_LIMIT
            ok = item["ok"] and fast
            log(f"{item['name']} | {item['seconds']:.6f} | {fast} | {'PASS' if ok else 'FAIL'}")
