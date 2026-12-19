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

#define ACTION_IDS(prefix) \
    {IDR_##prefix##_00, IDR_##prefix##_01, IDR_##prefix##_02, \
     IDR_##prefix##_03, IDR_##prefix##_04, IDR_##prefix##_05}

const int kDanceChineseIds[] = ACTION_IDS(DANCE_CHINESE);
const int kDanceIndianIds[] = ACTION_IDS(DANCE_INDIAN);
const int kDanceSwordIds[] = ACTION_IDS(DANCE_SWORD);
const int kDanceGymIds[] = ACTION_IDS(DANCE_GYM);
const int kDanceEnergeticIds[] = ACTION_IDS(DANCE_ENERGETIC);
const int kDancePoleIds[] = ACTION_IDS(DANCE_POLE);
const int kEmotionAngryIds[] = ACTION_IDS(EMOTION_ANGRY);
const int kEmotionFearIds[] = ACTION_IDS(EMOTION_FEAR);
const int kEmotionCheekyIds[] = ACTION_IDS(EMOTION_CHEEKY);
const int kEmotionDisgustIds[] = ACTION_IDS(EMOTION_DISGUST);
const int kEmotionSpoiledIds[] = ACTION_IDS(EMOTION_SPOILED);
const int kRemindDrinkIds[] = ACTION_IDS(REMIND_DRINK);
const int kRemindToiletIds[] = ACTION_IDS(REMIND_TOILET);
const int kRemindMoveIds[] = ACTION_IDS(REMIND_MOVE);

template <size_t N>
int ArraySize(const int (&)[N]) {
    return static_cast<int>(N);
}

}  // namespace

bool Assets::Load(HINSTANCE instance, const std::wstring& exeDir, const std::wstring& skinId) {
    instance_ = instance;
    exeDir_ = exeDir;
    skin_ = skinId == L"skin_b" ? L"skin_b" : L"skin_a";
    idle_.frames.clear();
    walk_.frames.clear();
    sleep_.frames.clear();
    pet_.frames.clear();
    extra_.clear();

    bool ok = true;
    ok = LoadState(L"idle", kIdleIds, ArraySize(kIdleIds), idle_) && ok;
    ok = LoadState(L"walk", kWalkIds, ArraySize(kWalkIds), walk_) && ok;
    ok = LoadState(L"sleep", kSleepIds, ArraySize(kSleepIds), sleep_) && ok;
    ok = LoadState(L"pet", kPetIds, ArraySize(kPetIds), pet_) && ok;

    // Extended actions are optional: missing external frames fall back to the
    // embedded copies, and a completely missing set simply falls back to idle.
    LoadExtra(L"dance_chinese", kDanceChineseIds, ArraySize(kDanceChineseIds));
    LoadExtra(L"dance_indian", kDanceIndianIds, ArraySize(kDanceIndianIds));
    LoadExtra(L"dance_sword", kDanceSwordIds, ArraySize(kDanceSwordIds));
    LoadExtra(L"dance_gym", kDanceGymIds, ArraySize(kDanceGymIds));
    LoadExtra(L"dance_energetic", kDanceEnergeticIds, ArraySize(kDanceEnergeticIds));
    LoadExtra(L"dance_pole", kDancePoleIds, ArraySize(kDancePoleIds));
    LoadExtra(L"emotion_angry", kEmotionAngryIds, ArraySize(kEmotionAngryIds));
    LoadExtra(L"emotion_fear", kEmotionFearIds, ArraySize(kEmotionFearIds));
    LoadExtra(L"emotion_cheeky", kEmotionCheekyIds, ArraySize(kEmotionCheekyIds));
    LoadExtra(L"emotion_disgust", kEmotionDisgustIds, ArraySize(kEmotionDisgustIds));
    LoadExtra(L"emotion_spoiled", kEmotionSpoiledIds, ArraySize(kEmotionSpoiledIds));
    LoadExtra(L"remind_drink", kRemindDrinkIds, ArraySize(kRemindDrinkIds));
    LoadExtra(L"remind_toilet", kRemindToiletIds, ArraySize(kRemindToiletIds));
    LoadExtra(L"remind_move", kRemindMoveIds, ArraySize(kRemindMoveIds));
    return ok;
}

bool Assets::LoadExtra(const std::wstring& name, const int* ids, int idCount) {
    FrameSet set;
    if (!LoadState(name, ids, idCount, set)) {
        return false;
    }
    extra_.emplace(name, std::move(set));
    return true;
}

bool Assets::LoadState(const std::wstring& name, const int* ids, int idCount, FrameSet& out) {
    namespace fs = std::filesystem;
    out.frames.clear();

    // Fallback chain per frame: selected skin -> default skin -> legacy flat
    // directory -> embedded resources. A missing frame in one layer never
    // leaves a white gap as long as a lower layer has it.
    std::vector<fs::path> dirs;
    const fs::path framesDir = fs::path(exeDir_) / L"assets" / L"frames";
    dirs.push_back(framesDir / skin_ / name);
    if (skin_ != L"skin_a") {
        dirs.push_back(framesDir / L"skin_a" / name);
    }
    dirs.push_back(framesDir / name);

    bool usedFallback = false;
    for (int i = 0; i < 64; ++i) {
        std::unique_ptr<Gdiplus::Bitmap> bitmap;
        bool found = false;
        for (size_t d = 0; d < dirs.size() && !found; ++d) {
            if (LoadExternalFrame(dirs[d], i, bitmap)) {
                found = true;
                usedFallback = usedFallback || d > 0;
            }
        }
        if (!found && i < idCount) {
            bitmap = LoadFromResource(ids[i]);
            found = bitmap != nullptr;
            usedFallback = usedFallback || found;
        }
        if (!found) {
            break;
        }
        out.frames.push_back(std::move(bitmap));
    }

    if (out.frames.empty()) {
        util::Log(util::Format(L"assets: no frames found for %s/%s", skin_.c_str(), name.c_str()));
        return false;
    }
    util::Log(util::Format(L"assets: %s/%s frames=%zu fallback=%s", skin_.c_str(), name.c_str(),
                           out.frames.size(), usedFallback ? L"yes" : L"no"));
    return true;
}

bool Assets::LoadExternalFrame(const std::filesystem::path& dir, int index,
                               std::unique_ptr<Gdiplus::Bitmap>& out) {
    namespace fs = std::filesystem;
    std::error_code ec;
    if (!fs::is_directory(dir, ec)) {
        return false;
    }
    wchar_t file[32];
    _snwprintf(file, 31, L"frame_%02d.png", index);
    fs::path path = dir / file;
    if (!fs::is_regular_file(path, ec)) {
        return false;
    }
    auto bitmap = std::make_unique<Gdiplus::Bitmap>(path.c_str(), FALSE);
    if (bitmap->GetLastStatus() != Gdiplus::Ok || bitmap->GetWidth() == 0) {
        util::Log(util::Format(L"assets: failed to decode %s", path.c_str()));
        return false;
    }
    out = std::move(bitmap);
    return true;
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
