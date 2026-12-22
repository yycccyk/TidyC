@echo off
chcp 65001 >nul
cd /d "%~dp0"

REM Prefer packaged exe (embeds requireAdministrator manifest → UAC)
if exist "dist\Custodian.exe" (
  powershell -NoProfile -Command "Start-Process -FilePath '%~dp0dist\Custodian.exe' -Verb RunAs"
  exit /b 0
)
if exist "dist\CustodianApp.exe" (
  powershell -NoProfile -Command "Start-Process -FilePath '%~dp0dist\CustodianApp.exe' -Verb RunAs"
  exit /b 0
)

if exist ".venv\Scripts\pythonw.exe" (
  powershell -NoProfile -Command "Start-Process -FilePath '%~dp0.venv\Scripts\pythonw.exe' -ArgumentList '-m custodian' -WorkingDirectory '%~dp0' -Verb RunAs"
  exit /b 0
)

echo 未找到 dist\Custodian.exe 或 .venv，正在尝试系统 Python...
powershell -NoProfile -Command "Start-Process -FilePath 'python' -ArgumentList '-m custodian' -WorkingDirectory '%~dp0' -Verb RunAs"
if errorlevel 1 pause
