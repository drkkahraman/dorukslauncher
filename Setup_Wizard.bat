@echo off
setlocal EnableDelayedExpansion
title DorukLauncher Kurulum Sihirbazi

cd /d "%~dp0"

if exist "runtime\python.exe" (
    start "" "runtime\pythonw.exe" setup_wizard_windows.py
    exit
)
if exist "%~dp0runtime\python.exe" (
    start "" "%~dp0runtime\pythonw.exe" setup_wizard_windows.py
    exit
)

set "PY="
where python >nul 2>&1
if !errorlevel! equ 0 (
    set "PY=python"
) else (
    where py >nul 2>&1
    if !errorlevel! equ 0 (
        set "PY=py"
    )
)

if defined PY (
    start "" !PY!w setup_wizard_windows.py 2>nul || start "" !PY! setup_wizard_windows.py
    exit
)

cls
echo ========================================================
echo       DORUK LAUNCHER SETUP WIZARD
echo ========================================================
echo.
echo [!] HATA: Python veya runtime klasoru bulunamadi!
echo Lutfen 'DorukLauncher_Windows.zip' dosyasini disari cikarin
echo ve icindeki 'DorukLauncher.exe' ile calistirin.
echo.
pause
