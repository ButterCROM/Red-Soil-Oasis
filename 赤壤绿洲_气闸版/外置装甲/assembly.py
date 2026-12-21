"""Rhino 9, Python 3. Generate and validate in memory before adding to an audited document."""
import Rhino as R, Rhino.Geometry as G, scriptcontext as sc
from System import Guid
from System.Drawing import Color
from pathlib import Path
import json,runpy,time,math
from collections import defaultdict
d=__rhino_doc__
base=Path(__file__).parent
audit=json.loads((base/'audit.json').read_text(encoding='utf8'))
curves=audit['curves']
C=['装甲_穹顶花瓣','装甲_农业滑轨壳','装甲_连廊护甲','装甲_窗洞百叶与驱动件']
A='08_外置防护装甲'
cache=sc.sticky.setdefault(('Mars08',d.RuntimeSerialNumber),{})
swatch={'white':((232,231,219),.08,.31),'titan':((58,77,96),.74,.34),'dark':((24,36,54),.44,.42),'silver':((159,181,198),.68,.3),'chrome':((204,221,231),.97,.12),'orange':((246,101,26),.34,.29),'light':((255,113,20),.13,.21)}
def verify():
    assert str(d.ModelUnitSystem)=='Meters'
    for k,v in curves.items():
        o=d.Objects.FindId(Guid(v['id']))
        assert o and o.Geometry.DataCRC(0)==audit['original'][v['id']][2], k
def vol(v,f):
    # Signed tetrahedral volume about a local origin.
    a,b,c=v[0];vv=[(x-a,y-b,z-c) for x,y,z in v];s=0
    for face in f:
        x,y,z=vv[face[0]]
        for i in range(2,len(face)):
            l,m,n=vv[face[i-1]];p,q,r=vv[face[i]]
            s+=x*(m*r-n*q)+y*(n*p-l*r)+z*(l*q-m*p)
    return s
def generate(name):
    verify()
    start=time.perf_counter(); meshes={};parts=defaultdict(int)
    def emit(cat,mode,part,mat,v,f):
        assert mat in swatch and mode in ('fixed','open','half','closed')
        key=(cat,mode,part,mat)
        if key not in meshes:
            m=G.Mesh();m.Vertices.UseDoublePrecisionVertices=True
            meshes[key]=m
        m=meshes[key];vs=m.Vertices;fs=m.Faces
        n=vs.Count;add=vs.Add;face=fs.AddFace
        flip=vol(v,f)<0
        for x,y,z in v:add(float(x),float(y),float(z))
        for t in f:
            if flip:t=t[::-1]
            if len(t)==4:face(n+t[0],n+t[1],n+t[2],n+t[3])
            else:face(n+t[0],n+t[1],n+t[2])
        parts[key]+=1
    runpy.run_path(str(base/(name+'.py')))['build'](curves,emit)
    for k,m in meshes.items():
        m.Normals.ComputeNormals()
        m.Unweld(math.radians(36),True)
        m.Normals.ComputeNormals();m.Compact()
        if not m.IsValid:print('INVALID',k,m.IsValidWithLog()[1][:350])
        if not m.IsClosed: print('NAKED',k)
    cache[name]=meshes
    print(name,len(meshes),sum(parts.values()),sum(m.Faces.Count for m in meshes.values()),round(time.perf_counter()-start,3))
def check(name):
    meshes=cache[name]; hits=[];start=time.perf_counter()
    def box(m):
        b=m.GetBoundingBox(True)
        return (b.Min.X,b.Min.Y,b.Min.Z,b.Max.X,b.Max.Y,b.Max.Z)
    def clash(a,b):return all(a[k]<=b[k+3] and b[k]<=a[k+3] for k in range(3))
    objs=[(o.Name,o.Geometry,box(o.Geometry)) for o in d.Objects if o.Attributes.LayerIndex<12 and isinstance(o.Geometry,G.Mesh)]
    tests=0
    for k,m in meshes.items():
        b=box(m)
        for no,g,q in objs:
            if not clash(b,q):continue
            tests+=1
            events=G.Intersect.Intersection.MeshMeshFast(m,g)
            if events and len(events):
                p=events[0].From
                hits.append([k,no,len(events),[round(x,5) for x in (p.X,p.Y,p.Z)]])
    print('intersections',name,tests,len(hits),round(time.perf_counter()-start,2))
    for hit in hits[:16]:print(hit)
    (base/(name+'_check.json')).write_text(json.dumps(dict(pairs=tests,intersections=hits),ensure_ascii=False),encoding='utf8')
def layer(name,parent=None,on=True):
    path=(parent.FullPath+'::' if parent else '')+name
    idx=d.Layers.FindByFullPath(path,-1)
    if idx>=0:return d.Layers[idx]
    l=R.DocObjects.Layer();l.Name=name;l.Color=Color.FromArgb(111,139,166)
    if parent:l.ParentLayerId=parent.Id
    l.IsVisible=on
    idx=d.Layers.Add(l)
    assert idx>=0
    return d.Layers[idx]
def material(name):
    label='ARES08 / '+name
    for m in d.Materials:
        if not m.IsDeleted and m.Name==label:return m.Index
    rgb,metal,rough=swatch[name]
    c=Color.FromArgb(*rgb)
    m=R.DocObjects.Material();m.Name=label;m.DiffuseColor=c
    m.ToPhysicallyBased();p=m.PhysicallyBased
    p.BaseColor=R.Display.Color4f(c);p.Metallic=metal;p.Roughness=rough
    if name=='light':p.Emission=R.Display.Color4f(1.,.19,.008,1.)
    p.SynchronizeLegacyMaterial()
    rm=R.Render.RenderMaterial.CreateBasicMaterial(m,d)
    rm.Name=label;d.RenderMaterials.Add(rm);m.RenderMaterialInstanceId=rm.Id
    idx=d.Materials.Add(m);assert idx>=0
    return idx
def publish():
    verify()
    assert d.Layers.FindByFullPath(A,-1)<0
    meshes={k:m for name in ('dome','link','farm') for k,m in cache[name].items()}
    assert all(m.IsValid and m.IsClosed for m in meshes.values())
    was=d.Views.RedrawEnabled;d.Views.RedrawEnabled=False
    try:
        root=layer(A);layers={}
        for i,c in enumerate(C):
            par=layer(c,root);layers[i,'fixed']=par.Index
            for mode in ['open','half','closed']:layers[i,mode]=layer(mode,par,mode=='open').Index
        mats={key:material(key) for key in swatch}
        for (cat,mode,part,mat),mesh in meshes.items():
            attr=R.DocObjects.ObjectAttributes();attr.LayerIndex=layers[cat,mode]
            attr.Name='/'.join(['ARES08',mode,part,mat])
            attr.MaterialSource=R.DocObjects.ObjectMaterialSource.MaterialFromObject
            attr.MaterialIndex=mats[mat]
            attr.ColorSource=R.DocObjects.ObjectColorSource.ColorFromObject
            attr.ObjectColor=Color.FromArgb(*swatch[mat][0])
            attr.SetUserString('Posture',mode)
            oid=d.Objects.AddMesh(mesh,attr);assert oid!=Guid.Empty
        d.Strings.SetString('Armor.State','open')
        print(len(meshes),mats)
    finally:
        d.Views.RedrawEnabled=was;d.Views.Redraw()
def coat():
    verify()
    indices={}
    for key in ['2','111','114','172','173','176','194']:
        item=curves[key];o=d.Objects.FindId(Guid(item['id']))
        old=audit['original'][item['id']][3];src=d.Materials[old]
        group=src.Name.split('.')[-1]
        if group not in indices:
            m=R.DocObjects.Material(src)
            m.Name='ARES08 / Low-E '+group
            m.RenderMaterialInstanceId=Guid.Empty
            m.DiffuseColor=Color.FromArgb(*{'film':(153,219,234),'skylight':(184,217,227),'mist':(112,178,193)}[group])
            m.ReflectionColor=Color.FromArgb(190,214,225)
            m.SpecularColor=Color.FromArgb(249,229,184);m.Reflectivity=.066;m.Shine=175
            m.Transparency=src.Transparency
            rm=R.Render.RenderMaterial.CreateBasicMaterial(m,d);rm.Name=m.Name
            d.RenderMaterials.Add(rm);m.RenderMaterialInstanceId=rm.Id
            indices[group]=d.Materials.Add(m)
        attr=o.Attributes.Duplicate();attr.MaterialIndex=indices[group];attr.ObjectColor=d.Materials[indices[group]].DiffuseColor
        assert d.Objects.ModifyAttributes(o.Id,attr,True)
        print(key,d.Objects.FindId(o.Id).Attributes.MaterialIndex,src.Transparency)
