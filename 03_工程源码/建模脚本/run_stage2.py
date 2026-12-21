"""Rhino 9 MCP: runpy.run_path(path, init_globals={'__rhino_doc__': doc}).
可选 DRY_RUN=True 仅做内存构建，VARIANT=True 额外切换测试配置。
"""
from time import perf_counter
start = perf_counter()
import math as m
from pathlib import Path
from types import ModuleType
import Rhino as R
import Rhino.Geometry as G
import Rhino.DocObjects as D
from System import Guid
from System.Drawing import Color

X, Y, Z = (1., 0., 0.), (0., 1., 0.), (0., 0., 1.)


def load(name, **bindings):
    path = Path(__file__).with_name(name + ".py")
    mod = ModuleType(name)
    mod.__dict__.update(bindings, __file__=str(path))
    exec(compile(path.read_bytes(), str(path), "exec"), mod.__dict__)
    return mod


def add(p, v, t=1.):
    return p[0]+t*v[0], p[1]+t*v[1], p[2]+t*v[2]


def sub(p, q):
    return add(p, q, -1)


def mul(p, t):
    return p[0]*t, p[1]*t, p[2]*t


def dot(p, q):
    return p[0]*q[0]+p[1]*q[1]+p[2]*q[2]


def cross(p, q):
    a,b,d = p
    x,y,z = q
    return b*z-d*y, d*x-a*z, a*y-b*x


def unit(p):
    return mul(p, 1/m.hypot(*p))


def radial(a):
    return m.cos(a), m.sin(a), 0.


def ring(p, r, n, u=X, v=Y, angle=0.):
    return [add(add(p, u, r*m.cos(a)), v, r*m.sin(a))
            for a in (angle + m.tau*i/n for i in range(n))]


def basis(axis):
    w = unit(axis)
    u = unit(cross(Z if abs(w[2]) < 0.95 else X, w))
    return u, cross(w, u)


class Batch:
    """按图层、部件及材质聚合，索引在 Python 端构造。"""
    def __init__(self):
        self.vertices, self.faces = [], []
        self.mesh = None

    def poly(self, pts):
        k = len(self.vertices)
        self.vertices.extend(pts)
        for i in range(1, len(pts)-1):
            self.faces.append((k, k+i, k+i+1))

    def loft(self, rows, caps=False, loop=False):
        n = len(rows[0])
        k = len(self.vertices)
        for row in rows:
            assert len(row) == n
            self.vertices.extend(row)
        for j in range(len(rows)-1+int(loop)):
            a, b = k+j*n, k+((j+1)%len(rows))*n
            for i in range(n):
                h = (i+1)%n
                self.faces.append((a+i, a+h, b+h, b+i))
        if caps:
            last = k+(len(rows)-1)*n
            for i in range(1,n-1):
                self.faces.extend(((k,k+i+1,k+i), (last,last+i,last+i+1)))

    def tube(self, a, b, r, n=10, bore=None):
        u,v = basis(sub(b,a))
        rows = [ring(p,r,n,u,v) for p in (a,b)]
        if bore:
            rows.extend(ring(p,bore,n,u,v) for p in (b,a))
        self.loft(rows, caps=not bore, loop=bool(bore))

    def box(self, center, size, u=X, v=Y, w=Z):
        x,y,z = mul(size, 0.5)
        self.loft([[add(add(add(center,u,i*x),v,j*y),w,h)
                    for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))] for h in (-z,z)], True)

    def finish(self):
        if self.mesh is None:
            mesh = G.Mesh()
            mesh.Vertices.Capacity = len(self.vertices)
            mesh.Faces.Capacity = len(self.faces)
            push = mesh.Vertices.Add
            for p in self.vertices:
                push(*p)
            face = mesh.Faces.AddFace
            for f in self.faces:
                face(*f)
            mesh.FaceNormals.ComputeFaceNormals()
            mesh.Normals.ComputeNormals()
            if current != "terrain":
                mesh.Unweld(m.radians(38),True)
                mesh.Normals.ComputeNormals()
            if not mesh.IsValid:
                raise ValueError(mesh.IsValidWithLog())
            self.mesh = mesh
        return self.mesh


def batch(part, mat):
    key = (current, part, mat)
    if key not in batches:
        batches[key] = Batch()
    return batches[key]


def apothem(key):
    if key == c.GH_ID:
        return c.CABINS[key][1]
    n = c.MODULE_SPEC["sides"][int(key != c.CORE_ID)]
    return c.SIDE_LEN / (2*m.tan(m.pi/n))


def ports(a,b,upper=False):
    p,q = c.CABINS[a][0], c.CABINS[b][0]
    axis = unit((q[0]-p[0],q[1]-p[1],0.))
    h = c.DECK_Z+c.CORRIDOR_SPEC["height"]+c.STOREY*int(upper or b==c.GH_ID)
    return add((*p[:2],h),axis,apothem(a)), add((*q[:2],h),axis,-apothem(b)), axis


def routes():
    for a,b in c.CORRIDORS:
        yield a,b,b,ports(a,b)
        if b=="WING-01":
            yield a,b,b+":2",ports(a,b,True)


def profile(center,side,r):
    # 直边保持等长，同心圆角保证法兰厚度恒定。
    w = c.CORRIDOR_SPEC["inner"]-c.CORRIDOR_SPEC["corner"]
    return [add(add(center,side,sx*w+(r-w)*m.cos(t)),Z,sy*w+(r-w)*m.sin(t))
            for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1)))
            for t in ((i+j/6)*m.pi/2 for j in range(7))]


def mounts(key, p, radius, theta, count):
    result = []
    for i in range(count):
        d = radial(theta + (i+0.5)*m.tau/count)
        result.append((key, add(p,d,radius), d))
    return result


c = load("config")
lm = load("layer_manager")
dry = globals().get("DRY_RUN", False)
variant = globals().get("VARIANT", False)
if variant:
    assert dry
    c.TERRAIN_AMP *= 1.25
    c.ACTIVE_SCENE, c.NIGHT_WARM_MODE = "polar", True
    c.set_garden(False)
    c.add_wing("NW")
# 支持直接在配置里填写 EXTRA_WINGS，也支持脚本调用 add_wing。
requested = list(c.EXTRA_WINGS)
registered = sum(k.startswith("WING-") for k in c.CABINS)-2
if registered < len(requested):
    del c.EXTRA_WINGS[registered:]
    for direction in requested[registered:]:
        c.add_wing(direction)
if c.validate()[2]:
    raise ValueError(c.validate()[2])

state = {"fallback": 0}
batches, times = {}, {}
shared = {k: globals()[k] for k in (
    "c","state","X","Y","Z","m","add","sub","mul","dot","unit","cross",
    "radial","ring","profile","batch","mounts","ports","apothem")}
terrain = load("mod_terrain",**shared)
garden = load("mod_garden",**shared)
habitat = load("mod_habitat",**shared)
core = load("mod_core_modules",garden=garden,habitat=habitat,**shared)
gh = load("mod_greenhouse",**shared)
corridors = load("mod_corridors",routes=routes,**shared)
legs = load("mod_legs",terrain=terrain,**shared)


def build(name,fn,*args):
    global current
    current = name
    t = perf_counter()
    result = fn(*args)
    for (group,part,mat),buf in batches.items():
        if group == name:
            try:
                buf.finish()
            except Exception as exc:
                raise RuntimeError((group,part,mat,str(exc))) from exc
    times[name] = times.get(name,0.)+perf_counter()-t
    return result


def material_values(mat):
    rgb,trans,gloss = c.MATERIALS[mat]
    if mat in c.COLORS and mat==c.HIGHLIGHT:
        rgb=c.COLORS[mat]
    elif mat == "soil":
        rgb = c.SCENES[c.ACTIVE_SCENE][1]
    elif mat in ("rock","rim","scree") and c.ACTIVE_SCENE == "polar":
        rgb = c.POLAR_ROCK
    emission = c.LIGHTING[c.NIGHT_WARM_MODE]["emission"] if mat=="lamp" else (0,0,0)
    if c.NIGHT_WARM_MODE and mat in ("port","lamp"):
        rgb = c.WARM_GLASS
        emission = c.LIGHTING[True]["emission"]
    if mat==c.HIGHLIGHT:
        emission=rgb
    return rgb,trans,gloss,emission


def materials(doc,groups):
    # Rhino 的传统材质槽由单个对象占用。复用这些槽，按外观共享渲染材质。
    free, owned = {}, {}
    for group,layer in c.STAGE_LAYERS.items():
        for obj in lm.objects(layer):
            if (obj.Name or "").startswith("Outpost2/"):
                owned[(group,*obj.Name.split("/")[1:])] = obj.Attributes.MaterialIndex
    for item in doc.Materials:
        if (not item.IsDeleted and (item.Name or "").startswith("Outpost2.")
                and item.MaterialIndex not in owned.values()):
            free.setdefault(item.Name.split(".")[1], []).append(item.MaterialIndex)
    render = {r.Name:r for r in doc.RenderMaterials if r.Name.startswith("Outpost2.")}
    slots = {}
    for key in batches:
        group,part,mat = key
        if group not in groups:
            continue
        name = "Outpost2."+mat
        idx = owned.get(key,-1)
        if idx < 0 and free.get(mat):
            idx = free[mat].pop()
        slots[key] = material(doc,mat,name,idx,render)
    return slots


def material(doc,mat,name,idx,render):
    rgb,trans,gloss,emission = material_values(mat)
    item = D.Material()
    item.Name = name
    item.DiffuseColor = Color.FromArgb(*rgb)
    item.Transparency = trans
    item.Shine = gloss*D.Material.MaxShine
    item.EmissionColor = Color.FromArgb(*emission)
    style = name+"."+''.join("%02x"%i for i in (*rgb,*emission))
    if style not in render:
        r = R.Render.RenderMaterial.CreateBasicMaterial(item,doc)
        r.Name = style
        doc.RenderMaterials.Add(r)
        render[style] = r
    item.RenderMaterialInstanceId = render[style].Id
    if idx<0:
        idx = doc.Materials.Add(item)
    else:
        old = doc.Materials[idx]
        if (old.Name != name or old.RenderMaterialInstanceId != item.RenderMaterialInstanceId
                or old.DiffuseColor != item.DiffuseColor or old.EmissionColor != item.EmissionColor
                or abs(old.Transparency-trans)>1e-6 or abs(old.Shine-item.Shine)>1e-5):
            if not doc.Materials.Modify(item,idx,True):
                raise RuntimeError(name)
    if idx<0:
        raise RuntimeError(name)
    return idx


def protected(doc):
    return [(name,doc.Layers[lm.index(name)].IsVisible,
             sorted((str(o.Id),o.Name,o.Geometry.DataCRC(0),o.IsHidden) for o in lm.objects(name)))
            for name in c.LAYERS if name not in c.STAGE_LAYERS.values()]


def focus(doc):
    view = next(v for v in doc.Views if v.MainViewport.IsPerspectiveProjection)
    viewport = view.MainViewport
    doc.Views.ActiveView = view
    viewport.DisplayMode = R.Display.DisplayModeDescription.GetDisplayMode(
        R.Display.DisplayModeDescription.ShadedId)
    s = c.VIEW_SPEC
    target = c.CABINS[c.CORE_ID][0]
    camera = add(target,unit(s["direction"]),c.CORE_LIMIT*s["distance"])
    viewport.SetCameraLocations(G.Point3d(*target),G.Point3d(*camera))
    viewport.CameraUp = G.Vector3d.ZAxis
    viewport.Camera35mmLensLength = s["lens"]


def publish(doc,groups=None,parts=None):
    if doc.ModelUnitSystem != R.UnitSystem.Meters:
        raise RuntimeError("需要米制文档")
    lm.bind(doc,c)
    lm.init_layers()
    groups = tuple(c.STAGE_LAYERS) if groups is None else tuple(groups)
    before = protected(doc)
    active = doc.Layers.CurrentLayerIndex
    for group in groups:
        layer = c.STAGE_LAYERS[group]
        obj = doc.Layers[lm.index(layer)]
        if obj.IsLocked or not obj.IsVisible or any(o.IsReference or o.IsLocked for o in lm.objects(layer)):
            raise RuntimeError("不可写入 "+layer)
    enabled = doc.Views.RedrawEnabled
    counts = {}
    doc.Views.RedrawEnabled = False
    try:
        mats = materials(doc,groups)
        rendered = R.Display.DisplayModeDescription.GetDisplayMode(R.Display.DisplayModeDescription.RenderedId)
        for group in groups:
            layer = c.STAGE_LAYERS[group]
            ids = set()
            with lm.LayerContext(layer) as index:
                if parts is None and all((o.Name or "").startswith("Outpost2/") for o in lm.objects(layer)):
                    lm.clear_layer(layer)
                else:
                    for obj in lm.objects(layer):
                        if (obj.Name or "").startswith("Outpost2/") and (parts is None or parts(group,obj.Name or "")):
                            if not doc.Objects.Delete(obj.Id,True):
                                raise RuntimeError(obj.Name)
                        else:
                            ids.add(obj.Id)
                for (owner,part,mat),buf in batches.items():
                    if owner != group:
                        continue
                    attr = D.ObjectAttributes()
                    attr.LayerIndex = index
                    attr.Name = "Outpost2/"+part+"/"+mat
                    attr.MaterialSource = D.ObjectMaterialSource.MaterialFromObject
                    attr.MaterialIndex = mats[owner,part,mat]
                    if mat in ("glass","film","skylight","liquid","lamp","mist") or (mat=="port" and c.NIGHT_WARM_MODE):
                        attr.SetDisplayModeOverride(rendered)
                    attr.ColorSource = D.ObjectColorSource.ColorFromObject
                    attr.ObjectColor = Color.FromArgb(*material_values(mat)[0])
                    oid = doc.Objects.AddMesh(buf.mesh,attr)
                    if oid == Guid.Empty:
                        raise RuntimeError(attr.Name)
                    ids.add(oid)
            assert ids and ids == {o.Id for o in lm.objects(layer)}
            counts[layer] = len(ids)
        assert before == protected(doc) and active == doc.Layers.CurrentLayerIndex
        if not globals().get("LIBRARY_ONLY"):
            focus(doc)
    finally:
        doc.Views.RedrawEnabled = enabled
        if enabled:
            doc.Views.Redraw()
    return counts,len(before[-1][2]),sum(not item.IsDeleted for item in doc.Materials)


def verify_joints():
    """以成品网格复测法兰平面、波纹管端边和温室过渡接缝。"""
    s = c.CORRIDOR_SPEC
    def check(key,points):
        mesh = batches[key].mesh
        for p in points:
            pt = G.Point3d(*p)
            gap = pt.DistanceTo(mesh.ClosestPoint(pt))
            state["seam_error"]=max(state.get("seam_error",0.),gap)
            if gap > c.STAGE_TOL:
                raise ValueError(("接口超差", key, p))
    for a,b,route_id,(p,q,axis) in routes():
        side = cross(Z,axis)
        # 波纹管外壁必须位于两端密封圈之间，排除越过舱壁的中间截面。
        bellows = batches["corridors",route_id,"bellows"]
        stations = [dot(sub(v,p),axis) for v in bellows.vertices]
        inset = s["thickness"]-c.STAGE_TOL
        if min(stations)<inset or max(stations)>dot(sub(q,p),axis)-inset:
            raise ValueError(("波纹管越过接口",a,b))
        for key,wall,sign in ((a,p,1),(b,q,-1)):
            face = profile(wall,side,s["flange"])
            check(("corridors","flange","steel"),face)
            if key != c.GH_ID:
                check(("core",key,"grp"),face)
            edge = profile(add(wall,axis,sign*s["thickness"]),side,s["inner"])
            check(("corridors",route_id,"bellows"),edge)
            check(("corridors","seal","carbon"),edge)
        if b == c.GH_ID:
            rim = state["seam"]
            samples = rim+[mul(add(v,w),.5) for v,w in zip(rim,rim[1:]+rim[:1])]
            check(("greenhouse","ETFE","film"),samples)
            check(("corridors","transition","grp"),samples)
            check(("corridors","adapter","steel"),[add(v,axis,-dot(sub(v,q),axis)) for v in rim])


if not globals().get("LIBRARY_ONLY", False):
    terrain_mesh = build("terrain",terrain.build_terrain)
    leg_mounts,centers = build("core",core.build_core_modules)
    leg_mounts.extend(build("greenhouse",gh.build_greenhouse))
    build("corridors",corridors.build_corridors)
    leg_survey_data = build("legs",legs.build_hydraulic_legs,terrain_mesh,leg_mounts)
    lengths = [r["delta_h"] for r in leg_survey_data]
    nc,nw,ng = c.LEGS_SPEC["counts"]
    assert len(lengths)==nc+nw*(len(centers)-1)+ng
    assert not state["fallback"] and state["error"]<=c.STAGE_TOL
    assert len(state["spans"])==len(list(routes()))
    verify_joints()
    assert terrain_mesh.Vertices.Count==(c.TERRAIN_SPEC["cells"]+1)**2
    if variant:
        assert material_values("soil")[0]==c.SCENES["polar"][1]
        assert material_values("lamp")[3]==c.LIGHTING[True]["emission"]
        assert len(centers)==4 and len(state["spans"])==5
    status = "dry" if dry else publish(__rhino_doc__)
    total = perf_counter()-start
    summary = (f"{status} | {times} overhead={total-sum(times.values()):.6f} total={total:.6f} "
               f"{'PASS' if total<=c.TIME_LIMIT else 'OVER TIME'} | legs={len(lengths)} "
               f"fallback={state['misses']} min={min(lengths):.8f} max={max(lengths):.8f} "
               f"error={state['error']:.10g} spans={state['spans']} "
               f"rim={len(state['seam'])} clearance={state['clearance']}")
    print(summary)
    if not dry:
        R.RhinoApp.WriteLine(summary)
