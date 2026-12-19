#pragma once

#include <windows.h>
#include <objidl.h>
#include <gdiplus.h>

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
    bool Load(HINSTANCE instance, const std::wstring& exeDir);
    HICON LoadTrayIcon(int size) const;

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

private:
    bool LoadState(const std::wstring& name, const int* ids, int idCount, FrameSet& out);
    bool LoadExternal(const std::wstring& name, FrameSet& out);
    bool LoadEmbedded(const int* ids, int idCount, FrameSet& out);
    std::unique_ptr<Gdiplus::Bitmap> LoadFromResource(int id);

    HINSTANCE instance_ = nullptr;
    std::wstring exeDir_;
    FrameSet idle_;
    FrameSet walk_;
    FrameSet sleep_;
    FrameSet pet_;
};
