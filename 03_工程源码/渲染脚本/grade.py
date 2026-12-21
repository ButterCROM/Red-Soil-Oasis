import Rhino as R, Rhino.Geometry as G, System as S, math,os,random,clr
from System.Drawing import Color as C
from Rhino.Display import Color4f as F
import scriptcontext as sc
d=globals().get('__rhino_doc__',sc.doc)
m=os.path.dirname(d.Path)
w=os.path.dirname(os.path.abspath(__file__))
D=R.DocObjects
assert d.Name in ('赤壤绿洲_v261221.01.3dm','赤壤绿洲_v261221.01_Rhino8.3dm'), '请选择 v261221.01 展示模型'
v=d.Views.ActiveView
vp=v.ActiveViewport
def mode(name):
 vp.DisplayMode=next(x for x in R.Display.DisplayModeDescription.GetDisplayModes() if x.EnglishName==name)
def pose(state):
 for l in d.Layers:
  if l.Name in ['open','half','closed']:l.IsVisible=l.Name==state;l.SetPersistentVisibility(l.Name==state)
 d.Strings.SetString('Armor.State',state)
def view(eye,target,lens,parallel=False):
 vp.ChangeToPerspectiveProjection(True,lens)
 vp.SetCameraLocations(G.Point3d(*target),G.Point3d(*eye))
 vp.CameraUp=G.Vector3d.ZAxis
 vp.Camera35mmLensLength=lens
 if parallel:vp.ChangeToParallelProjection(True)
 for attr in ('ConstructionPlaneGrid','ConstructionPlaneAxes','WorldAxes'):
  if hasattr(vp,attr):setattr(vp,attr,False)
def save():
 for ver,suffix in [(9,''),(8,'_Rhino8')]:
  opts=R.FileIO.FileWriteOptions();opts.FileVersion=ver;opts.SuppressDialogBoxes=True;opts.CreateBackupFiles=False;opts.UpdateDocumentPath=ver==9;opts.IncludeBitmapTable=True
  print(ver,d.WriteFile(os.path.join(m,'赤壤绿洲_v261221.01'+suffix+'.3dm'),opts))
def env(state):
 night=state=='night';storm=state=='storm'
 rs=d.RenderSettings;rs.UseViewportSize=False;rs.ImageSize=S.Drawing.Size(1920,1080)
 rs.TransparentBackground=False;rs.BackgroundStyle=S.Enum.Parse(rs.BackgroundStyle.GetType(),'Gradient')
 rs.BackgroundColorTop=C.FromArgb(*((4,10,29) if night else (163,77,47) if storm else (143,139,150)))
 rs.BackgroundColorBottom=C.FromArgb(*((14,30,63) if night else (241,146,79) if storm else (249,196,156)))
 rs.RenderBackfaces=True;rs.GroundPlane.Enabled=False
 d.RenderSettings=rs
 sun=d.RenderSettings.Sun
 sun.BeginChange(R.Render.RenderContent.ChangeContexts.Program)
 sun.Enabled=not night;sun.ManualControl=True;sun.Azimuth=128;sun.Altitude=21;sun.Intensity=.012 if night else .32 if storm else .94
 sun.EndChange()
 sky=d.RenderSettings.Skylight;sky.BeginChange(R.Render.RenderContent.ChangeContexts.Program);sky.Enabled=True;sky.CustomEnvironmentOn=False;sky.ShadowIntensity=.95 if night else .48;sky.EndChange()
 for rm in d.RenderMaterials:
  if not rm.Name.startswith('OASIS / '):continue
  k=rm.Name.split(' / ')[1]
  if k not in ['Low-E mist','Low-E skylight','lamp','nav','light','grow','liquid','ORBIT amber','ORBIT ice']:continue
  rm.BeginChange(R.Render.RenderContent.ChangeContexts.Program)
  if k.startswith('Low-E'):
   c=(4.,1.72,.43) if k.endswith('mist') else (.046,.38,.17)
   rm.SetParameter('pbr-emission',F(*(c if night else (0.,0.,0.)),1.))
  else:rm.SetParameter('emission-multiplier',6. if night or (storm and k in ('nav','light')) else 1.)
  rm.EndChange()
 for j in range(d.Lights.Count):
  lt=d.Lights[j].LightGeometry.Duplicate()
  if lt.Name.startswith('Oasis/'):
   lt.Intensity={'Gate':1.6,'Garden':1.5}.get(lt.Name.split('/')[-1],1.4)*(5 if night else 1)
   d.Lights.Modify(d.Lights[j].Id,lt)
 air(state)
 d.Strings.SetString('Oasis.Env',state)
def materials():
 mats={}
 for o in list(d.Objects):
  if not isinstance(o.Geometry,G.Mesh):continue
  a=o.Attributes.Duplicate();name=a.Name or ''
  src=d.Materials[a.MaterialIndex]
  n=src.Name or '';key=n.split('.')[-1].split(' / ')[-1];orbit=n.startswith('ORBIT')
  if '/sleeve/' in name:key='orange'
  if '/piston/' in name:key='chrome'
  if '/sleeve/' not in name and a.LayerIndex==2 and key=='trim':key='orange'
  if '/agri/' in name and key=='lamp':key='grow'
  label='MO · '+('ORBIT ' if orbit else '')+key
  if label not in mats:
   mat=D.Material();mat.Name=label
   col=src.DiffuseColor;rgb=(col.R,col.G,col.B);metal=.0;rough=.52;trans=src.Transparency;em=None;coat=0.
   if key in ['grp','white','pearl']:rgb=(233,232,218);rough=.32;coat=.16
   if key in ['steel','titan','silver','carbon','dark','rim','bronze','champagne','copper','mirror']:
    metal=.85;rough=.32
    if key in ['steel','titan']:rgb=(83,96,107)
    if key=='carbon':rgb=(45,55,67);metal=.55
   if key=='chrome':rgb=(223,232,243);metal=1.;rough=.06
   if key in ('orange','trim'):rgb=(253,91,14);rough=.3;metal=.18
   if key=='soil':rgb=(160,80,49);rough=.91
   if key=='rock':rgb=(102,49,32);rough=.87
   if key=='scree':rgb=(137,69,41);rough=.81
   if key=='paving':rgb=(110,105,106);rough=.73
   if key in ('solar','cell'):rgb=(27,56,96);metal=.56;rough=.2
   if key in ('leaf','plant'):rgb=(65,149,65)
   if key=='liquid':rgb=(33,192,90);em=(.015,.23,.04);rough=.18
   if 'Low-E' in key or key in ('glass','port','rover_glass'):
    rgb=(194,227,238) if 'film' in key else (204,230,242);rough=.055;trans=.92 if 'film' in key else .965;coat=.08
   if key in ('lamp','amber','honey','flame','core','nav','light','grow'):
    em={'flame':(4.,.43,.045),'honey':(3.,1.1,.12),'core':(4.,2.,.42),'nav':(2.,.15,.015),'light':(2.,.27,.01),'grow':(.5,1.,.42)}.get(key,(2.3,.85,.25))
   if key in ('glint','ice','trail','cyan'):em=(.55,1.35,2.0) if key=='cyan' else (1.25,1.82,2.4)
   mat.DiffuseColor=C.FromArgb(*rgb);mat.ToPhysicallyBased();p=mat.PhysicallyBased
   p.BaseColor=F(mat.DiffuseColor);p.Metallic=metal;p.Roughness=rough;p.Clearcoat=coat;p.ClearcoatRoughness=.18
   if trans:p.Opacity=1.-trans;p.OpacityIOR=1.04;p.OpacityRoughness=.012
   if em:p.Emission=F(*em,1.)
   p.SynchronizeLegacyMaterial()
   if key=='soil':
    mat.SetBumpTexture(os.path.join(m,'regolith.png'));mat.SetBitmapTexture(os.path.join(m,'hematite.png'))
   rm=R.Render.RenderMaterial.FromMaterial(mat,d);rm.Name=label;d.RenderMaterials.Add(rm);mat.RenderMaterialInstanceId=rm.Id
   mats[label]=(d.Materials.Add(mat),mat.DiffuseColor)
  a.MaterialIndex,a.ObjectColor=mats[label];a.MaterialSource=D.ObjectMaterialSource.MaterialFromObject
  assert d.Objects.ModifyAttributes(o.Id,a,True)
  if key=='soil':
   g=o.Geometry.DuplicateMesh()
   g.TextureCoordinates.Clear()
   for t in g.Vertices:g.TextureCoordinates.Add(t.X/11.,t.Y/11.)
   d.Objects.Replace(o.Id,g)
 print('PBR',len(mats))
def hills():
 if d.Layers.FindByFullPath('12_远景地貌',-1)>=0:return
 li=d.Layers.Add('12_远景地貌',C.Sienna)
 soil=next(o for o in d.Objects if o.Name=='Outpost2/terrain/soil')
 a=soil.Attributes.Duplicate();a.LayerIndex=li;a.Name='Oasis/Horizon/soil'
 g=G.Mesh();rng=random.Random(21)
 for j in range(76):
  for i in range(240):
   side,k=divmod(i,60);u=k/30-1
   x,y=[(u,-1),(1,u),(-u,1),(-1,-u)][side]
   t=math.atan2(y,x);r=50+1.2*j+.071*j*j
   z=soil.Geometry.Vertices[int(round((y+1)*30))*61+int(round((x+1)*30))].Z
   q=math.sin(17*t+.13*j)+.46*math.sin(35*t-.1*j)+.28*math.cos(84*t)+.23*math.sin(j*.83+t*71)+rng.uniform(-.21,.21)
   h=(1-math.exp(-j/7))*(q+1.25)*(1.15+4*math.exp(-((j-24)/7)**2)+9*math.exp(-((j-52)/11)**2))
   g.Vertices.Add(x*r,y*r,z*math.exp(-j/4)+h);g.TextureCoordinates.Add(x*r/11,y*r/11)
   if j:
    b=(j-1)*240+i;c=(j-1)*240+(i+1)%240;g.Faces.AddFace(b,b+240,c+240,c)
 g.Normals.ComputeNormals();print('horizon',d.Objects.AddMesh(g,a))
def lights():
 for j in range(d.Lights.Count):
  l=d.Lights[j].LightGeometry.Duplicate()
  if not l.Name.startswith('ORBIT'):continue
  l.Intensity=1.1 if '星环' in l.Name else .32 if '暖槽' in l.Name else .52
  d.Lights.Modify(d.Lights[j].Id,l)
 if d.Lights.Count>10:return
 for name,x,y,z,pow,col in [('Gate',-5,-14.1,4.8,1.6,(255,171,92)),('Garden',0,11.7,5.55,1.5,(255,184,110)),('Crop1',4.7,18.5,3.,1.4,(180,255,182)),('Crop2',10.3,18.5,3.,1.4,(180,255,182))]:
  l=G.Light();l.LightStyle=G.LightStyle.WorldPoint;l.Location=G.Point3d(x,y,z);l.Name='Oasis/'+name;l.Intensity=pow;l.Diffuse=C.FromArgb(*col);d.Lights.Add(l)
def setup():
 d.Views.RedrawEnabled=False
 try:
  pose('open');env('day');hills()
  if not any((o.Name or '').endswith('/soil') and d.Materials[o.Attributes.MaterialIndex].Name.startswith('MO') for o in d.Objects):materials()
  lights()
  clr.AddReference('RhinoCyclesCore')
  from RhinoCyclesCore.Settings import EngineDocumentSettings
  e=EngineDocumentSettings(d.RuntimeSerialNumber);e.UseDocumentSamples=True;e.Samples=96
  view((-38,-65,45),(0,0,3),32)
 finally:d.Views.RedrawEnabled=True;v.Redraw()



import time,traceback
def snap(name,width=768,samples=5):
 t0=time.time()
 def log(s):
  with open(w+'/render.log','a',encoding='utf8') as f:f.write(name+' '+str(round(time.time()-t0,2))+' '+str(s)+'\n')
 log('start')
 try:
  import Rhino.UI as UI
  win=UI.RhinoEtoApp.MainWindow
  if str(win.WindowState)=='Minimized':win.WindowState=win.WindowState.__class__.Maximized
  mode('Raytraced');v.Redraw()
  for _ in range(450):
   R.RhinoApp.Wait()
   if v.RealtimeDisplayMode:
    try:
     if v.RealtimeDisplayMode.LastRenderedPass()>=1:break
    except:
     if _>=45:break
   S.Threading.Thread.Sleep(60)
  assert v.RealtimeDisplayMode is not None
  log(str(v.RealtimeDisplayMode)+' ready '+str(_))
  capture=R.Display.ViewCapture();capture.Width=width;capture.Height=width*9//16
  capture.DrawAxes=False;capture.DrawGrid=False;capture.DrawGridAxes=False;capture.RealtimeRenderPasses=samples
  log(str(vp.DisplayMode.EnglishName)+' '+str(samples))
  bmp=capture.CaptureToBitmap(v)
  bmp.Save(w+'/'+name+'.png',S.Drawing.Imaging.ImageFormat.Png);bmp.Dispose()
  log('saved')
 except:log(traceback.format_exc())
 finally:mode('Rendered');v.Redraw()



def convert():
 pose('open')
 for l in d.Layers:
  if l.Name in ('half','closed'):l.IsVisible=True
 mats={}
 lookup={i.Name:i.Index for i in d.Materials if i.Name}
 for o in list(d.Objects):
  if not isinstance(o.Geometry,G.Mesh):continue
  a=o.Attributes.Duplicate();mat=D.Material(d.Materials[a.MaterialIndex]);name=mat.Name
  if name.startswith('OASIS / '):continue
  if name not in mats:
   if name.startswith('ARES08'):
    alt='OASIS / '+name.split(' / ')[1]
    idx=lookup.get(alt)
    if idx!=None:
     a.MaterialIndex=idx;d.Objects.ModifyAttributes(o.Id,a,True);continue
    name='MO · '+name.split(' / ')[1]
    if name in lookup:mat=D.Material(d.Materials[lookup[name]])
    else:
     mat=D.Material();mat.ToPhysicallyBased();mat.PhysicallyBased.Emission=F(2.,.3,.02,1.)
   assert mat.IsPhysicallyBased,name
   mat.Name=name.replace('MO · ','OASIS / ');mat.RenderMaterialInstanceId=S.Guid.Empty
   rm=R.Render.RenderMaterial.FromMaterial(mat,d);rm.Name=mat.Name
   if name.endswith('soil'):
    rm.BeginChange(R.Render.RenderContent.ChangeContexts.Program)
    rm.SetParameter('pbr-bump-double-amount',.08);rm.SetParameter('pbr-bump-amount',S.Int32(8))
    rm.EndChange()
   d.RenderMaterials.Add(rm);mat.RenderMaterialInstanceId=rm.Id
   mats[name]=d.Materials.Add(mat)
  a.MaterialIndex=mats[name];d.Objects.ModifyAttributes(o.Id,a,True)
 print(len(mats))
 pose('open')








cams={
 '05c':((9.98558,0,8.19),(13.15,0,7.88),17),
 '01':((-38,-66,31),(2,0,3),31),
 '02':((0,-6,103),(0,0,0),32,True),
 '03':((-14,-15,2.2),(-7.8,0,4.12),29),
 '04':((-9.15,-26.4,1.15),(-3.25,-15,2.03),24),
 '05':((17,28,12),(8,13,2.1),24),
 '05b':((1,-28,13.8),(17.7,-17.5,4.55),26),
 '06a':((20,-10.6,11.6),(12.15,0,8.2),33),
 '06b':((20,-10.6,11.6),(12.15,0,8.2),33),
 '07':((0,7.89,4.96),(0,11.8,4.46),20),
 '08':((.87,4.05,4.57),(.1,.1,4.74),17),
 '09a':((-27,-48,18),(0,0,6),37),
 '09b':((-27,-48,18),(0,0,6),37),
 '10':((-24,-62,96),(0,0,3),40,True)
}
def stage(key):
 d.Views.RedrawEnabled=False
 try:
  d.Layers[7].IsVisible=key=='10'
  pose('closed' if key in ('06b','09b') else 'half' if key=='09a' else 'open')
  env('night' if key=='09a' else 'storm' if key=='09b' else 'day')
  view(*cams[key])
 finally:
  d.Views.RedrawEnabled=True;v.Redraw()
def shoot(keys,proof=False):
 for k in keys.split():
  stage(k)
  snap(('p' if proof else 'f')+k,768 if proof else 1920,8 if proof else 96 if k in ('08','09a','07') else 80)


P=G.Point3d;V=G.Vector3d
def article(key,mesh,material,layer):
 a=D.ObjectAttributes();a.Name='Oasis/'+key;a.LayerIndex=layer;a.MaterialSource=D.ObjectMaterialSource.MaterialFromObject
 a.MaterialIndex=next(x.Index for x in d.Materials if x.Name=='OASIS / '+material)
 assert mesh.IsValid and d.Objects.AddMesh(mesh,a)!=S.Guid.Empty
def tube(mesh,p,q,r,n=10):
 p=P(*p);q=P(*q);u=q-p;length=u.Length
 pl=G.Plane(p,u)
 m0=G.Mesh.CreateFromCylinder(G.Cylinder(G.Circle(pl,r),length),1,n,True,True)
 mesh.Append(m0)
def actors():
 if d.Layers.FindByFullPath('13_归家尺度',-1)>=0:return
 li=d.Layers.Add('13_归家尺度',C.White)
 ground=next(o.Geometry for o in d.Objects if o.Name=='Outpost2/enrich:归家/paving')
 x,y=-5.24,-18.95
 z=10-G.Intersect.Intersection.MeshRay(ground,G.Ray3d(P(x,y,10),-V.ZAxis))
 print('foot',z);assert z<1
 parts={k:G.Mesh() for k in ['white','dark','orange','ORBIT ice','titan']}
 def ball(k,a,b,c,rx,ry,rz):
  p=P(x+a,y+b,z+c);g=G.Mesh.CreateFromSphere(G.Sphere(p,1.),12,8)
  g.Transform(G.Transform.Scale(G.Plane(p,V.ZAxis),rx,ry,rz));parts[k].Append(g)
 def bar(k,p,q,r):tube(parts[k],(p[0]+x,p[1]+y,z+p[2]),(q[0]+x,q[1]+y,z+q[2]),r)
 for s in (-1,1):
  u=.109*s;t=.095*s
  ball('dark',u,t-.05,.075,.11,.18,.074)
  bar('white',(u,t,.115),(u,.04*s,.51),.098)
  bar('white',(u,.04*s,.54),(u,0,.91),.101)
  bar('orange',(u,t*.68,.29),(u,t*.65,.34),.101)
  ball('titan',u,.04*s-.03,.52,.101,.087,.087)
  ball('white',s*.215,0,1.318,.111,.127,.11)
  bar('white',(s*.22,0,1.32),(s*.305,.038,1.037),.084)
  bar('white',(s*.305,.038,1.037),(s*.33,-.14,.855),.075)
  bar('orange',(s*.32,-.083,.91),(s*.33,-.12,.87),.08)
  ball('dark',s*.33,-.153,.826,.073,.08,.09)
 ball('white',0,0,1.12,.253,.181,.335)
 bar('dark',(0,0,.93),(0,0,.98),.211)
 bar('titan',(0,0,1.39),(0,0,1.47),.165)
 ball('white',0,0,1.594,.202,.191,.202)
 ball('dark',-.033,-.102,1.596,.18,.13,.139)
 ball('orange',-.061,-.209,1.547,.092,.023,.037)
 ball('titan',0,-.176,1.235,.124,.039,.094)
 ball('ORBIT ice',0,-.213,1.246,.066,.012,.019)
 bar('white',(0,.183,.973),(0,.183,1.435),.157)
 for s in (-1,1):
  for t in (-1,1):
   bar('dark',(.94+s*.21,-.19+t*.16,.136),(.94+s*.28,-.19+t*.16,.136),.114)
 ball('orange',.94,-.19,.242,.311,.255,.161)
 bar('dark',(.94,-.19,.34),(.94,-.19,.57),.05)
 ball('white',.94,-.19,.58,.194,.14,.134)
 ball('dark',.92,-.295,.58,.16,.077,.079)
 for i in (.857,.965):ball('ORBIT ice',i,-.361,.58,.025,.018,.025)
 for k,g in parts.items():article('尺度参照/'+k,g,k,li)



def pipepaint():
 for o in list(d.Objects):
  if o.Name not in ['Outpost2/net/'+k for k in ('power','water','nutrient')]:continue
  k=o.Name.split('/')[-1]
  rgb={'power':(255,117,18),'water':(20,168,255),'nutrient':(55,249,92)}[k]
  mat=D.Material();mat.Name='Network / '+k;mat.ToPhysicallyBased();p=mat.PhysicallyBased
  p.BaseColor=F(C.FromArgb(*rgb));p.Metallic=.32;p.Roughness=.26
  p.Emission=F(*[1.35*(c/255)**2.2 for c in rgb],1.)
  rm=R.Render.RenderMaterial.FromMaterial(mat,d);rm.Name=mat.Name;d.RenderMaterials.Add(rm)
  mat.RenderMaterialInstanceId=rm.Id
  a=o.Attributes.Duplicate();a.MaterialIndex=d.Materials.Add(mat);a.ObjectColor=C.FromArgb(*rgb);d.Objects.ModifyAttributes(o.Id,a,True)
def blue():
 rm=next((r for r in d.RenderEnvironments if r.Name=='Oasis.Blue'),None)
 if rm is None:
  rm=R.Render.RenderContent.Create(d,R.Render.ContentUuids.BasicEnvironmentType)
  rm.BeginChange(R.Render.RenderContent.ChangeContexts.Program);rm.Name='Oasis.Blue'
  rm.SetParameter('background-color',F(.044,.113,.233,1.));rm.EndChange()
 sky=d.RenderSettings.Skylight;sky.BeginChange(R.Render.RenderContent.ChangeContexts.Program);sky.CustomEnvironment=rm.Id;sky.CustomEnvironmentOn=True;sky.EndChange()


def coords():
 li=d.Layers.FindByFullPath('07_施工坐标::轴网与答辩标记',-1)
 if li>=0:return
 layer=D.Layer();layer.Name='轴网与答辩标记';layer.ParentLayerId=d.Layers[7].Id;layer.Color=C.MidnightBlue
 li=d.Layers.Add(layer)
 def dot(key,p):
  a=D.ObjectAttributes();a.LayerIndex=li;a.Name='Oasis/ID/'+key
  td=G.TextDot(key,P(*p));td.FontHeight=15
  d.Objects.AddTextDot(td,a)
 marks=G.Mesh();nets=G.Mesh();meas=G.Mesh()
 for i in range(-30,31,10):
  tube(nets,(i,-30,1.3),(i,30,1.3),.018)
  tube(nets,(-30,i,1.3),(30,i,1.3),.018)
 tube(meas,(-34,-19,0),(-34,-19,20),.085)
 for i in range(21):
  tube(meas,(-34,-19,i),(-34+(.95 if i%5==0 else .38),-19,i),.05)
  if i%5==0:dot('+'+str(i)+' m',(-35.8,-19,i))
 for name,p in [('X +30 m',(31,0,1.4)),('Y +30 m',(0,32,1.4)),('BM-0   (0, 0, 0)',(0,0,21))]:dot(name,p)
 tube(meas,(0,0,0),(0,0,21),.066)
 for o in list(d.Objects.FindByLayer(d.Layers[7])):
  g=o.Geometry
  if isinstance(g,G.Point):p=g.Location
  elif isinstance(g,G.Curve) and '-' in o.Name:p=g.PointAtStart
  else:continue
  x,y,z=p.X,p.Y,p.Z
  if o.Name.startswith('LEG'):
   tube(marks,(x,y,z),(x,y,1.65),.08)
   marks.Append(G.Mesh.CreateFromSphere(G.Sphere(P(x,y,1.65),.22),10,6))
  else:
   tube(meas,(x,y,z),(x,y,z+.43),.17)
   meas.Append(G.Mesh.CreateFromSphere(G.Sphere(P(x,y,z+.43),.28),10,6))
  tag={'LEG-30':(4.,14.,8.),'LEG-25':(8.,-8.,8.),'LEG-11':(-17.,4.,8.),'EQ-SOLAR-S':(28.,-23.,13.),'FARM-02':(10.3,18.5,6.),'EQ-LANDING-PAD':(-28.,-22.,2.5),'EQ-WIND-01':(-10.,28.,14.),'EQ-STORAGE':(10.,-18.,5.)}.get(o.Name)
  if tag:
   tube(meas,(x,y,z),tag,.036)
   dot(o.Name,tag)
 for k,g,mat in [('Grid',nets,'ORBIT cyan'),('Legs',marks,'ORBIT ice'),('Datum',meas,'ORBIT amber')]:article(k,g,mat,li)
def surveyshot(proof=True):
 stage('10')
 coords()
 original=list(d.Objects.FindByLayer(d.Layers[7]))
 hidden=[o.Id for o in original if isinstance(o.Geometry,G.TextDot) and not o.IsHidden]
 try:
  for uid in hidden:d.Objects.Hide(uid,True)
  snap('p10' if proof else 'f10',960 if proof else 1920,10 if proof else 80)
 finally:
  for uid in hidden:d.Objects.Show(uid,True)
  stage('01')



def air(state):
 night=state=='night';storm=state=='storm'
 if night:blue()
 rs=d.RenderSettings
 fx=rs.PostEffects
 fx.BeginChange(R.Render.RenderContent.ChangeContexts.Program)
 try:
  for p in fx:
   if p.LocalName=='倍率':
    p.Shown=night;p.On=True
    p.SetParameter('multiplier-value',S.Single(.52 if night else 1.0))
   if p.LocalName=='雾气':
    p.Shown=storm or night;p.On=True
    p.SetParameter('start-distance',S.Single(38 if storm else 26))
    p.SetParameter('end-distance',S.Single(100 if storm else 94))
    p.SetParameter('strength',S.Single(.78 if storm else .68))
    p.SetParameter('noise',S.Single(.12 if storm else .01))
    p.SetParameter('color',F(.65,.245,.09,1.) if storm else F(.009,.028,.088,1.))
   if p.LocalName=='高光溢出':
    p.Shown=night;p.On=True
    p.SetParameter('intensity',S.Single(.23))
    p.SetParameter('radius',S.Single(.035))
 finally:fx.EndChange()
 d.RenderSettings=rs



