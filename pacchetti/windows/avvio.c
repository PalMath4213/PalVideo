/* PalVideo.exe: avvia python\pythonw.exe con palvideo.py. */
#include <windows.h>
#include <wchar.h>
int WINAPI wWinMain(HINSTANCE i, HINSTANCE p, PWSTR argomenti, int m) {
    static wchar_t qui[4096], t[4200], comando[36000];
    GetModuleFileNameW(NULL, qui, 4096);
    *wcsrchr(qui, L'\\') = 0;
    swprintf(t, 4200, L"%ls\\librerie", qui);
    SetEnvironmentVariableW(L"PYTHONPATH", t);
    SetEnvironmentVariableW(L"PYTHONNOUSERSITE", L"1");
    SetEnvironmentVariableW(L"PYTHONUTF8", L"1");
    swprintf(t, 4200, L"%ls\\librerie\\certifi\\cacert.pem", qui);
    SetEnvironmentVariableW(L"SSL_CERT_FILE", t);
    swprintf(comando, 36000, L"\"%ls\\python\\pythonw.exe\" \"%ls\\palvideo.py\" %ls", qui, qui, argomenti);
    STARTUPINFOW s = {sizeof s};
    PROCESS_INFORMATION pi;
    if (!CreateProcessW(NULL, comando, NULL, NULL, FALSE, 0, NULL, qui, &s, &pi)) {
        MessageBoxW(NULL, L"PalVideo non si avvia: reinstallalo.", L"PalVideo", MB_ICONERROR);
        return 1;
    }
    AllowSetForegroundWindow(pi.dwProcessId);
    return 0;
}
