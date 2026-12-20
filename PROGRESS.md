## 已完成
- [v261220.02 模型](梦想家园（赤壤绿洲）v261220.02.3dm) 已在 Rhino 9 保存并读回，保留 v261220.01 原件。详见[项目计划](PLAN.md)及[操作与验收](赤壤绿洲｜答辩操作与验收.md)。
- `config.py`、`run_stage2.py`、`mod_core_modules.py`、`mod_habitat.py` 生成主楼三层、屋顶星空客厅、旋梯与西翼餐厨、卧室和卫浴。
- `mod_corridors.py`、`mod_greenhouse.py` 生成五段连廊、贯通入口和齐平的穹顶中央平台。`mod_entrance.py` 生成砌阶、折梯与货台。
- `mod_enrichment.py`、`mod_utilities.py`、`mod_survey.py` 更新光伏双塔、制砖工坊、道路管线和放样。`live_ops.py`、`control_panel.py` 联动双塔分步收展与 19 个视角。

## 当前状态
- 22 个 Python 文件语法通过。`run_stage4_test.py` 通过，`run_final_test.py` 三轮回归通过。验收时含 426 个有效对象，57 个放样点含 34 根支腿。
- 分享版保存时双塔已收盘，折梯、货台、工坊为静态展示，东北双棚与北花园沿用原设计。

## 下一步起点
- 确认双塔是否需要在现有三种离散姿态之外增加连续收展演示。先收盘再缩臂的顺序已定。

## 关键约束与避坑
- 模型、脚本和 CSV 均在当前仓库根目录。
- 组员直接使用 Rhino 9 内置 Python 3，无需 MCP。
- 保持米制、七个项目图层、射线贴地、单页面板、双向通行和花园拆装。局部重算 ≤3 秒，MCP 往返另计。
- 核心区半径 18 米，东西净距按方向分开。东穹顶平台高于培养区 0.61 米。货梯需避开 LEG-18。双塔倾角 20°、单侧缩回 2.40 米为副本参数。
- `run_stage3.py` 正式装配和两个测试会改场景与 CSV，只在副本运行。运行 `control_panel.py` 可重新打开控制台。

## 验收命令
- 根目录 PowerShell 运行 `git diff --check`、`git status -s`。下列计数应为 57、34。
```powershell
$r = Import-Csv -LiteralPath .\survey_report.csv -Encoding UTF8
$r.Count
($r | Where-Object { $_.编号 -like 'LEG-*' }).Count
```
- Rhino 9 MCP 的 `run_python` 只读编译，预期 22 个文件通过。
`from pathlib import Path; root = Path(__rhino_doc__.Path).parent; print(root, len([compile(p.read_bytes(), str(p), "exec") for p in root.glob("*.py")]), __rhino_doc__.Modified)`
