# 赤壤绿洲 · Mars Oasis

从气闸进入火星基地，沿微藻管阵走向记忆花园。项目用 Rhino 模型展示六人居住空间、光伏供能与风暴装甲如何协同工作。

![黄金时刻鸟瞰](final_package/assets/01_Hero_Mars_Aerial.png)

## 课程答辩版 · v261221.01

| 内容 | GitHub Release |
| --- | --- |
| 完整项目 · 含以下全部内容 | [下载 Complete.zip](https://github.com/ButterCROM/Red-Soil-Oasis/releases/download/v261221.01/Complete.zip) |
| Rhino 8 模型与贴图 | [下载 Rhino8.zip](https://github.com/ButterCROM/Red-Soil-Oasis/releases/download/v261221.01/Rhino8.zip) |
| Rhino 9 模型与贴图 | [下载 Rhino9.zip](https://github.com/ButterCROM/Red-Soil-Oasis/releases/download/v261221.01/Rhino9.zip) |
| 15 页答辩汇报 · 含逐页演讲者备注 | [下载 Defense.pptx](https://github.com/ButterCROM/Red-Soil-Oasis/releases/download/v261221.01/Defense.pptx) |
| 答辩手册 · 含配图、坐标与试算表 | [下载 Handbook.zip](https://github.com/ButterCROM/Red-Soil-Oasis/releases/download/v261221.01/Handbook.zip) |
| 14 张 1920 × 1080 渲染图 | [下载 Gallery.zip](https://github.com/ButterCROM/Red-Soil-Oasis/releases/download/v261221.01/Gallery.zip) |
| 全部 Python 源码与配套数据 | [下载 Source.zip](https://github.com/ButterCROM/Red-Soil-Oasis/releases/download/v261221.01/Source.zip) |

手机可直接[在线读手册](final_package/赤壤绿洲_全闪光点与答辩总手册.md)或[浏览原图](final_package/assets/)。只看答辩请下载 Defense.pptx，在 PowerPoint 备注窗格查看讲稿。

解压模型包，保留两张 PNG 与 3DM 在同一目录。用对应版本的 Rhino 打开黄金时刻模型。完整包的 models 目录包含两个版本。要切换视角，请在 Rhino 9 的 ScriptEditor 中运行 [oasis_views.py](final_package/oasis_views.py)。请在副本上试验脚本。

[构建汇报](final_package/build_ppt.py)需要 Python 3、Pillow 与 python-pptx，另请下载手册包，将 assets 和 data 放在脚本同目录。赤壤绿洲_气闸版目录包含各模块开发脚本。

## 参数化演示版 · v261220.02

下方启动器和控制台配套仓库根目录的早期模型。GitHub 的 Code → Download ZIP 仅下载仓库内容，黄金时刻模型和 PPTX 请使用上表。

![基地全景，左下为起降坪和制砖工坊，东侧为双翼光伏塔](答辩视图/v261220.02/V1_全景鸟瞰.png)

## 第一次打开

1. 从仓库首页选择 **Code → Download ZIP**，完整解压到有写入权限的本地文件夹。不要在压缩包里直接运行。
2. **Windows 已安装 Rhino 9** 时，双击 `启动赤壤绿洲.cmd`，打开模型和答辩控制台。模型已经打开时请用下方手动方法，避免开两份。
3. 点 **开盘** 展开双塔，点气闸 **参观** 查看南北通道。

> **恢复默认前请先另存修改。** 点击 **恢复默认** 会重建场景并覆盖本地放样表，回到标准全景。

只看模型可以直接打开 [3DM 文件](梦想家园（赤壤绿洲）v261220.02.3dm)。没有 Rhino 时可直接浏览 [21 张演示图](答辩视图/v261220.02/)。

### 手动打开控制台

在 Rhino 9 打开上述 3DM，输入 `ScriptEditor`，打开同目录的 [control_panel.py](control_panel.py)，用内置 Python 3 执行。无需安装 Codex、MCP 或独立 Python。等待面板完成地形预生成。

想在 Rhino 工具栏长期保留入口，可以将[按钮宏](控制台按钮宏.txt)全文复制到自定义按钮的左键命令中。宏从当前模型所在目录运行控制台。请只使用可信的项目副本。参见 [McNeel 的脚本宏说明](https://developer.rhino3d.com/guides/scripting/scripting-python/)。

## 三条演示路线

| 生活空间 | 生态农场 | 能源系统 |
| --- | --- | --- |
| ![客厅](答辩视图/v261220.02/V14_影音客厅.png) | ![培养架](答辩视图/v261220.02/V13_穹顶中央.png) | ![双塔](答辩视图/v261220.02/V6_双翼光伏塔.png) |
| 南门、餐厨、卧室、影音厅、星空客厅 | 二层东西步道、穹顶中央、仰望骨架 | 开盘、收盘、缩臂停放 |

- **双塔**在展开与停放之间必须经过“收盘 / 伸臂”。分享版保存时已经收盘，可直接开盘或缩臂。
- **气闸**的内外门切换须先密闭。分享版保存时处于“外门”模式。
- **展示范围**包括 19 个命名视图。双塔分步切换，折梯、货台和制砖工坊为静态展示。

## 小组协作

- [操作与验收](赤壤绿洲｜答辩操作与验收.md) · [设计计划](PLAN.md) · [项目进度](PROGRESS.md) · [规划图](规划图/) · [放样表](survey_report.csv)
- 保持 3DM、全部 22 个 Python 脚本和 CSV 同目录。关闭正在独占 CSV 的表格程序后再操作面板。
- 每人用自己的工作副本，修改前先同步。3DM 是二进制文件，同一时间建议只由一人负责更新。改脚本后同步提交与之匹配的模型和放样表。
- `run_stage3.py`、`run_stage4_test.py`、`run_final_test.py` 会修改场景或 CSV。只在测试副本运行。日常参观只需打开控制台。
- 此版本用于课程设计与答辩展示。

## 贡献者

- [@ButterCROM](https://github.com/ButterCROM)
