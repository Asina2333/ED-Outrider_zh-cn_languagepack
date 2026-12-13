@echo off
setlocal
cd /d "%~dp0"
set "VR=.venv-vr\Scripts\python.exe"
if exist "%VR%" goto menu
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m venv .venv-vr
) else (
  py -3 -m venv .venv-vr
)
if errorlevel 1 goto failed
:menu
echo 1 Connect to running Outrider
echo 2 Start Outrider without desktop overlay + VR
echo 3 Offline test panels
echo 4 Install or update tablet support
echo 5 Diagnostics
choice /c 12345 /n /m "Select 1-5: "
set "MODE=%errorlevel%"
if "%MODE%"=="4" goto tablet
"%VR%" -c "import openvr, PyQt6.QtWidgets" 2>nul
if errorlevel 1 (
  "%VR%" -m pip install -r requirements-vr.txt
  if errorlevel 1 goto failed
)
if "%MODE%"=="5" goto diagnose
if "%MODE%"=="3" goto demo
if "%MODE%"=="2" (
  set "OUTRIDER_NO_OVERLAY_WINDOW=1"
  start "Outrider server" "%ComSpec%" /c launch_outrider.bat
)
"%VR%" -m outrider_vr %*
goto done
:demo
"%VR%" -m outrider_vr --test
goto done
:tablet
"%VR%" -m pip install -r requirements-vr-tablet.txt
if errorlevel 1 goto failed
goto menu
:diagnose
"%VR%" -m outrider_vr --diagnose
pause
exit /b
:done
if not errorlevel 1 exit /b 0
:failed
echo Outrider VR failed. Check Python 3.11-3.14 x64 and the messages above.
pause
exit /b 1
