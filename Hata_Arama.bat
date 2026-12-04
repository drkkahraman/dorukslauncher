@echo off
chcp 65001 >nul
title DorukLauncher Hata Yakalayici
cls
echo ========================================================
echo        DORUK LAUNCHER (Windows Kontrol & Hata Raporu)
echo ========================================================
echo.

set DIR=%~dp0
cd /d "%DIR%"

echo [*] Calisma dizini: %DIR%
echo [*] Gömülü Python kontrol ediliyor...

if exist "%DIR%runtime\python.exe" (
    echo [✓] Gömülü runtime bulundu!
    echo [*] Arayuz calistiriliyor... Lutfen bekleyin...
    echo.
    "%DIR%runtime\python.exe" main.py
    echo.
    echo ========================================================
    echo Program kapandi veya bir hata olustu. Hata kodu: %errorlevel%
    echo ========================================================
    pause
    exit /b
)

echo [!] runtime klasoru bulunamadi! Sistem Python aranıyor...
where python >nul 2>&1
if %errorlevel% equ 0 (
    python main.py
    pause
    exit /b
)

echo [HATA] Ne gomulu runtime ne de sistemde Python bulunamadi!
pause
