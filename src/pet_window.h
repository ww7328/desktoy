#pragma once

#include <windows.h>
#include <objidl.h>
#include <shellapi.h>
#include <gdiplus.h>

#include <chrono>
#include <memory>
#include <random>
#include <string>

#include "assets.h"
#include "state.h"

enum class AnimState {
    Idle,
    Walk,
    Sleep,
    Pet,
    Special,
};

class PetWindow {
public:
    ~PetWindow();

    bool Create(HINSTANCE instance, const std::wstring& exeDir);
    int Run();

private:
    static LRESULT CALLBACK WndProc(HWND hwnd, UINT message, WPARAM wParam, LPARAM lParam);
    LRESULT HandleMessage(UINT message, WPARAM wParam, LPARAM lParam);

    void CreateCanvas();
    void ReleaseCanvas();
    void CreateFont();
    void Render();
    void Tick();
    void SetAnim(AnimState state);
    void AdvanceFrames(double dt);
    void UpdateBehavior(double dt);
    bool MoveWalk(double dt);
    void ApplyDecay(double dt);
    void BeginWalk();
    void Pet();
    void Feed();
    void ToggleSleep();
    void TouchInteraction();
    bool PlaySpecial(const std::wstring& id, const wchar_t* bubble, double frameSeconds,
                     double duration);
    bool MaybePlayIdleAction();
    bool UpdateReminders(double dt);
    void ToggleReminders();
    bool IsNightNow() const;
    void ToggleTopmost();
    void ToggleVisible();
    void SetSkin(const std::wstring& skinId);
    void ShowTrayMenu();
    void ShowPetMenu();
    void HandleCommand(int command);
    void AddTray();
    void RemoveTray();
    void SaveNow();
    void ClampWindowToWorkArea();
    void Say(const wchar_t* text, double seconds = 2.2);
    const FrameSet& FramesFor(AnimState state) const;
    RECT WorkArea() const;
    double RandomRange(double low, double high);
    int Scale(int value) const;

    HINSTANCE instance_ = nullptr;
    HWND hwnd_ = nullptr;
    HICON trayIcon_ = nullptr;
    bool trayAdded_ = false;
    NOTIFYICONDATAW trayData_{};

    Assets assets_;
    PetSave save_;
    std::wstring savePath_;
    std::wstring exeDir_;
    std::wstring skin_ = L"skin_a";

    int dpi_ = 96;
    double scale_ = 1.0;
    int windowWidth_ = 180;
    int windowHeight_ = 180;

    HDC memoryDc_ = nullptr;
    HBITMAP dib_ = nullptr;
    HBITMAP oldBitmap_ = nullptr;
    void* dibBits_ = nullptr;
    std::unique_ptr<Gdiplus::Bitmap> canvas_;
    std::unique_ptr<Gdiplus::Font> font_;

    double hunger_ = 80.0;
    double energy_ = 70.0;
    double mood_ = 75.0;
    AnimState anim_ = AnimState::Idle;
    bool topmost_ = true;
    bool visible_ = true;

    int frame_ = 0;
    double frameClock_ = 0.0;
    double behaviorTimer_ = 4.0;
    double reactionTimer_ = 0.0;
    double specialTimer_ = 0.0;
    double specialFrameSeconds_ = 0.16;
    std::wstring specialId_;
    double reminderTimer_ = 900.0;
    double reminderInterval_ = 900.0;
    double idleThreshold_ = 300.0;
    int reminderIndex_ = 0;
    bool remindersPaused_ = false;
    std::wstring testAction_;
    double testActionTimer_ = -1.0;
    int direction_ = 1;
    double walkTargetX_ = 0.0;

    bool dragging_ = false;
    POINT dragStart_{};
    RECT dragWindow_{};

    std::wstring bubble_;
    std::chrono::steady_clock::time_point bubbleUntil_{};
    std::chrono::steady_clock::time_point lastTick_{};
    std::chrono::steady_clock::time_point lastInteraction_{};

    std::mt19937 rng_{std::random_device{}()};
    bool quitting_ = false;
};
