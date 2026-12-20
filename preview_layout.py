"""Rhino 9 MCP 入口。通过 runpy.run_path 注入 __rhino_doc__。"""
import runpy
from pathlib import Path
from types import SimpleNamespace
from time import perf_counter
import Rhino as R
import Rhino.Geometry as G
import Rhino.DocObjects as D
from System import Guid

start = perf_counter()


def module(name):
    # 每次读取项目源文件，避免 Rhino 长驻进程复用旧参数。
    return SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name(name + ".py"))))


c = module("config")
lm = module("layer_manager")
P = G.Point3d


def geometry():
    x, y, z = c.ORIGIN
    half = c.TERRAIN_SIZE / 2
    n = round(c.TERRAIN_SIZE / c.GRID_STEP)
    for i in range(n + 1):
        t = i * c.GRID_STEP - half
        yield f"GridX{i}", G.LineCurve(P(x+t, y-half, z), P(x+t, y+half, z))
        yield f"GridY{i}", G.LineCurve(P(x-half, y+t, z), P(x+half, y+t, z))
    for radius in (c.CORE_LIMIT, *c.WIND_BAND):
        yield f"R{radius:g}", G.ArcCurve(G.Circle(P(x, y, z), radius))
    for key, (p, radius) in {**c.CABINS, **c.EQUIPMENT}.items():
        a, b, h = p
        yield key, G.ArcCurve(G.Circle(P(a, b, z), radius))
        if key == "EQ-ROVER":
            w, d = c.ROVER_SIZE
            rect = G.Rectangle3d(G.Plane.WorldXY, P(a-w/2, b-d/2, z), P(a+w/2, b+d/2, z))
            yield key + "-bay", rect.ToNurbsCurve()
        yield key + "-dot", G.TextDot(f"[{key}: {a}, {b}, {h}]", P(*p))


def preview(doc):
    lm.bind(doc, c)
    settings = D.ObjectEnumeratorSettings()
    settings.NormalObjects = settings.HiddenObjects = settings.LockedObjects = True
    settings.DeletedObjects = False

    def live():
        return {o.Id: o.Attributes.LayerIndex for o in doc.Objects.GetObjectList(settings)}
    pairs, gap, errors = c.validate()
    result = "PASS" if not errors else "CONFLICT " + ", ".join(errors)
    msg = f"{result} pairs={pairs} min={gap:.6f} m"
    print(msg)
    R.RhinoApp.WriteLine(msg)
    if errors:
        return
    shapes = list(geometry())
    if not all(g.IsValid for _, g in shapes):
        raise ValueError("无效占位几何")
    views = doc.Views
    top = next(v for v in views if v.MainViewport.Name == "Top")
    original = views.RedrawEnabled
    previous = doc.Layers.CurrentLayerIndex
    views.RedrawEnabled = False
    try:
        if doc.ModelUnitSystem != R.UnitSystem.Meters:
            if live():
                raise RuntimeError("非空文档单位不是米")
            doc.AdjustModelUnitSystem(R.UnitSystem.Meters, False)
            if doc.ModelUnitSystem != R.UnitSystem.Meters:
                raise RuntimeError("米制设置失败")
        lm.init_layers()
        pattern = "Outpost-Dash-" + "-".join(map(str, c.DASH_PATTERN))
        dash = doc.Linetypes.FindName(pattern)
        if dash is None or dash.Index < 0:
            dash = D.Linetype()
            dash.Name = pattern
            for i, length in enumerate(c.DASH_PATTERN):
                dash.AppendSegment(length, i % 2 == 0)
            idx = doc.Linetypes.Add(dash)
        else:
            idx = dash.Index
        if idx < 0:
            raise RuntimeError("虚线创建失败")
        layer = c.PREVIEW_LAYER
        with lm.LayerContext(layer) as target:
            before = {k: v for k, v in live().items() if v != target}
            removed = lm.clear_layer(layer)
            for name, shape in shapes:
                attr = D.ObjectAttributes()
                attr.Name, attr.LayerIndex = name, target
                if name == f"R{c.CORE_LIMIT:g}":
                    attr.LinetypeSource = D.ObjectLinetypeSource.LinetypeFromObject
                    attr.LinetypeIndex = idx
                oid = doc.Objects.Add(shape, attr)
                if oid == Guid.Empty:
                    raise RuntimeError(name)
        actual = lm.objects(layer)
        after = live()
        assert before == {k: v for k, v in after.items() if v != target}
        assert len(after) == len(before) + len(shapes)
        assert sorted(o.Name for o in actual) == sorted(name for name, _ in shapes)
        assert previous == doc.Layers.CurrentLayerIndex
        views.ActiveView = top
        box = G.BoundingBox([pt for _, g in shapes for pt in g.GetBoundingBox(True).GetCorners()])
        box.Inflate(c.GRID_STEP / 2)
        top.MainViewport.ZoomBoundingBox(box)
    finally:
        views.RedrawEnabled = original
        if original:
            views.Redraw()
    print(f"removed={removed} preview={len(actual)} total={len(after)} layers={doc.Layers.Count} "
          f"units={doc.ModelUnitSystem} elapsed={perf_counter()-start:.6f}s")


if "__rhino_doc__" in globals():
    preview(__rhino_doc__)
