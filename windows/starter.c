// Kleine EXE mit Symbol: startet programm\pythonw.exe programm\start.pyw
#include <windows.h>
#include <shlwapi.h>
#include <wchar.h>

int WINAPI wWinMain(HINSTANCE h, HINSTANCE v, PWSTR args, int zeigen) {
    static wchar_t ordner[32768], exe[32768], befehl[32768];
    GetModuleFileNameW(NULL, ordner, 32768);
    wchar_t *ende = wcsrchr(ordner, L'\\');
    if (ende) *ende = 0;
    _snwprintf(exe, 32767, L"%ls\\programm\\pythonw.exe", ordner);
    _snwprintf(befehl, 32767, L"\"%ls\" \"%ls\\programm\\start.pyw\" %ls", exe, ordner, args);
    STARTUPINFOW si = { sizeof si };
    PROCESS_INFORMATION pi;
    if (!CreateProcessW(exe, befehl, NULL, NULL, FALSE, 0, NULL, NULL, &si, &pi)) {
        MessageBoxW(NULL,
            L"\x041D\x0435 \x043D\x0430\x0439\x0434\x0435\x043D\x0430 \x043F\x0430\x043F\x043A\x0430 \x00ABprogramm\x00BB. "
            L"\x0421\x043A\x043E\x043F\x0438\x0440\x0443\x0439\x0442\x0435 \x043F\x0430\x043F\x043A\x0443 \x0446\x0435\x043B\x0438\x043A\x043E\x043C.",
            L"Video", MB_ICONERROR);
        return 1;
    }
    AllowSetForegroundWindow(pi.dwProcessId);
    WaitForInputIdle(pi.hProcess, 30000);   // Sanduhr, bis das Fenster da ist
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    return 0;
}
