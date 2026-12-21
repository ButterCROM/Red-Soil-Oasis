# 赤壤绿洲 · Mars Oasis

[下载完整公开工程](https://github.com/ButterCROM/Red-Soil-Oasis/releases/download/v261221.02/Complete.zip) · [Rhino 9](https://github.com/ButterCROM/Red-Soil-Oasis/releases/download/v261221.02/Rhino9.zip) · [Rhino 8](https://github.com/ButterCROM/Red-Soil-Oasis/releases/download/v261221.02/Rhino8.zip) · [答辩 PPTX](https://github.com/ButterCROM/Red-Soil-Oasis/releases/download/v261221.02/Defense.pptx)

![基地鸟瞰](02_答辩成果/正式光追图/01_Hero_Mars_Aerial.png)

## 从这里开始

| 目录 | 用途 |
| --- | --- |
| [01 最终模型](01_最终模型/) | 打开 赤壤绿洲_v261221.01.3dm。Rhino 8 用户选 _Rhino8 版。两张 PNG 和模型放在一起。 |
| [02 答辩成果](02_答辩成果/) | [图文手册](02_答辩成果/全闪光点手册/赤壤绿洲_全闪光点与答辩总手册.md) · [14 张光追图](02_答辩成果/正式光追图/) · [9 张半透明图](02_答辩成果/半透明效果图/) |
| [03 工程源码](03_工程源码/) | [参数化演示](03_工程源码/建模脚本/) · [放样坐标](03_工程源码/放样坐标/) · [渲染脚本](03_工程源码/渲染脚本/) |
| [90 历史版本](90_历史版本/) | 气闸、起居厅、外置装甲、反应堆。反应堆总装含独立的 09_反应堆 图层，需单独打开。 |
| [99 交付备份](99_交付备份/) | 下载整包或分项附件。 |

请完整解压后使用。版本 v261221.02 整理了目录和脚本路径，模型沿用 v261221.01。GitHub 自动生成的源码压缩包不含全部大文件，请优先选完整公开工程。

在 Rhino 9 的 ScriptEditor 运行 [oasis_views.py](03_工程源码/渲染脚本/oasis_views.py)，输入 01 恢复总览，05c 进入微藻管阵，10 查看坐标。请用可写副本试验模型生成脚本，它们会改动场景和同目录文件。旧版启动器配套建模脚本目录内的 v261220.02 模型。

在 Windows 安装 Python 3、Pillow 和 python-pptx 后，运行 [build_ppt.py](03_工程源码/build_ppt.py) 可重建演示稿。手册、配图和坐标数据请保持相对位置。
