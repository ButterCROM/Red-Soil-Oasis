from pathlib import Path
import Rhino as R,Rhino.Geometry as G,struct
d=__rhino_doc__
base=Path(__file__).parent
with (base/'scene.bin').open('wb') as f:
    for l in d.Layers:
        if l.Index==7:continue
        for o in d.Objects.FindByLayer(l) or []:
            if o.IsHidden or not isinstance(o.Geometry,G.Mesh):continue
            a=o.Attributes;c=a.ObjectColor;name=o.Name or ''
            mat=d.Materials[a.MaterialIndex].Name if a.MaterialIndex>=0 else ''
            state={'open':1,'half':2,'closed':3}.get(a.GetUserString('Posture'),0)
            kind=0
            if 'Low-E' in mat:kind=1
            elif mat.endswith(('chrome','steel','silver','titan','carbon')):kind=2
            elif mat.endswith(('light','lamp','amber','nav')):kind=3
            elif mat.endswith(('soil','rock','scree','rim')):kind=4
            elif mat.endswith(('orange','trim')):kind=5
            elif mat.endswith(('leaf','sage','plant')):kind=6
            elif mat.endswith(('white','grp','ivory')):kind=7
            m=o.Geometry
            v=m.Vertices.ToPoint3dArray()
            f.write(struct.pack('<5Bii',state,kind,c.R,c.G,c.B,len(v),m.Faces.Count))
            f.write(b''.join(struct.pack('<fff',p.X,p.Y,p.Z) for p in v))
            f.write(b''.join(struct.pack('<iiii',t.A,t.B,t.C,t.D) for t in m.Faces))
print((base/'scene.bin').stat().st_size)
