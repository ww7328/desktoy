#include "util.h"

#include <shlobj.h>

#include <cstdarg>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <mutex>

namespace util {
namespace {

std::wstring g_exeDir;

}  // namespace

std::wstring ExeDir() {
    if (!g_exeDir.empty()) {
        return g_exeDir;
    }
    std::wstring buffer(MAX_PATH, L'\0');
    for (;;) {
        DWORD length = GetModuleFileNameW(nullptr, buffer.data(), static_cast<DWORD>(buffer.size()));
        if (length == 0) {
            return L".";
        }
        if (length < buffer.size()) {
            buffer.resize(length);
            break;
        }
        buffer.resize(buffer.size() * 2);
    }
    std::filesystem::path path(buffer);
    g_exeDir = path.parent_path().wstring();
    return g_exeDir;
}

std::wstring AppDataDir() {
    wchar_t buffer[MAX_PATH] = {};
    if (SUCCEEDED(SHGetFolderPathW(nullptr, CSIDL_APPDATA | CSIDL_FLAG_CREATE, nullptr,
                                   SHGFP_TYPE_CURRENT, buffer))) {
        return (std::filesystem::path(buffer) / L"DeskToy").wstring();
    }
    return (std::filesystem::path(ExeDir()) / L"data").wstring();
}

std::wstring Format(const wchar_t* fmt, ...) {
    wchar_t stack[512];
    va_list args;
    va_start(args, fmt);
    int needed = _vsnwprintf(stack, 511, fmt, args);
    va_end(args);
    if (needed >= 0) {
        return std::wstring(stack, static_cast<size_t>(needed));
    }
    std::wstring buffer(1024, L'\0');
    for (;;) {
        va_start(args, fmt);
        needed = _vsnwprintf(buffer.data(), buffer.size() - 1, fmt, args);
        va_end(args);
        if (needed >= 0) {
            buffer.resize(static_cast<size_t>(needed));
            return buffer;
        }
        buffer.resize(buffer.size() * 2);
    }
}

void Log(const std::wstring& message) {
    OutputDebugStringW((message + L"\n").c_str());

    static std::mutex logMutex;
    std::lock_guard<std::mutex> lock(logMutex);
    try {
        std::filesystem::path dir = AppDataDir();
        std::filesystem::create_directories(dir);
        std::ofstream out(dir / L"desktoy.log", std::ios::app | std::ios::binary);
        if (!out) {
            return;
        }
        SYSTEMTIME st;
        GetLocalTime(&st);
        char timeText[40];
        std::snprintf(timeText, sizeof(timeText), "%04d-%02d-%02d %02d:%02d:%02d ",
                      st.wYear, st.wMonth, st.wDay, st.wHour, st.wMinute, st.wSecond);
        out << timeText;
        int bytes = WideCharToMultiByte(CP_UTF8, 0, message.c_str(), -1, nullptr, 0, nullptr, nullptr);
        if (bytes > 0) {
            std::string utf8(static_cast<size_t>(bytes), '\0');
            WideCharToMultiByte(CP_UTF8, 0, message.c_str(), -1, utf8.data(), bytes, nullptr, nullptr);
            utf8.resize(static_cast<size_t>(bytes - 1));
            out << utf8;
        }
        out << "\n";
    } catch (...) {
        // Logging must never take the app down.
    }
}

}  // namespace util
