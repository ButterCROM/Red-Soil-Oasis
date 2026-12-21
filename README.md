# 赤壤绿洲 · Mars Oasis

[Rhino 9](https://github.com/ButterCROM/Red-Soil-Oasis/releases/download/v261221.02/Rhino9.zip) · [Rhino 8](https://github.com/ButterCROM/Red-Soil-Oasis/releases/download/v261221.02/Rhino8.zip) · [答辩 PPTX](https://github.com/ButterCROM/Red-Soil-Oasis/releases/download/v261221.02/Defense.pptx)

![基地鸟瞰](02_答辩成果/正式光追图/01_Hero_Mars_Aerial.png)

## Windows · Rhino 9 一键启动

[下载双启动包](https://github.com/ButterCROM/Red-Soil-Oasis/releases/download/v261221.03/Launchers.zip) · [下载完整公开工程](https://github.com/ButterCROM/Red-Soil-Oasis/releases/download/v261221.03/Complete.zip)

先完整解压到可写文件夹，再在根目录双击对应的 BAT。每次双击会新开一个 Rhino 窗口。首次启动请等待 Python 和面板加载。

| 双击入口 | 打开的模型与控制台 |
| --- | --- |
| 一键启动最终版.bat | v261221.01 最终模型。可切换答辩视角、昼夜、沙尘暴、装甲和半透明显示。 |
| 一键启动参数化演示版.bat | v261220.02 演示模型。保留地形、光伏、气闸等参数控制，首次打开会准备地形。 |

启动器面向 Windows 版 Rhino 9。Rhino 8 用户请直接打开兼容模型。仅下载单独 3DM 时请改用上面的双启动包。若模型已经打开，可在 Rhino 9 的 ScriptEditor 运行 [最终版控制台](03_工程源码/渲染脚本/final_panel.py) 或 [参数化控制台](03_工程源码/建模脚本/control_panel.py)，请与版本对应。使用参数化重建前请另存工作副本。

## 从这里开始

| 目录 | 用途 |
| --- | --- |
| [01 最终模型](01_最终模型/) | 打开 赤壤绿洲_v261221.01.3dm。Rhino 8 用户选 _Rhino8 版。两张 PNG 和模型放在一起。 |
| [02 答辩成果](02_答辩成果/) | [图文手册](02_答辩成果/全闪光点手册/赤壤绿洲_全闪光点与答辩总手册.md) · [14 张光追图](02_答辩成果/正式光追图/) · [9 张半透明图](02_答辩成果/半透明效果图/) |
| [03 工程源码](03_工程源码/) | [参数化演示](03_工程源码/建模脚本/) · [放样坐标](03_工程源码/放样坐标/) · [渲染脚本](03_工程源码/渲染脚本/) |
| [90 历史版本](90_历史版本/) | 气闸、起居厅、外置装甲、反应堆。反应堆总装含独立的 09_反应堆 图层，需单独打开。 |
| [99 交付备份](99_交付备份/) | 下载整包或分项附件。 |

请完整解压后使用。版本 v261221.03 增加了两个启动入口，模型沿用 v261221.01。GitHub 自动生成的源码压缩包不含全部大文件，请优先选完整公开工程。

在 Rhino 9 的 ScriptEditor 运行 [oasis_views.py](03_工程源码/渲染脚本/oasis_views.py)，输入 01 恢复总览，05c 进入微藻管阵，10 查看坐标。请用可写副本试验模型生成脚本，它们会改动场景和同目录文件。旧版启动器配套建模脚本目录内的 v261220.02 模型。

在 Windows 安装 Python 3、Pillow 和 python-pptx 后，运行 [build_ppt.py](03_工程源码/build_ppt.py) 可重建演示稿。手册、配图和坐标数据请保持相对位置。
