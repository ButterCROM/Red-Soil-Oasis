"""Rhino 9 | 打开单页非模态面板。按钮和 MCP 均走 live_ops 的文档级状态。"""
import runpy
from pathlib import Path
import Rhino as R
import Rhino.Geometry as G
import scriptcontext as sc
import Eto.Forms as ui
import Eto.Drawing as draw

doc=globals().get("__rhino_doc__",sc.doc)
ops=runpy.run_path(str(Path(__file__).with_name("live_ops.py")),init_globals={"__rhino_doc__":doc})
session=ops["session"]
cache=session+("panel",)
names={None:"常规","power":"电力","water":"水循环","nutrient":"营养液"}


def show():
    previous=sc.sticky.get(cache)
    if previous is not None:
        previous.Close()
    form=ui.Form()
    form.Title="赤壤绿洲   /   答辩控制台"
    form.Resizable=False
    form.ShowInTaskbar=False
    form.Topmost=False
    form.Padding=draw.Padding(14)
    layout=ui.DynamicLayout()
    layout.DefaultSpacing=draw.Size(6,6)
    labels={}
    buttons=[]
    def label(text,size=10,accent=False,height=22):
        item=ui.Label()
        item.Text=text
        item.Font=draw.Font("Microsoft YaHei UI",float(size))
        item.Height=height
        item.Width=324
        if accent:
            item.TextColor=draw.Color.FromArgb(184,85,32)
        layout.AddRow(item)
        return item
    def row(*items):
        strip=ui.DynamicLayout()
        strip.DefaultSpacing=draw.Size(6,0)
        strip.BeginHorizontal()
        for caption,fn in items:
            b=ui.Button()
            b.Text=caption
            b.Width=(324-6*(len(items)-1))//len(items)
            b.Height=30
            b.Click+=lambda sender,e,action=fn: action()
            strip.Add(b)
            buttons.append(b)
        strip.EndHorizontal()
        layout.AddRow(strip)
    def refresh():
        try:
            s=ops["status"]()
            labels["base"].Text="{}  ·  {}  /  {} 根支腿  /  {} 个放样点".format(
                "火星" if s["scene"]=="mars" else "极地","夜间" if s["night"] else "白昼",s["legs"],s["points"])
            labels["amp"].Text="地形振幅    {:.2f} m     花园{}   ·   {}".format(
                s["amp"],"已安装" if s["garden"] else "已拆下",s["door"])
            labels["flow"].Text="设施管线    "+names[s["highlight"]]+"      光伏塔    "+s["solar"]
            if "armor" in labels:
                state=doc.Strings.GetValue("Armor.State")
                weather=doc.Strings.GetValue("Orbit.Weather")
                sky={"day":"白昼","night":"夜间","dust_storm":"沙尘暴","solar_storm":"太阳风暴"}
                labels["armor"].Text="外置装甲    "+ops["armor_modes"].get(state,"待切换")+"     /     "+sky.get(weather,"")
            last=s["last"]
            if last:
                labels["log"].Text=("完成" if last["ok"] else "未执行")+"   %.4f s\n"%last["seconds"]+last["summary"]
        except Exception as exc:
            labels["log"].Text="已暂停  "+str(exc)
    def dispatch(name,*args):
        try:
            result=ops[name](*args)
            refresh()
            return result
        except Exception as exc:
            labels["log"].Text=str(exc)
            raise
    def call(caption,name,*args):
        return caption,lambda:dispatch(name,*args)
    def toggle(caption,fn,field):
        def change():
            try:
                dispatch(fn,not ops["status"]()[field])
            except Exception as exc:
                labels["log"].Text="已暂停  "+str(exc)
        return caption,change
    def view(i):
        try:
            s=ops["status"]()
        except Exception as exc:
            labels["log"].Text="已暂停  "+str(exc)
            return
        if i==3 and not s["garden"]:
            labels["log"].Text="请先装回地球记忆花园"
            return
        ops["assembly"]["camera"](doc,i)
        doc.Views.Redraw()
    label("赤壤绿洲    /    MARS",14,True,32)
    label(doc.Name,9)
    labels["base"]=label("")
    labels["amp"]=label("",10,True)
    row(*(call(str(a)+" m","set_terrain_slope",a) for a in (1.2,1.6,2.0)))
    row(toggle("拆装花园","set_garden_installed","garden"),toggle("昼夜切换","toggle_night_warm_lights","night"))
    def named_view(caption,name):
        def restore_view():
            try:
                ops["sync"]()
                i=doc.NamedViews.FindByName(name)
                if i<0 or not doc.NamedViews.Restore(i,doc.Views.ActiveView.ActiveViewport):
                    raise ValueError("无法恢复视图 "+name)
                doc.Views.Redraw()
            except Exception as exc:
                labels["log"].Text=str(exc)
        return caption,restore_view
    if doc.Layers.FindName("08_核心舱内饰"):
        row(named_view("起居厅","View_Interior_Lounge"),call("白昼","set_weather","day"),
            call("夜间","set_weather","night"),call("沙尘暴","set_weather","dust_storm"))
    if doc.Layers.FindByFullPath(ops["armor_root"],-1)>=0:
        labels["armor"]=label("外置装甲",10,True)
        row(call("采光","set_armor_state","open"),call("半掩","set_armor_state","half"),
            call("全封","set_armor_state","closed"),call("太阳风暴","set_weather","solar_storm"))
        row(named_view("V19 穹顶","V19_仰望穹顶"),named_view("V5 双棚","V5_东北农业"),
            named_view("V17 连廊","V17_双层连廊"),named_view("V15 客厅","V15_星空客厅"))
    labels["flow"]=label("",10,True)
    row(*(call(names[k],"toggle_utility_highlight",k) for k in ("power","water","nutrient",None)))
    row(call("开盘","set_solar","展开"),call("收盘 / 伸臂","set_solar","收盘"),
        call("缩臂停放","set_solar","停放"),("看双塔",lambda:view(5)))
    label("南气闸    切换内外门前请先密闭",10,True)
    row(*(call(k,"set_airlock",k) for k in ("外门","密闭","内门","参观")))
    label("参观视角",10,True)
    row(*((name,lambda i=i:view(i)) for i,name in enumerate(("全景","南门","主轴","树下"))))
    row(("双棚",lambda:view(4)),("制砖",lambda:view(6)),call("极地","switch_scene","polar"),call("火星","switch_scene","mars"))
    locations=ui.DropDown()
    locations.DataStore=[v[0].split("_",1)[1] for v in ops["config"].VIEWS]
    locations.SelectedIndex=0
    locations.Width=324
    locations.SelectedIndexChanged+=lambda sender,e:view(locations.SelectedIndex) if locations.SelectedIndex>=0 else None
    layout.AddRow(locations)
    labels["log"]=label("已连接",9,False,53)
    row(call("恢复默认  ·  火星白昼","reset_default"))
    form.Content=layout
    def closed(sender,e):
        for k in ("panel","dispatch","refresh"):
            sc.sticky.pop(session+(k,),None)
    form.Closed+=closed
    sc.sticky[cache]=form
    sc.sticky[session+("refresh",)]=refresh
    sc.sticky[session+("dispatch",)]=dispatch
    form.Owner=R.UI.RhinoEtoApp.MainWindow
    refresh()
    form.Show()
    owner=form.Owner
    if owner and owner.Width>form.Width:
        screen=ui.Screen.PrimaryScreen.WorkingArea
        x=owner.Location.X+owner.Width+6
        if x+form.Width>screen.Right:
            x=owner.Location.X+max(8,owner.Width-form.Width-22)
        form.Location=draw.Point(int(x),int(min(screen.Bottom-form.Height-8,owner.Location.Y+102)))
    return form


panel=show()
try:
    preparation_seconds=ops["prepare_presets"]()
except Exception as exc:
    ops["log"]("未预生成展示方案，操作时按需构建。"+str(exc))
