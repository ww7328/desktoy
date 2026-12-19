#pragma once

#include <windows.h>
#include <objidl.h>
#include <gdiplus.h>

#include <filesystem>
#include <map>
#include <memory>
#include <string>
#include <vector>

struct FrameSet {
    std::vector<std::unique_ptr<Gdiplus::Bitmap>> frames;

    bool empty() const {
        return frames.empty();
    }
};

class Assets {
public:
    bool Load(HINSTANCE instance, const std::wstring& exeDir, const std::wstring& skinId);
    HICON LoadTrayIcon(int size) const;

    const std::wstring& skin() const {
        return skin_;
    }

    const FrameSet& idle() const {
        return idle_;
    }
    const FrameSet& walk() const {
        return walk_;
    }
    const FrameSet& sleep() const {
        return sleep_;
    }
    const FrameSet& pet() const {
        return pet_;
    }
    const FrameSet& action(const std::wstring& id) const {
        auto it = extra_.find(id);
        return it == extra_.end() ? idle_ : it->second;
    }
    bool hasAction(const std::wstring& id) const {
        auto it = extra_.find(id);
        return it != extra_.end() && !it->second.empty();
    }

private:
    bool LoadState(const std::wstring& name, const int* ids, int idCount, FrameSet& out);
    bool LoadExtra(const std::wstring& name, const int* ids, int idCount);
    bool LoadExternalFrame(const std::filesystem::path& dir, int index,
                           std::unique_ptr<Gdiplus::Bitmap>& out);
    bool LoadEmbedded(const int* ids, int idCount, FrameSet& out);
    std::unique_ptr<Gdiplus::Bitmap> LoadFromResource(int id);

    HINSTANCE instance_ = nullptr;
    std::wstring exeDir_;
    std::wstring skin_ = L"skin_a";
    FrameSet idle_;
    FrameSet walk_;
    FrameSet sleep_;
    FrameSet pet_;
    std::map<std::wstring, FrameSet> extra_;
};
