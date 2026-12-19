#pragma once

#include <windows.h>
#include <string>

namespace util {

std::wstring ExeDir();
std::wstring AppDataDir();
std::wstring Format(const wchar_t* fmt, ...);
void Log(const std::wstring& message);

}  // namespace util
