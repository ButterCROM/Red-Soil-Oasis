#! python 3
# -*- coding: utf-8 -*-
"""Rhino 9 final presentation controls. No scene rebuild and no automatic save."""
from pathlib import Path
import runpy
import Rhino as R
import scriptcontext as sc
import Eto.Forms as ui
import Eto.Drawing as draw

doc = R.RhinoDoc.ActiveDoc
source = Path(__file__).resolve().with_name('oasis_views.py')
keys = (
    (('基地全景','01'), ('场地俯视','02'), ('支腿连廊','03')),
    (('南气闸','04'), ('生态农业','05'), ('光伏双塔','05b')),
    (('微藻管阵','05c'), ('记忆花园','07'), ('星空客厅','08')),
    (('展开对照','06a'), ('闭合对照','06b'), ('放样坐标','10')),
)
def launch():
    if not doc or doc.Name not in ('赤壤绿洲_v261221.01.3dm','赤壤绿洲_v261221.01_Rhino8.3dm'):
        raise RuntimeError('请等待 v261221.01 模型打开后，再运行 final_panel.py。')
    ops = runpy.run_path(str(source),init_globals={'__rhino_doc__':doc})
    cache = ('oasis.final.panel',doc.RuntimeSerialNumber)
    previous = sc.sticky.get(cache)
    if previous is not None:
        previous.Close()
    form = ui.Form()
    form.Title = '赤壤绿洲  /  最终版控制台'
    form.Padding = draw.Padding(16)
    form.Resizable = False
    form.ShowInTaskbar = False
    layout = ui.DynamicLayout()
    layout.DefaultSpacing = draw.Size(6,6)
    def label(caption,accent=True):
        item = ui.Label()
        item.Width = 342
        item.Height = 25
        item.Text = caption
        item.Font = draw.Font('Microsoft YaHei UI',10.0)
        if accent:
            item.TextColor = draw.Color.FromArgb(187,89,40)
        layout.AddRow(item)
        return item
    def invoke(caption,key):
        try:
            current = R.RhinoDoc.ActiveDoc
            if current is None or current.RuntimeSerialNumber != doc.RuntimeSerialNumber:
                raise RuntimeError('请切回启动控制台时打开的模型。')
            active = doc.Views.ActiveView
            env = ops['show'].__globals__
            env.update(v=active,vp=active.ActiveViewport)
            if key in ('Ghosted','Rendered','Shaded'):
                ops['mode'](key)
                active.Redraw()
            else:
                ops['show'](key)
            status.Text = '当前操作   /   ' + caption
        except Exception as exc:
            status.Text = '操作未完成，请查看 Rhino 命令行。'
            R.RhinoApp.WriteLine(str(exc))
    def row(entries):
        line = ui.DynamicLayout()
        line.DefaultSpacing = draw.Size(6,0)
        line.BeginHorizontal()
        for caption,key in entries:
            button = ui.Button()
            button.Text = caption
            button.Width = 110
            button.Height = 32
            button.Click += lambda sender,e,c=caption,k=key: invoke(c,k)
            line.Add(button)
        line.EndHorizontal()
        layout.AddRow(line)
    label('MARS OASIS    /    v261221.01')
    label('答辩视角    ·    切换机位时同步场景')
    for line in keys:
        row(line)
    label('昼夜与天气    ·    切换至对应全景')
    row((('白昼全景','01'),('火星夜景','09a'),('沙尘暴','09b')))
    label('外置装甲    ·    保持当前机位')
    row((('展开','open'),('半掩','half'),('全封','closed')))
    label('显示模式')
    row((('半透明','Ghosted'),('着色','Shaded'),('渲染显示','Rendered')))
    status = label('已连接    /    保留当前场景',False)
    form.Content = layout
    form.Owner = R.UI.RhinoEtoApp.MainWindow
    def closed(sender,event):
        sc.sticky.pop(cache,None)
    form.Closed += closed
    form.Show()
    sc.sticky[cache] = form
    R.RhinoApp.WriteLine('赤壤绿洲最终版控制台已打开。')
    return form

panel = launch()
