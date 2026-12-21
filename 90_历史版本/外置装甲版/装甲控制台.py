#! python 3
"""从 Rhino 脚本编辑器运行。使用当前模型旁的工程脚本。"""
from pathlib import Path
import Rhino,runpy,scriptcontext
doc=globals().get('__rhino_doc__',scriptcontext.doc)
if not doc or not doc.Layers.FindName('08_外置防护装甲'):
    raise RuntimeError('请先打开赤壤绿洲外置装甲版 3dm')
runpy.run_path(str(Path(__file__).resolve().parents[2]/'03_工程源码'/'建模脚本'/'control_panel.py'),init_globals={'__rhino_doc__':doc})
