#include "assets.h"

#include <objbase.h>

#include <filesystem>
#include <vector>

#include "resource.h"
#include "util.h"

namespace {

const int kIdleIds[] = {IDR_IDLE_00, IDR_IDLE_01, IDR_IDLE_02, IDR_IDLE_03,
                        IDR_IDLE_04, IDR_IDLE_05, IDR_IDLE_06, IDR_IDLE_07};
const int kWalkIds[] = {IDR_WALK_00, IDR_WALK_01, IDR_WALK_02, IDR_WALK_03,
                        IDR_WALK_04, IDR_WALK_05, IDR_WALK_06, IDR_WALK_07};
const int kSleepIds[] = {IDR_SLEEP_00, IDR_SLEEP_01, IDR_SLEEP_02,
                         IDR_SLEEP_03, IDR_SLEEP_04, IDR_SLEEP_05};
const int kPetIds[] = {IDR_PET_00, IDR_PET_01, IDR_PET_02,
                       IDR_PET_03, IDR_PET_04, IDR_PET_05};

template <size_t N>
int ArraySize(const int (&)[N]) {
    return static_cast<int>(N);
}

}  // namespace

bool Assets::Load(HINSTANCE instance, const std::wstring& exeDir) {
    instance_ = instance;
    exeDir_ = exeDir;
    bool ok = true;
    ok = LoadState(L"idle", kIdleIds, ArraySize(kIdleIds), idle_) && ok;
    ok = LoadState(L"walk", kWalkIds, ArraySize(kWalkIds), walk_) && ok;
    ok = LoadState(L"sleep", kSleepIds, ArraySize(kSleepIds), sleep_) && ok;
    ok = LoadState(L"pet", kPetIds, ArraySize(kPetIds), pet_) && ok;
    return ok;
}

bool Assets::LoadState(const std::wstring& name, const int* ids, int idCount, FrameSet& out) {
    out.frames.clear();
    if (LoadExternal(name, out)) {
        util::Log(util::Format(L"assets: %s frames from disk: %zu", name.c_str(), out.frames.size()));
        return true;
    }
    if (LoadEmbedded(ids, idCount, out)) {
        util::Log(util::Format(L"assets: %s frames from embedded resources: %zu", name.c_str(),
                               out.frames.size()));
        return true;
    }
    util::Log(util::Format(L"assets: no frames found for %s", name.c_str()));
    return false;
}

bool Assets::LoadExternal(const std::wstring& name, FrameSet& out) {
    namespace fs = std::filesystem;
    fs::path dir = fs::path(exeDir_) / L"assets" / L"frames" / name;
    std::error_code ec;
    if (!fs::is_directory(dir, ec)) {
        return false;
    }
    for (int i = 0; i < 64; ++i) {
        wchar_t file[32];
        _snwprintf(file, 31, L"frame_%02d.png", i);
        fs::path path = dir / file;
        if (!fs::is_regular_file(path, ec)) {
            if (i == 0) {
                return false;
            }
            break;
        }
        auto bitmap = std::make_unique<Gdiplus::Bitmap>(path.c_str(), FALSE);
        if (bitmap->GetLastStatus() != Gdiplus::Ok || bitmap->GetWidth() == 0) {
            util::Log(util::Format(L"assets: failed to decode %s", path.c_str()));
            break;
        }
        out.frames.push_back(std::move(bitmap));
    }
    return !out.frames.empty();
}

bool Assets::LoadEmbedded(const int* ids, int idCount, FrameSet& out) {
    for (int i = 0; i < idCount; ++i) {
        auto bitmap = LoadFromResource(ids[i]);
        if (!bitmap) {
            continue;
        }
        out.frames.push_back(std::move(bitmap));
    }
    return !out.frames.empty();
}

std::unique_ptr<Gdiplus::Bitmap> Assets::LoadFromResource(int id) {
    HRSRC resource = FindResourceW(instance_, MAKEINTRESOURCEW(id), RT_RCDATA);
    if (!resource) {
        return nullptr;
    }
    HGLOBAL loaded = LoadResource(instance_, resource);
    DWORD size = SizeofResource(instance_, resource);
    void* data = loaded ? LockResource(loaded) : nullptr;
    if (!data || size == 0) {
        return nullptr;
    }

    HGLOBAL memory = GlobalAlloc(GMEM_MOVEABLE, size);
    if (!memory) {
        return nullptr;
    }
    void* target = GlobalLock(memory);
    if (!target) {
        GlobalFree(memory);
        return nullptr;
    }
    memcpy(target, data, size);
    GlobalUnlock(memory);

    IStream* stream = nullptr;
    if (FAILED(CreateStreamOnHGlobal(memory, TRUE, &stream)) || !stream) {
        GlobalFree(memory);
        return nullptr;
    }

    auto raw = std::make_unique<Gdiplus::Bitmap>(stream, FALSE);
    std::unique_ptr<Gdiplus::Bitmap> result;
    if (raw->GetLastStatus() == Gdiplus::Ok && raw->GetWidth() > 0) {
        Gdiplus::Bitmap* clone =
            raw->Clone(0, 0, static_cast<INT>(raw->GetWidth()), static_cast<INT>(raw->GetHeight()),
                       PixelFormat32bppARGB);
        if (clone && clone->GetLastStatus() == Gdiplus::Ok) {
            result.reset(clone);
        } else {
            delete clone;
        }
    }
    stream->Release();
    return result;
}

HICON Assets::LoadTrayIcon(int size) const {
    HICON icon = static_cast<HICON>(LoadImageW(instance_, MAKEINTRESOURCEW(IDI_APP_ICON), IMAGE_ICON,
                                               size, size, LR_DEFAULTCOLOR | LR_SHARED));
    if (!icon) {
        icon = LoadIconW(nullptr, IDI_APPLICATION);
    }
    return icon;
}
