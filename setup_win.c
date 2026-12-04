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

    const char *cmd = "cmd.exe /c \"where python >nul 2>&1 && (python -c \"import PyQt6\" >nul 2>&1 || python -m pip install --quiet PyQt6) && start /b pythonw.exe setup_wizard_windows.py || (where py >nul 2>&1 && (py -c \"import PyQt6\" >nul 2>&1 || py -m pip install --quiet PyQt6) && start /b pyw.exe setup_wizard_windows.py) || (mshta \"javascript:alert('Kurulum Sihirbazi icin Python 3 gereklidir! Lutfen python.org adresinden Python yukleyin.');close();\")\"";

    STARTUPINFOA si;
    PROCESS_INFORMATION pi;
    ZeroMemory(&si, sizeof(si));
    si.cb = sizeof(si);
    si.dwFlags = STARTF_USESHOWWINDOW;
    si.wShowWindow = SW_HIDE;
    ZeroMemory(&pi, sizeof(pi));

    char cmdBuf[2048];
    strncpy(cmdBuf, cmd, sizeof(cmdBuf));

    if (CreateProcessA(NULL, cmdBuf, NULL, NULL, FALSE, CREATE_NO_WINDOW, NULL, curDir, &si, &pi)) {
        CloseHandle(pi.hProcess);
        CloseHandle(pi.hThread);
        return 0;
    }

    return 1;
}
