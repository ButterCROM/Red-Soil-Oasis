@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
set "rhino="
set "model="
for /f "tokens=2,*" %%A in ('reg.exe query "HKLM\SOFTWARE\McNeel\Rhinoceros\9.0\Install" /v ExePath /reg:64 2^>nul') do if /i "%%A"=="REG_SZ" set "rhino=%%B"
if not exist "%rhino%" set "rhino=%ProgramFiles%\Rhino 9\System\Rhino.exe"
if not exist "%rhino%" goto missing
for %%F in ("%~dp0*v261220.02.3dm") do if exist "%%~fF" set "model=%%~fF"
if not defined model goto missing
if not exist "%~dp0control_panel.py" goto missing
if not exist "%~dp0survey_report.csv" goto missing
if /i "%~1"=="--check" (
    echo Rhino 9 and project files found.
    exit /b 0
)
start "" "%rhino%" /nosplash /runscript="_-ScriptEditor _R ""%~dp0control_panel.py""" "%model%"
exit /b %errorlevel%
:missing
echo 请完整解压，确认已安装 Rhino 9，或按 README 手动打开。
if /i not "%~1"=="--check" pause
exit /b 1
