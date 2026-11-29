@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0" || goto folder_error
if not exist "logs\." mkdir "logs"
if not exist "logs\." goto folder_error

set "SPS_REPAIR="
if /i "%~1"=="--repair" set "SPS_REPAIR=--repair"
if not exist ".venv\Scripts\python.exe" goto check_missing_venv
".venv\Scripts\python.exe" -c "import sys; raise SystemExit(sys.version_info[:2] != (3,12))" >nul 2>&1
if not errorlevel 1 goto start
goto broken_venv

:check_missing_venv
if not exist ".venv\.sps-installed" goto bootstrap

:broken_venv
if defined SPS_REPAIR goto bootstrap
echo Python ortami bozuk veya uyumsuz. baslat.bat --repair komutunu kullanin.
echo Python ortami bozuk veya uyumsuz.>"logs\bootstrap.log"
goto report_error

:bootstrap
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=false"
set "PYLAUNCHER_ALLOW_INSTALL="
set "PYLAUNCHER_ALWAYS_INSTALL="
py -3.12 -c "import sys; raise SystemExit(sys.version_info[:2] != (3,12))" >nul 2>&1
if not errorlevel 1 goto with_py
set "SPS_PYTHON_DEFAULT="
for /f "usebackq delims=" %%P in (`where.exe python.exe 2^>nul`) do if not defined SPS_PYTHON_DEFAULT set "SPS_PYTHON_DEFAULT=%%P"
if not defined SPS_PYTHON_DEFAULT goto with_uv_lookup
if /i "%SPS_PYTHON_DEFAULT%"=="%LOCALAPPDATA%\Microsoft\WindowsApps\python.exe" goto with_uv_lookup
"%SPS_PYTHON_DEFAULT%" -c "import sys; raise SystemExit(sys.version_info[:2] != (3,12))" >nul 2>&1
if not errorlevel 1 goto with_python

:with_uv_lookup
set "SPS_PYTHON312="
for /f "usebackq delims=" %%P in (`uv python find --offline 3.12 2^>nul`) do set "SPS_PYTHON312=%%P"
if not defined SPS_PYTHON312 goto python_missing
"%SPS_PYTHON312%" -c "import sys; raise SystemExit(sys.version_info[:2] != (3,12))" >nul 2>&1
if errorlevel 1 goto python_missing
"%SPS_PYTHON312%" -m venv ".venv" >"logs\bootstrap.log" 2>&1
goto venv_result

:with_py
py -3.12 -m venv ".venv" >"logs\bootstrap.log" 2>&1
goto venv_result

:with_python
"%SPS_PYTHON_DEFAULT%" -m venv ".venv" >"logs\bootstrap.log" 2>&1
goto venv_result

:venv_result
if errorlevel 1 goto venv_error
goto start

:python_missing
echo Python 3.12 bulunamadi. 64-bit Python 3.12'yi python.org adresinden kurun.
echo Python 3.12 bulunamadi.>"logs\bootstrap.log"
goto report_error

:venv_error
set "SPS_EXIT=%ERRORLEVEL%"
echo Python ortami olusturulamadi. Hata kodu %SPS_EXIT%. logs\bootstrap.log dosyasini inceleyin.
goto report_error

:start
".venv\Scripts\python.exe" "tools\windows_launcher.py" %SPS_REPAIR%
if errorlevel 1 goto report_error
exit /b 0

:report_error
echo Ayrintilar icin logs\bootstrap.log ve logs\launcher.log dosyalarini inceleyin.
if not defined SPS_NO_PAUSE pause
exit /b 1

:folder_error
echo Proje klasoru veya logs dizini acilamadi.
if not defined SPS_NO_PAUSE pause
exit /b 1

