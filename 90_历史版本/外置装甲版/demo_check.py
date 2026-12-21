from pathlib import Path
import json,runpy,time
import Rhino as R
d=__rhino_doc__
base=Path(__file__).parent
root=base.parents[1]/'03_工程源码'/'建模脚本'
ops=runpy.run_path(str(root/'live_ops.py'),init_globals={'__rhino_doc__':d})
cap=runpy.run_path(str(base/'capture.py'),init_globals={'__rhino_doc__':d})['capture']
times=[]
def call(action,key,mode):
    tic=time.perf_counter()
    answer=ops[action](key)
    assert answer['ok'],answer
    d.Views.ActiveView.Redraw()
    dt=time.perf_counter()-tic
    assert d.Strings.GetValue('Armor.State')==mode
    visible=[l for l in d.Layers if l.FullPath.startswith('08_外置防护装甲::') and l.Name in ('open','half','closed') and l.IsVisible]
    assert len(visible)==4 and all(l.Name==mode for l in visible)
    if action=='set_weather':assert d.Strings.GetValue('Orbit.Weather')==key
    times.append(dict(action=action,key=key,mode=mode,seconds=answer['seconds'],including_redraw=dt))
def run():
    for weather,mode in [('solar_storm','closed'),('night','half'),('dust_storm','closed'),('day','open')]:
        call('set_weather',weather,mode)
    for j in range(3):
        for mode in ('half','closed','open'):
            call('set_armor_state',mode,mode)
            if j==2:
                for view in ('V19','V5','V17','V15'):
                    cap(view,2048,1152)
    (base/'timing.json').write_text(json.dumps(times,ensure_ascii=False,indent=2),encoding='utf8')
    print('max total',max(t['including_redraw'] for t in times))
