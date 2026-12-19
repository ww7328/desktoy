#include <windows.h>
#include <objidl.h>
#include <gdiplus.h>

#include "pet_window.h"
#include "util.h"

int WINAPI WinMain(HINSTANCE instance, HINSTANCE, LPSTR, int) {
    SetProcessDPIAware();

    Gdiplus::GdiplusStartupInput startupInput;
    ULONG_PTR token = 0;
    if (Gdiplus::GdiplusStartup(&token, &startupInput, nullptr) != Gdiplus::Ok) {
        MessageBoxW(nullptr, L"GDI+ 初始化失败，程序无法启动。", L"DeskToy", MB_ICONERROR | MB_OK);
        return 1;
    }

    int exitCode = 0;
    {
        PetWindow app;
        if (!app.Create(instance, util::ExeDir())) {
            exitCode = 1;
        } else {
            exitCode = app.Run();
        }
    }

    Gdiplus::GdiplusShutdown(token);
    return exitCode;
}
