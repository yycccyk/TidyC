@echo off
chcp 65001 >nul
cd /d "%~dp0"

REM Prefer packaged exe (embeds requireAdministrator manifest → UAC)
if exist "dist\TidyC.exe" (
  powershell -NoProfile -Command "Start-Process -FilePath '%~dp0dist\TidyC.exe' -Verb RunAs"
  exit /b 0
)
if exist "dist\Custodian.exe" (
  powershell -NoProfile -Command "Start-Process -FilePath '%~dp0dist\Custodian.exe' -Verb RunAs"
  exit /b 0
)

REM Fallback to source launch (.venv or system Python)
set "PYTHONPATH=%~dp0src;%PYTHONPATH%"

if exist ".venv\Scripts\pythonw.exe" (
  powershell -NoProfile -Command "Start-Process -FilePath '%~dp0.venv\Scripts\pythonw.exe' -ArgumentList '-m custodian' -WorkingDirectory '%~dp0' -Verb RunAs"
  exit /b 0
)

echo 未找到 dist\TidyC.exe 或 .venv，正在尝试使用系统 Python 从源码启动...
powershell -NoProfile -Command "Start-Process -FilePath 'python' -ArgumentList '-m custodian' -WorkingDirectory '%~dp0' -Verb RunAs"
if errorlevel 1 pause
