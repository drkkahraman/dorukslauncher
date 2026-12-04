#include <windows.h>
#include <stdio.h>
#include <stdlib.h>

int WINAPI WinMain(HINSTANCE hInstance, HINSTANCE hPrevInstance, LPSTR lpCmdLine, int nCmdShow) {
    char curDir[MAX_PATH];
    GetModuleFileNameA(NULL, curDir, MAX_PATH);
    char *lastSlash = strrchr(curDir, '\\');
    if (lastSlash) {
        *lastSlash = '\0';
    }
    SetCurrentDirectoryA(curDir);

    // 1. Oncelik: Paket icindeki gomulu runtime/pythonw.exe
    char embeddedPy[MAX_PATH];
    snprintf(embeddedPy, sizeof(embeddedPy), "%s\\runtime\\pythonw.exe", curDir);

    char cmdBuf[3072];

    if (GetFileAttributesA(embeddedPy) != INVALID_FILE_ATTRIBUTES) {
        snprintf(cmdBuf, sizeof(cmdBuf), "\"%s\" main.py", embeddedPy);
    } else {
        // 2. Oncelik: Sistemdeki Python veya otomatik yonlendirme
        const char *fallback = "cmd.exe /c \"where python >nul 2>&1 && (python -c \"import PyQt6, minecraft_launcher_lib, requests\" >nul 2>&1 || python -m pip install --quiet PyQt6 minecraft-launcher-lib requests) && start /b pythonw.exe main.py || (where py >nul 2>&1 && (py -c \"import PyQt6, minecraft_launcher_lib, requests\" >nul 2>&1 || py -m pip install --quiet PyQt6 minecraft-launcher-lib requests) && start /b pyw.exe main.py) || (mshta \"javascript:alert('DorukLauncher calismak icin Python gerektirir! runtime klasorunu silmeyin veya python.org adresinden Python yukleyin.');close();\")\"";
        strncpy(cmdBuf, fallback, sizeof(cmdBuf));
    }

    STARTUPINFOA si;
    PROCESS_INFORMATION pi;
    ZeroMemory(&si, sizeof(si));
    si.cb = sizeof(si);
    si.dwFlags = STARTF_USESHOWWINDOW;
    si.wShowWindow = SW_HIDE;
    ZeroMemory(&pi, sizeof(pi));

    if (CreateProcessA(NULL, cmdBuf, NULL, NULL, FALSE, CREATE_NO_WINDOW, NULL, curDir, &si, &pi)) {
        CloseHandle(pi.hProcess);
        CloseHandle(pi.hThread);
        return 0;
    }

    return 1;
}
