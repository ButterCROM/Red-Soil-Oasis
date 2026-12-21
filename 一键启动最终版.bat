@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
set "model=%~dp001_最终模型\赤壤绿洲_v261221.01.3dm"
set "panel=%~dp003_工程源码\渲染脚本\final_panel.py"
if not exist "%model%" goto missing
if not exist "%panel%" goto missing
if not exist "%~dp001_最终模型\hematite.png" goto missing
if not exist "%~dp001_最终模型\regolith.png" goto missing
if not exist "%~dp003_工程源码\渲染脚本\oasis_views.py" goto missing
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
