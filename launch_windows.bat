@echo off
setlocal EnableDelayedExpansion
title DorukLauncher

:: Bat dosyasının bulunduğu tam dizine geç
cd /d "%~dp0"

:: 1. Önce bu klasördeki gömülü runtime var mı kontrol et
if exist "runtime\python.exe" (
    start "" "runtime\pythonw.exe" main.py
    exit
)
if exist "%~dp0runtime\python.exe" (
    start "" "%~dp0runtime\pythonw.exe" main.py
    exit
)

:: 2. Gömülü yoksa sistemdeki python'u dene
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
    start "" !PY!w main.py 2>nul || start "" !PY! main.py
    exit
)

:: 3. Hiçbiri yoksa kullanıcıya net hata göster
cls
echo ========================================================
echo               DORUK LAUNCHER
echo ========================================================
echo.
echo [!] HATA: Python veya runtime klasoru bulunamadi!
echo.
echo Lutfen indirdiginiz 'DorukLauncher_Windows.zip' arsivini 
echo sag tiklayip 'Tumunu Ayikla' diyerek bir klasore cikartin
echo ve icindeki 'DorukLauncher.exe' ile calistirin.
echo.
pause
