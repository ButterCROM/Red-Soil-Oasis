@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
set "model=%~dp003_工程源码\建模脚本\梦想家园（赤壤绿洲）v261220.02.3dm"
set "panel=%~dp003_工程源码\建模脚本\control_panel.py"
if not exist "%model%" goto missing
if not exist "%panel%" goto missing
if not exist "%~dp003_工程源码\建模脚本\config.py" goto missing
if not exist "%~dp003_工程源码\建模脚本\control_panel.py" goto missing
if not exist "%~dp003_工程源码\建模脚本\layer_manager.py" goto missing
if not exist "%~dp003_工程源码\建模脚本\live_ops.py" goto missing
if not exist "%~dp003_工程源码\建模脚本\mod_agriculture.py" goto missing
if not exist "%~dp003_工程源码\建模脚本\mod_core_modules.py" goto missing
if not exist "%~dp003_工程源码\建模脚本\mod_corridors.py" goto missing
if not exist "%~dp003_工程源码\建模脚本\mod_enrichment.py" goto missing
if not exist "%~dp003_工程源码\建模脚本\mod_entrance.py" goto missing
if not exist "%~dp003_工程源码\建模脚本\mod_equipment.py" goto missing
if not exist "%~dp003_工程源码\建模脚本\mod_garden.py" goto missing
if not exist "%~dp003_工程源码\建模脚本\mod_greenhouse.py" goto missing
if not exist "%~dp003_工程源码\建模脚本\mod_habitat.py" goto missing
if not exist "%~dp003_工程源码\建模脚本\mod_legs.py" goto missing
if not exist "%~dp003_工程源码\建模脚本\mod_survey.py" goto missing
if not exist "%~dp003_工程源码\建模脚本\mod_terrain.py" goto missing
if not exist "%~dp003_工程源码\建模脚本\mod_utilities.py" goto missing
if not exist "%~dp003_工程源码\建模脚本\preview_layout.py" goto missing
if not exist "%~dp003_工程源码\建模脚本\run_final_test.py" goto missing
if not exist "%~dp003_工程源码\建模脚本\run_stage2.py" goto missing
if not exist "%~dp003_工程源码\建模脚本\run_stage3.py" goto missing
if not exist "%~dp003_工程源码\建模脚本\run_stage4_test.py" goto missing
if not exist "%~dp003_工程源码\建模脚本\survey_report.csv" goto missing
set "rhino="
for /f "tokens=2,*" %%A in ('reg.exe query "HKLM\SOFTWARE\McNeel\Rhinoceros\9.0\Install" /v ExePath /reg:64 2^>nul') do if /i "%%A"=="REG_SZ" set "rhino=%%B"
if not exist "%rhino%" set "rhino=%ProgramFiles%\Rhino 9\System\Rhino.exe"
if not exist "%rhino%" goto norhino
if /i "%~1"=="--check" (
 echo OK "%model%"
 echo OK "%panel%"
 exit /b 0
)
start "" "%rhino%" /nosplash /runscript="_-ScriptEditor _Run ""%panel%""" "%model%"
if errorlevel 1 goto norhino
exit /b 0
:missing
echo 项目文件不完整。请完整解压一键启动包或完整工程，保留目录结构。
goto failed
:norhino
echo 请安装或修复 Windows 版 Rhino 9。
:failed
if /i not "%~1"=="--check" pause
exit /b 1
