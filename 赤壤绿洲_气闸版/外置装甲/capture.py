import Rhino as R
from System.Drawing import Color,Size
from System.Drawing.Imaging import ImageFormat
from pathlib import Path
d=__rhino_doc__
folder=Path(__file__).parent
def capture(view,width=1680,height=945,mode='Shaded',tag=None):
    nv=next((i,v.Name) for i,v in enumerate(d.NamedViews) if v.Name.startswith(view+'_'))
    v=d.Views.ActiveView;vp=v.ActiveViewport
    assert d.NamedViews.Restore(nv[0],vp)
    vp.ConstructionGridVisible=False;vp.ConstructionAxesVisible=False;vp.WorldAxesVisible=False
    att=R.Display.DisplayModeDescription.FindByName(mode).DisplayAttributes
    att.ShowMeshEdges=False;att.ShowMeshNakedEdges=False;att.ShowMeshNonmanifoldEdges=False
    att.ShowEdges=False
    att.MeshSpecificAttributes.ShowMeshWires=False
    att.ShowLights=False
    att.FrontFlatShaded=False
    att.AmbientLightingColor=Color.FromArgb(27,32,42) if view=='V19' else Color.FromArgb(60,63,67)
    att.ShadowsOn=False
    att.ShadowIntensity=34
    sky=((31,56,83),(129,165,185)) if view=='V19' else ((108,137,160),(250,185,136)) if view=='V15' else ((153,130,123),(247,190,143))
    att.SetFill(*[Color.FromArgb(*c) for c in sky])
    bmp=v.CaptureToBitmap(Size(width,height),att)
    file=folder/(nv[1]+'_'+(tag or d.Strings.GetValue('Armor.State'))+'.png')
    bmp.Save(str(file),ImageFormat.Png);bmp.Dispose()
    print(file.name,vp.Camera35mmLensLength)
