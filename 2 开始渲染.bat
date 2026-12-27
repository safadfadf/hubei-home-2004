@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist "data\hubei.blend" if not exist "data\parts\hubei.blend.01" (
  type "%~dp0data\text_unzip.txt" 2>nul
  echo Please unzip the whole package first.
  pause
  exit /b 1
)
call "data\find.bat"
if errorlevel 1 (
  type "data\text_nofound.txt"
  pause
  exit /b 1
)
if not exist "data\hubei.blend" "%B%" -b --factory-startup -P "data\whole.py"
if not exist "data\hubei.blend" (
  pause
  exit /b 1
)
type "data\text_menu_render.txt"
if exist "data\times.txt" type "data\times.txt"
echo.
choice /c 12345 /n /m "> "
if errorlevel 5 exit /b 0
set "Q=4k"
if errorlevel 2 set "Q=2k"
if errorlevel 3 set "Q=1080"
if errorlevel 4 set "Q=720"
"%B%" -b "data\hubei.blend" -P "data\render.py" -- render %Q%
echo.
pause
