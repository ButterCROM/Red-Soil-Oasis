import Rhino as R, Rhino.Geometry as G, math as M, os
from System.Drawing import Color
P=G.Point3d
C,S,pi=M.cos,M.sin,M.pi
parts=[]
def add(g,k,n):
 if not g or not g.IsValid: raise Exception(n)
 parts.append((g,k,n))
def cyl(r,z,h,k,n,x=0,y=0):
 add(G.Cylinder(G.Circle(G.Plane(P(x,y,z),G.Vector3d.ZAxis),r),h).ToBrep(True,True),k,n)
def box(x,y,z,w,l,h,k,n):
 add(G.BoundingBox(P(x-w/2,y-l/2,z),P(x+w/2,y+l/2,z+h)).ToBrep(),k,n)
def pipe(ps,r,k,n,smooth=False):
 p=[P(*q) for q in ps]
 c=G.Curve.CreateInterpolatedCurve(p,3) if smooth else G.PolylineCurve(p)
 for b in G.Brep.CreatePipe(c,r,False,G.PipeCapMode.Flat,True,.05,.01):add(b,k,n)
def ring(a,b,z,h,k,n,f=0,t=0,u=2*pi):
 p=[P(x,0,y) for x,y in [(a,z),(b,z),(b,z+h),(a,z+h),(a,z)]]
 c=G.PolylineCurve(p)
 if f:c=G.Curve.CreateFilletCornersCurve(c,f,.01,.01)
 v=G.RevSurface.Create(c,G.Line(P.Origin,P(0,0,1)),t,u)
 g=G.Brep.CreateFromRevSurface(v,True,True)
 if g.SolidOrientation==G.BrepSolidOrientation.Inward:g.Flip()
 add(g,k,n)
def radial(r,z,t):return (r*S(t),-r*C(t),z)
cyl(1098,0,76,1,'蜂窝基盘')
hexes=G.Mesh()
for i in range(-15,16):
 for j in range(-14,15):
  x,y=i*69,(j+i%2)*79.674
  if 600<M.hypot(x,y)<998:
   m=hexes.Vertices.Count
   for h,r in [(75,45),(80,43)]:
    for a in range(6):hexes.Vertices.Add(x+r*C(a*pi/3),y+r*S(a*pi/3),h)
   for a in range(6):
    b=(a+1)%6
    hexes.Faces.AddFace(m+a,m+b,m+b+6,m+a+6)
   for a in range(1,5):
    hexes.Faces.AddFace(m+6,m+6+a,m+7+a)
    hexes.Faces.AddFace(m,m+a+1,m+a)
hexes.Normals.ComputeNormals()
add(hexes,6,'蜂窝防滑面')
for i in range(12):
 t=i*pi/6
 ring(1044,1100,6,74,0,'弧边',10,t+.015,t+pi/6-.015)
 ring(1049,1095,74,5,2,'分度',0,t-.011,t+.011)
cyl(566,80,60,1,'底盘')
cyl(430,134,546,1,'基座芯')
for r,z,h in [(550,140,240),(450,380,300)]:
 ring(410,r,z,h,0,'R20基座',20)
 ring(r-8,r+2,z+50,15,2,'橙带',3)
ring(260,427,675,26,1,'光束座',6)
cyl(262,680,200,5,'能量束')
for i in range(24):
 x,y,_=radial(234,0,i*pi/12)
 cyl(4,695,147,8,'光丝',x,y)
ring(253,360,811,44,1,'磁环',9)
# segmented shell
def skin(r,a,b,L,U,k,n):
 m=G.Mesh()
 for j in range(17):
  v=j/16
  z=a+(b-a)*v
  rr=M.sqrt(r*r-z*z)
  for i in range(25):
   t=L(v)+(U(v)-L(v))*i/24
   m.Vertices.Add(*radial(rr,1360+z,t))
   p=m.Vertices.Count-1
   if i*j:m.Faces.AddFace(p-26,p-25,p,p-1)
 m.Normals.ComputeNormals()
 add(m,k,n)
def patch(r,a,b,l,u,k=0,n='装甲'):
 skin(r,a,b,lambda v:l,lambda v:u,k,n)
cyl(282,828,1060,1,'内芯')
for i in range(12):
 t=(i-.5)*pi/6
 for a,b in [(-526,-334),(-328,-50),(83,377),(383,524)]:
  if a==83 and i in [0,1,11]:continue
  patch(600,a,b,t+.005,t+pi/6-.005)
for i in range(12):patch(574,-516,524,i*pi/6,(i+1)*pi/6,1,'内衬')
for s in [-1,1]:
 def pane(a,b,l,u,k,n,r=600):
  skin(r,a,b,lambda v:s*(l[0]+v*(l[1]-l[0])),lambda v:s*(u[0]+v*(u[1]-u[0])),k,n)
 pane(83,377,(0.004,0.004),(.13,.09),0,'鼻梁')
 pane(83,377,(.61,.75),(.78,.78),0,'窗肩')
 pane(83,130,(.13,.13),(.61,.632),0,'窗台')
 pane(340,377,(.095,.09),(.732,.75),0,'眉板')
 pane(130,340,(.13,.095),(.632,.732),1,'窗框',578)
 pane(143,327,(.155,.124),(.61,.699),4,'内凹梯形玻璃',585)
 pipe([(0,-600,1470),(s*54,-584,1524)],10,2,'V')
for r,z,h,k in [(626,1310,80,1),(621,1394,30,2),(604,1425,12,1)]:
 ring(530,r,z,h,k,'赤道环',min(8,h/4))
for s in [-1,1]:
 for j in range(3):
  t=s*(.34+j*.06)
  pipe([radial(620,1352,t),radial(631,1352,t)],10,7,'指示灯')
cyl(296,1878,22,1,'截顶')
for t in [pi,pi/3,-pi/3]:
 for r,z in [(198,1894),(460,2270)]:
  x,y,_=radial(r,z,t)
  cyl(65,z,34,3,'接头',x,y)
 pipe([radial(r,z,t) for r,z in [(198,1915),(202,2000),(265,2062),(400,2120),(454,2180),(460,2282)]],45,3,'弯管',True)
cyl(674,2300,94,1,'悬盘')
ring(637,700,2300,100,9,'R20金边',20)
for i in range(16):
 t=i*pi/8
 ring(156,635,2283,20,0,'放射散热板',4,t+.009,t+pi/8-.009)
cyl(150,2276,26,8,'盘心')
cut=len(parts)
cyl(2090,-220,220,6,'舱底')
cyl(1980,-650,435,1,'沉基础')
ring(2010,2110,-182,138,0,'舱裙',20)
ring(2010,2102,-48,22,2,'警示带')
for j in range(1,8):
 a=j*pi/4
 ring(1985,2015,115,2450,10,'舱窗',0,a+3*pi/2-pi/8,a+3*pi/2+pi/8)
 for z,h,k in [(0,330,0),(2330,300,0),(340,38,1),(2280,22,8)]:
  ring(1910,2070,z,h,k,'舱壁',6,a+3*pi/2-pi/8,a+3*pi/2+pi/8)
for j in range(8):
 t=(j+.5)*pi/4
 x,y,_=radial(2000,0,t)
 cyl(82,0,2660,1,'立柱',x,y)
 cyl(96,0,425,9,'柱脚',x,y)
 pipe([radial(1920,445,t),radial(1920,2240,t)],16,8,'灯条')
 pipe([radial(1990,2680,t),radial(425,2830,t)],56,0,'顶梁')
ring(1830,2110,2590,145,0,'顶框',20)
cyl(1930,2650,32,10,'天窗')
cyl(462,2680,196,6,'吊架')
cyl(186,2400,288,1,'吊杆')
ring(175,214,2420,48,9,'吊环',8)
for j in range(4):
 box(0,-2030-j*260,-85-j*68,1480,274,85,6,'入口踏步')
 box(0,-2154-j*260,-20-j*68,1460,20,18,2,'踏步边')
for s in [-1,1]:
 box(s*1590,0,0,420,570,648,0,'电缆接线箱')
 box(s*1590,-290,145,334,32,404,1,'检修板')
 for j in range(5):box(s*1590,-311,203+j*55,230,14,13,6,'散热栅')
 for j in [-1,1]:
  pipe([(s*500,j*100,229),(s*746,j*100,159),(s*1170,j*100,146),(s*1410,j*100,310)],39,3,'软缆',True)
  pipe([(s*1360,j*100,287),(s*1412,j*100,313)],54,2,'端子')
end=len(parts)
for s,z in [(-1,-31),(1,264)]:
 pipe([(s*1720,0,280),(s*2190,0,280),(s*2780,0,z),(s*5200,0,z)],49,2,'双路馈线')
 for x in [2190,3150,4200,5200]:
  h=280 if x==2190 else z
  cyl(78,h-550,555,6,'线托',s*x,0)
  pipe([(s*x-74,0,h),(s*x+74,0,h)],71,1,'线夹')
palette=[('哑光瓷白', (234,238,235)),('石墨',(36,44,54)),('信号橙',(253,105,22)),('橡胶黑',(19,24,31)),('墨绿玻璃',(9,99,83)),('蓝色能量',(20,151,255)),('深蓝灰',(52,75,97)),('琥珀灯',(255,96,9)),('冰蓝灯',(108,226,255)),('米金',(207,177,122)),('舱体玻璃',(151,199,213))]
def publish(doc,live):
 ids=[]
 for prefix in ['09_反应堆','10_独立舱','11_供电接驳']:
  parent=R.DocObjects.Layer()
  parent.Name=prefix
  p=doc.Layers.Add(parent)
  row=[]
  for i,(name,rgb) in enumerate(palette):
   mat=R.DocObjects.Material()
   mat.Name=prefix+'_'+name
   mat.DiffuseColor=Color.FromArgb(*rgb)
   mat.Transparency={4:.36,5:.46,10:.78}.get(i,0.)
   if i in (5,7,8):mat.EmissionColor=mat.DiffuseColor
   layer=R.DocObjects.Layer()
   layer.Name=name
   layer.ParentLayerId=doc.Layers[p].Id
   layer.Color=mat.DiffuseColor
   layer.RenderMaterialIndex=doc.Materials.Add(mat)
   row.append(doc.Layers.Add(layer))
  ids.append(row)
 for j,(g,k,n) in enumerate(parts):
  if not live and j>=end:break
  a=R.DocObjects.ObjectAttributes()
  a.Name=n
  a.LayerIndex=ids[int(j>=cut)+int(j>=end)][k]
  if live:
   g=g.Duplicate()
   g.Transform(G.Transform.Scale(P.Origin,.001))
   g.Transform(G.Transform.Rotation(-pi/2,G.Vector3d.ZAxis,P.Origin))
   g.Translate(28,-18,.52)
  if doc.Objects.Add(g,a)==System.Guid.Empty:raise Exception(n)
import System
import os
root=os.path.dirname(os.path.abspath(__file__))+os.sep
mm=R.RhinoDoc.CreateHeadless(None)
mm.AdjustModelUnitSystem(R.UnitSystem.Millimeters,False)
mm.ModelAbsoluteTolerance=.01
publish(mm,False)
for v in mm.Views:
 v.ActiveViewport.ZoomBoundingBox(G.BoundingBox(P(-2500,-3200,-700),P(2500,2200,3000)))
print(mm.Objects.Count,mm.Write3dmFile(root+'反应堆与独立舱_mm.3dm',R.FileIO.FileWriteOptions()))
mm.Dispose()
d=__rhino_doc__
def cam(doc,eye,target,lens,name):
 v=doc.Views.ActiveView
 vp=v.ActiveViewport
 vp.ChangeToPerspectiveProjection(True,lens)
 vp.SetCameraLocations(P(*target),P(*eye))
 vp.Camera35mmLensLength=lens
 vp.DisplayMode=R.Display.DisplayModeDescription.FindByName("Rendered")
 doc.NamedViews.Add(name,vp.Id)
 v.Redraw()
if any(l.Name=='09_反应堆' for l in d.Layers):raise Exception('already placed')
old=list(d.Objects)
publish(d,True)
for o in old:
 n=o.Attributes.Name or ''
 if 'Outpost2/EQ-SOLAR-' in n:d.Objects.Hide(o.Id,True)
 if n=='Outpost2/net/power':
  m=o.Geometry.DuplicateMesh()
  faces=[i for i,f in enumerate(m.Faces) if any(m.Vertices[v].X>27 and m.Vertices[v].Z>5 for v in [f.A,f.B,f.C,f.D])]
  print(len(faces))
  m.Faces.DeleteFaces(System.Array[System.Int32](faces))
  m.Compact()
  print(m.IsValid,d.Objects.Replace(o.Id,m))
cam(d,(17,-24,6),(28,-18,1.65),45,'R3_供电接驳')
cam(d,(20,-20,3.3),(28,-18,1.8),42,'R2_独立舱')
cam(d,(24.35,-18.38,2.44),(28,-18,1.69),33,'R1_反应堆')
opt=R.FileIO.FileWriteOptions()
opt.UpdateDocumentPath=True
print(d.WriteFile(root+'赤壤绿洲_反应堆总装.3dm',opt),d.Path)

