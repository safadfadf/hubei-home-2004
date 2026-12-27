@echo off
set "B="
if exist "data\blender_path.txt" set /p B=<"data\blender_path.txt"
if defined B if exist "%B%" exit /b 0
set "B="
if exist "%ProgramFiles%\Blender Foundation\Blender 5.2\blender.exe" set "B=%ProgramFiles%\Blender Foundation\Blender 5.2\blender.exe"
if defined B exit /b 0
for /d %%D in ("blender-5*") do if exist "%%~D\blender.exe" set "B=%%~D\blender.exe"
if defined B exit /b 0
for /d %%D in ("%ProgramFiles%\Blender Foundation\Blender 5.*") do if exist "%%~D\blender.exe" set "B=%%~D\blender.exe"
if defined B exit /b 0
if exist "%ProgramFiles(x86)%\Steam\steamapps\common\Blender\blender.exe" set "B=%ProgramFiles(x86)%\Steam\steamapps\common\Blender\blender.exe"
if defined B exit /b 0
for /f "delims=" %%P in ('where blender.exe 2^>nul') do if not defined B set "B=%%P"
if defined B exit /b 0
type "data\text_noblender.txt"
set /p B="> "
set B=%B:"=%
if not exist "%B%" exit /b 1
>"data\blender_path.txt" echo %B%
exit /b 0
