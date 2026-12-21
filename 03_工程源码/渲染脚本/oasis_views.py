import Rhino as R, Rhino.Geometry as G, System as S, math,os,random,clr
from System.Drawing import Color as C
from Rhino.Display import Color4f as F
import scriptcontext as sc, time
d=globals().get("__rhino_doc__",sc.doc)
D=R.DocObjects
assert d.Name in ('赤壤绿洲_v261221.01.3dm','赤壤绿洲_v261221.01_Rhino8.3dm'), '请选择 v261221.01 展示模型'
v=d.Views.ActiveView
vp=v.ActiveViewport
def mode(name):
 vp.DisplayMode=next(x for x in R.Display.DisplayModeDescription.GetDisplayModes() if x.EnglishName==name)
def pose(state):
 for l in d.Layers:
  if l.FullPath.startswith('08_外置防护装甲::') and l.Name in ['open','half','closed']:
   l.IsVisible=l.Name==state
   l.SetPersistentVisibility(l.Name==state)
 d.Strings.SetString('Armor.State',state)
def view(eye,target,lens,parallel=False):
 vp.ChangeToPerspectiveProjection(True,lens)
 vp.SetCameraLocations(G.Point3d(*target),G.Point3d(*eye))
 vp.CameraUp=G.Vector3d.ZAxis
 vp.Camera35mmLensLength=lens
 if parallel:vp.ChangeToParallelProjection(True)
 for attr in ('ConstructionPlaneGrid','ConstructionPlaneAxes','WorldAxes'):
  if hasattr(vp,attr):setattr(vp,attr,False)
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
  li=d.Layers.FindByFullPath('07_施工坐标',-1)
  aux=d.Layers.FindByFullPath('07_施工坐标::轴网与答辩标记',-1)
  assert li>=0 and aux>=0
  storekey=('OASIS/dots',d.RuntimeSerialNumber)
  if key=='10':
   d.Layers[li].IsVisible=True
   d.Layers[aux].IsVisible=True
   if storekey not in sc.sticky:
    sc.sticky[storekey]=[o.Id for o in d.Objects.FindByLayer(d.Layers[li]) if isinstance(o.Geometry,G.TextDot) and not o.IsHidden]
    for uid in sc.sticky[storekey]:d.Objects.Hide(uid,True)
  else:
   for uid in sc.sticky.pop(storekey,[]):d.Objects.Show(uid,True)
   d.Layers[aux].IsVisible=False
   d.Layers[aux].SetPersistentVisibility(False)
   d.Layers[li].IsVisible=False
  pose('closed' if key in ('06b','09b') else 'half' if key=='09a' else 'open')
  env('night' if key=='09a' else 'storm' if key=='09b' else 'day')
  view(*cams[key])
 finally:
  d.Views.RedrawEnabled=True;v.Redraw()
def blue():
 rm=next((r for r in d.RenderEnvironments if r.Name=='Oasis.Blue'),None)
 if rm is None:
  rm=R.Render.RenderContent.Create(d,R.Render.ContentUuids.BasicEnvironmentType)
  rm.BeginChange(R.Render.RenderContent.ChangeContexts.Program);rm.Name='Oasis.Blue'
  rm.SetParameter('background-color',F(.044,.113,.233,1.));rm.EndChange()
 sky=d.RenderSettings.Skylight;sky.BeginChange(R.Render.RenderContent.ChangeContexts.Program);sky.CustomEnvironment=rm.Id;sky.CustomEnvironmentOn=True;sky.EndChange()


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



def show(key='01'):
 if d!=R.RhinoDoc.ActiveDoc:raise RuntimeError('请回到对应文档')
 if key not in cams and key not in ('open','half','closed'):raise ValueError(key)
 t=time.perf_counter()
 if key in cams:stage(key)
 else:pose(key);v.Redraw()
 return key,round(time.perf_counter()-t,5)
if __name__=='__main__':
 result,choice=R.Input.RhinoGet.GetString('机位 01 全景 02 俯视 03 支腿 04 门 05 农业 05b 双塔 05c 藻管 06a 开 06b 闭 07 花园 08 客厅 09a 夜 09b 风暴 10 放样，或只换甲 open half closed',True,'01')
 if result==R.Commands.Result.Success:print(show(choice.strip().lower()))


