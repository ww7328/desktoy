#include "pet_window.h"

#include <shellapi.h>

#include <algorithm>
#include <cmath>
#include <ctime>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>

#include "resource.h"
#include "util.h"

namespace {

constexpr UINT kTickTimer = 1;
constexpr UINT kSaveTimer = 2;
constexpr UINT kTrayMessage = WM_APP + 1;
constexpr int kMenuFeed = 4001;
constexpr int kMenuPet = 4002;
constexpr int kMenuSleep = 4003;
constexpr int kMenuHide = 4004;
constexpr int kMenuExit = 4005;
constexpr int kMenuPauseReminders = 4006;
constexpr int kMenuTrayToggle = 4101;
constexpr int kMenuTrayTopmost = 4102;
constexpr int kMenuTrayExit = 4103;
constexpr int kMenuTrayPauseReminders = 4104;
constexpr int kMenuDanceBase = 4200;
constexpr int kMenuEmotionBase = 4210;
constexpr int kMenuSkinA = 4300;
constexpr int kMenuSkinB = 4301;

struct ActionSpec {
    const wchar_t* id;
    const wchar_t* label;
    const wchar_t* bubble;
    double frameSeconds;
    double duration;
};

const ActionSpec kDances[] = {
    {L"dance_chinese", L"中国古典舞", L"Water sleeves~", 0.14, 3.0},
    {L"dance_indian", L"印度舞", L"Mudra rhythm!", 0.14, 3.0},
    {L"dance_sword", L"舞剑", L"Sword dance!", 0.14, 3.0},
    {L"dance_gym", L"体操", L"Stretch & balance!", 0.14, 3.0},
    {L"dance_energetic", L"劲舞", L"Feel the beat!", 0.12, 2.8},
    {L"dance_pole", L"钢管舞（健身）", L"Pole fitness!", 0.14, 3.0},
};

const ActionSpec kEmotions[] = {
    {L"emotion_angry", L"发脾气", L"Hmph!", 0.18, 2.4},
    {L"emotion_fear", L"恐惧", L"Eek...!", 0.16, 2.4},
    {L"emotion_cheeky", L"嬉皮笑脸", L"Hehe~", 0.18, 2.4},
    {L"emotion_disgust", L"恶心作呕", L"Yuck...", 0.18, 2.4},
    {L"emotion_spoiled", L"顽皮耍赖", L"Nooo~", 0.18, 2.8},
};

const ActionSpec kReminders[] = {
    {L"remind_drink", L"喝水", L"Drink water!", 0.16, 3.0},
    {L"remind_toilet", L"上厕所", L"Restroom break!", 0.16, 3.0},
    {L"remind_move", L"起来活动", L"Stretch time!", 0.16, 3.0},
};

constexpr int kDanceCount = static_cast<int>(sizeof(kDances) / sizeof(kDances[0]));
constexpr int kEmotionCount = static_cast<int>(sizeof(kEmotions) / sizeof(kEmotions[0]));

// Appends the 舞蹈 / 情绪 submenus shared by the pet menu and the tray menu.
void AppendActionSubmenus(HMENU menu, bool enabled) {
    const UINT itemFlags = MF_STRING | (enabled ? 0u : MF_GRAYED);
    HMENU dance = CreatePopupMenu();
    if (dance) {
        for (int i = 0; i < kDanceCount; ++i) {
            AppendMenuW(dance, itemFlags, kMenuDanceBase + i, kDances[i].label);
        }
        AppendMenuW(menu, MF_POPUP | (enabled ? 0u : MF_GRAYED),
                    reinterpret_cast<UINT_PTR>(dance), L"舞蹈");
    }
    HMENU emotion = CreatePopupMenu();
    if (emotion) {
        for (int i = 0; i < kEmotionCount; ++i) {
            AppendMenuW(emotion, itemFlags, kMenuEmotionBase + i, kEmotions[i].label);
        }
        AppendMenuW(menu, MF_POPUP | (enabled ? 0u : MF_GRAYED),
                    reinterpret_cast<UINT_PTR>(emotion), L"情绪");
    }
}

void AppendSkinSubmenu(HMENU menu, const std::wstring& current) {
    HMENU skin = CreatePopupMenu();
    if (!skin) {
        return;
    }
    AppendMenuW(skin, MF_STRING | MFT_RADIOCHECK | (current != L"skin_b" ? MF_CHECKED : 0),
                kMenuSkinA, L"女仆");
    AppendMenuW(skin, MF_STRING | MFT_RADIOCHECK | (current == L"skin_b" ? MF_CHECKED : 0),
                kMenuSkinB, L"旗袍");
    AppendMenuW(menu, MF_POPUP, reinterpret_cast<UINT_PTR>(skin), L"皮肤");
}

const ActionSpec* FindAction(const std::wstring& id) {
    for (const auto& spec : kDances) {
        if (id == spec.id) return &spec;
    }
    for (const auto& spec : kEmotions) {
        if (id == spec.id) return &spec;
    }
    for (const auto& spec : kReminders) {
        if (id == spec.id) return &spec;
    }
    return nullptr;
}

double EnvDouble(const wchar_t* name, double fallback, double low, double high) {
    wchar_t buffer[64] = {};
    DWORD length = GetEnvironmentVariableW(name, buffer, 63);
    if (length == 0) {
        return fallback;
    }
    wchar_t* end = nullptr;
    double value = wcstod(buffer, &end);
    if (end == buffer || !std::isfinite(value)) {
        return fallback;
    }
    return std::max(low, std::min(high, value));
}

constexpr int kLogicalWidth = 180;
constexpr int kLogicalHeight = 180;

double Clamp01To100(double value) {
    return std::max(0.0, std::min(100.0, value));
}

void FillRoundRect(Gdiplus::Graphics& graphics, const Gdiplus::RectF& rect, float radius,
                   Gdiplus::Color color) {
    using namespace Gdiplus;
    GraphicsPath path;
    const float d = radius * 2.0f;
    path.AddArc(rect.X, rect.Y, d, d, 180.0f, 90.0f);
    path.AddArc(rect.GetRight() - d, rect.Y, d, d, 270.0f, 90.0f);
    path.AddArc(rect.GetRight() - d, rect.GetBottom() - d, d, d, 0.0f, 90.0f);
    path.AddArc(rect.X, rect.GetBottom() - d, d, d, 90.0f, 90.0f);
    path.CloseFigure();
    SolidBrush brush(color);
    graphics.FillPath(&brush, &path);
}

}  // namespace

PetWindow::~PetWindow() {
    RemoveTray();
    ReleaseCanvas();
    if (hwnd_ && IsWindow(hwnd_)) {
        DestroyWindow(hwnd_);
        hwnd_ = nullptr;
    }
    if (instance_) {
        UnregisterClassW(L"DeskToyWindowClass", instance_);
    }
}

bool PetWindow::Create(HINSTANCE instance, const std::wstring& exeDir) {
    instance_ = instance;

    HDC screen = GetDC(nullptr);
    dpi_ = screen ? GetDeviceCaps(screen, LOGPIXELSX) : 96;
    if (screen) {
        ReleaseDC(nullptr, screen);
    }
    if (dpi_ <= 0) {
        dpi_ = 96;
    }
    scale_ = static_cast<double>(dpi_) / 96.0;
    windowWidth_ = Scale(kLogicalWidth);
    windowHeight_ = Scale(kLogicalHeight);

    exeDir_ = exeDir;
    savePath_ = state::DefaultPath();
    bool loaded = state::Load(savePath_, save_);
    if (loaded) {
        skin_ = save_.skin == L"skin_b" ? L"skin_b" : L"skin_a";
    }

    if (!assets_.Load(instance_, exeDir_, skin_)) {
        MessageBoxW(nullptr, L"无法加载宠物动画帧。\n请确认 assets\\frames 目录存在，或重新解压完整安装包。",
                    L"DeskToy", MB_ICONERROR | MB_OK);
        return false;
    }

    if (loaded) {
        hunger_ = save_.stats.hunger;
        energy_ = save_.stats.energy;
        mood_ = save_.stats.mood;
        topmost_ = save_.topmost;
        visible_ = save_.visible;
        if (save_.anim == L"sleep" && energy_ < 95.0) {
            anim_ = AnimState::Sleep;
        } else {
            anim_ = AnimState::Idle;
        }

        // Offline decay is intentionally capped so a long absence does not
        // leave the pet at zero on every launch.
        if (save_.lastSaved > 0) {
            std::time_t now = std::time(nullptr);
            double minutes = std::max(0.0, (static_cast<double>(now) - static_cast<double>(save_.lastSaved)) / 60.0);
            minutes = std::min(minutes, 12.0 * 60.0);
            hunger_ -= std::min(35.0, 0.50 * minutes);
            energy_ -= std::min(15.0, 0.05 * minutes);
            mood_ -= std::min(25.0, 0.30 * minutes);
        }
    }
    hunger_ = Clamp01To100(hunger_);
    energy_ = Clamp01To100(energy_);
    mood_ = Clamp01To100(mood_);
    remindersPaused_ = loaded ? save_.remindersPaused : false;
    reminderInterval_ = EnvDouble(L"DESKTOY_REMIND_SECONDS", 900.0, 5.0, 7200.0);
    reminderTimer_ = reminderInterval_;
    idleThreshold_ = EnvDouble(L"DESKTOY_IDLE_SECONDS", 300.0, 5.0, 3600.0);

    wchar_t testAction[64] = {};
    if (GetEnvironmentVariableW(L"DESKTOY_TEST_ACTION", testAction, 63) > 0) {
        testAction_ = testAction;
        testActionTimer_ = 2.5;
    }
    lastInteraction_ = std::chrono::steady_clock::now();
    bubble_.clear();

    WNDCLASSEXW wc{};
    wc.cbSize = sizeof(wc);
    wc.style = CS_HREDRAW | CS_VREDRAW;
    wc.lpfnWndProc = &PetWindow::WndProc;
    wc.hInstance = instance_;
    wc.hIcon = static_cast<HICON>(LoadImageW(instance_, MAKEINTRESOURCEW(IDI_APP_ICON), IMAGE_ICON,
                                             0, 0, LR_DEFAULTCOLOR));
    wc.hCursor = LoadCursorW(nullptr, IDC_HAND);
    wc.lpszClassName = L"DeskToyWindowClass";
    if (!RegisterClassExW(&wc)) {
        util::Log(L"RegisterClassExW failed");
        return false;
    }

    RECT workArea{};
    SystemParametersInfoW(SPI_GETWORKAREA, 0, &workArea, 0);
    int x = workArea.right - windowWidth_ - Scale(28);
    int y = workArea.bottom - windowHeight_ - Scale(10);
    if (loaded && save_.x > -50000 && save_.y > -50000) {
        x = save_.x;
        y = save_.y;
    }

    DWORD exStyle = WS_EX_LAYERED | WS_EX_TOOLWINDOW;
    if (topmost_) {
        exStyle |= WS_EX_TOPMOST;
    }

    hwnd_ = CreateWindowExW(exStyle, L"DeskToyWindowClass", L"DeskToy", WS_POPUP, x, y,
                            windowWidth_, windowHeight_, nullptr, nullptr, instance_, this);
    if (!hwnd_) {
        util::Log(util::Format(L"CreateWindowExW failed: error=%lu", GetLastError()));
        return false;
    }

    ClampWindowToWorkArea();
    CreateCanvas();
    CreateFont();
    AddTray();

    SetTimer(hwnd_, kTickTimer, 33, nullptr);
    SetTimer(hwnd_, kSaveTimer, 20000, nullptr);
    lastTick_ = std::chrono::steady_clock::now();

    ShowWindow(hwnd_, visible_ ? SW_SHOWNOACTIVATE : SW_HIDE);
    SetWindowPos(hwnd_, topmost_ ? HWND_TOPMOST : HWND_NOTOPMOST, 0, 0, 0, 0,
                 SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE);
    Render();
    SaveNow();

    util::Log(util::Format(L"started: %dx%d dpi=%d state=%s visible=%d topmost=%d",
                           windowWidth_, windowHeight_, dpi_, savePath_.c_str(), visible_ ? 1 : 0,
                           topmost_ ? 1 : 0));
    return true;
}

int PetWindow::Run() {
    MSG message{};
    while (GetMessageW(&message, nullptr, 0, 0) > 0) {
        TranslateMessage(&message);
        DispatchMessageW(&message);
    }
    return static_cast<int>(message.wParam);
}

LRESULT CALLBACK PetWindow::WndProc(HWND hwnd, UINT message, WPARAM wParam, LPARAM lParam) {
    if (message == WM_NCCREATE) {
        auto* create = reinterpret_cast<CREATESTRUCTW*>(lParam);
        SetWindowLongPtrW(hwnd, GWLP_USERDATA, reinterpret_cast<LONG_PTR>(create->lpCreateParams));
    }
    auto* self = reinterpret_cast<PetWindow*>(GetWindowLongPtrW(hwnd, GWLP_USERDATA));
    if (self) {
        if (!self->hwnd_) {
            self->hwnd_ = hwnd;
        }
        return self->HandleMessage(message, wParam, lParam);
    }
    return DefWindowProcW(hwnd, message, wParam, lParam);
}

LRESULT PetWindow::HandleMessage(UINT message, WPARAM wParam, LPARAM lParam) {
    switch (message) {
        case WM_MOUSEACTIVATE:
            return MA_NOACTIVATE;
        case WM_ERASEBKGND:
            return 1;
        case WM_SETCURSOR:
            SetCursor(LoadCursorW(nullptr, IDC_HAND));
            return TRUE;
        case WM_LBUTTONDOWN: {
            if (!visible_) {
                return 0;
            }
            TouchInteraction();
            SetCapture(hwnd_);
            dragging_ = false;
            GetCursorPos(&dragStart_);
            GetWindowRect(hwnd_, &dragWindow_);
            return 0;
        }
        case WM_MOUSEMOVE: {
            if (GetCapture() != hwnd_) {
                return 0;
            }
            TouchInteraction();
            POINT point{};
            GetCursorPos(&point);
            int dx = point.x - dragStart_.x;
            int dy = point.y - dragStart_.y;
            if (!dragging_ && (std::abs(dx) > Scale(4) || std::abs(dy) > Scale(4))) {
                dragging_ = true;
            }
            if (dragging_) {
                SetWindowPos(hwnd_, nullptr, dragWindow_.left + dx, dragWindow_.top + dy, 0, 0,
                             SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE);
                direction_ = dx >= 0 ? 1 : -1;
                SetAnim(AnimState::Walk);
                Render();
            }
            return 0;
        }
        case WM_LBUTTONUP: {
            TouchInteraction();
            bool wasDragging = dragging_;
            if (GetCapture() == hwnd_) {
                ReleaseCapture();
            }
            dragging_ = false;
            if (wasDragging) {
                ClampWindowToWorkArea();
                SetAnim(AnimState::Idle);
                behaviorTimer_ = RandomRange(3.0, 7.0);
                SaveNow();
            } else {
                Pet();
            }
            return 0;
        }
        case WM_RBUTTONUP:
            TouchInteraction();
            ShowPetMenu();
            return 0;
        case WM_TIMER:
            if (wParam == kTickTimer) {
                Tick();
                Render();
            } else if (wParam == kSaveTimer) {
                SaveNow();
            }
            return 0;
        case kTrayMessage: {
            UINT event = LOWORD(lParam);
            if (event == WM_RBUTTONUP || event == WM_CONTEXTMENU) {
                ShowTrayMenu();
            } else if (event == WM_LBUTTONDBLCLK) {
                ToggleVisible();
            }
            return 0;
        }
        case WM_DISPLAYCHANGE:
        case WM_SETTINGCHANGE:
            ClampWindowToWorkArea();
            return 0;
        case WM_QUERYENDSESSION:
            SaveNow();
            return TRUE;
        case WM_ENDSESSION:
            if (wParam) {
                SaveNow();
            }
            return 0;
        case WM_CLOSE:
            if (!quitting_) {
                quitting_ = true;
                SaveNow();
                RemoveTray();
                DestroyWindow(hwnd_);
            }
            return 0;
        case WM_DESTROY:
            KillTimer(hwnd_, kTickTimer);
            KillTimer(hwnd_, kSaveTimer);
            RemoveTray();
            hwnd_ = nullptr;
            PostQuitMessage(0);
            return 0;
        default:
            break;
    }
    return DefWindowProcW(hwnd_, message, wParam, lParam);
}

void PetWindow::CreateCanvas() {
    ReleaseCanvas();
    BITMAPINFO info{};
    info.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
    info.bmiHeader.biWidth = windowWidth_;
    info.bmiHeader.biHeight = -windowHeight_;  // top-down
    info.bmiHeader.biPlanes = 1;
    info.bmiHeader.biBitCount = 32;
    info.bmiHeader.biCompression = BI_RGB;

    void* bits = nullptr;
    dib_ = CreateDIBSection(nullptr, &info, DIB_RGB_COLORS, &bits, nullptr, 0);
    if (!dib_ || !bits) {
        util::Log(L"CreateDIBSection failed");
        return;
    }
    dibBits_ = bits;
    memoryDc_ = CreateCompatibleDC(nullptr);
    if (!memoryDc_) {
        util::Log(L"CreateCompatibleDC failed");
        return;
    }
    oldBitmap_ = static_cast<HBITMAP>(SelectObject(memoryDc_, dib_));
    canvas_ = std::make_unique<Gdiplus::Bitmap>(windowWidth_, windowHeight_, windowWidth_ * 4,
                                                PixelFormat32bppPARGB,
                                                static_cast<BYTE*>(dibBits_));
    if (canvas_->GetLastStatus() != Gdiplus::Ok) {
        util::Log(L"GDI+ canvas creation failed");
        canvas_.reset();
    }
}

void PetWindow::ReleaseCanvas() {
    canvas_.reset();
    if (memoryDc_) {
        if (oldBitmap_) {
            SelectObject(memoryDc_, oldBitmap_);
            oldBitmap_ = nullptr;
        }
        DeleteDC(memoryDc_);
        memoryDc_ = nullptr;
    }
    if (dib_) {
        DeleteObject(dib_);
        dib_ = nullptr;
    }
    dibBits_ = nullptr;
}

void PetWindow::CreateFont() {
    font_ = std::make_unique<Gdiplus::Font>(L"Segoe UI", 11.0f, Gdiplus::FontStyleRegular,
                                            Gdiplus::UnitPixel);
    if (font_->GetLastStatus() != Gdiplus::Ok) {
        font_ = std::make_unique<Gdiplus::Font>(Gdiplus::FontFamily::GenericSansSerif(), 11.0f,
                                                Gdiplus::FontStyleRegular, Gdiplus::UnitPixel);
    }
    if (font_->GetLastStatus() != Gdiplus::Ok) {
        font_.reset();
    }
}

void PetWindow::Render() {
    if (!canvas_ || !memoryDc_ || !visible_) {
        return;
    }

    using namespace Gdiplus;
    Graphics graphics(canvas_.get());
    graphics.SetSmoothingMode(SmoothingModeAntiAlias);
    graphics.SetInterpolationMode(InterpolationModeHighQualityBicubic);
    graphics.SetPixelOffsetMode(PixelOffsetModeHalf);
    graphics.SetTextRenderingHint(TextRenderingHintAntiAlias);
    graphics.Clear(Color(0, 0, 0, 0));
    graphics.ScaleTransform(static_cast<REAL>(scale_), static_cast<REAL>(scale_));

    const FrameSet& frames = FramesFor(anim_);
    if (!frames.empty()) {
        int index = frame_ % static_cast<int>(frames.frames.size());
        GraphicsState state = graphics.Save();
        if (anim_ == AnimState::Walk && direction_ < 0) {
            graphics.TranslateTransform(static_cast<REAL>(kLogicalWidth), 0.0f);
            graphics.ScaleTransform(-1.0f, 1.0f);
        }
        graphics.DrawImage(frames.frames[static_cast<size_t>(index)].get(),
                           RectF(20.0f, 4.0f, 140.0f, 140.0f));
        graphics.Restore(state);
    }

    // Status panel: hunger / energy / mood, in this order.
    FillRoundRect(graphics, RectF(24.0f, 141.0f, 132.0f, 34.0f), 8.0f, Color(165, 22, 22, 30));
    const double values[3] = {hunger_, energy_, mood_};
    const Color colors[3] = {Color(255, 242, 153, 74), Color(255, 86, 204, 242),
                             Color(255, 247, 143, 179)};
    for (int i = 0; i < 3; ++i) {
        float y = 148.0f + i * 8.0f;
        FillRoundRect(graphics, RectF(32.0f, y, 116.0f, 4.2f), 2.1f, Color(80, 255, 255, 255));
        float fillWidth = static_cast<float>(116.0 * values[i] / 100.0);
        if (fillWidth > 0.5f) {
            FillRoundRect(graphics, RectF(32.0f, y, fillWidth, 4.2f), 2.1f, colors[i]);
        }
    }

    // Speech bubble is drawn last so it stays legible over the pet.
    auto now = std::chrono::steady_clock::now();
    if (font_ && !bubble_.empty() && now < bubbleUntil_) {
        StringFormat format;
        format.SetAlignment(StringAlignmentCenter);
        format.SetLineAlignment(StringAlignmentCenter);
        RectF layout(0.0f, 0.0f, 400.0f, 80.0f);
        RectF measured;
        graphics.MeasureString(bubble_.c_str(), static_cast<INT>(bubble_.size()), font_.get(),
                               layout, &format, &measured);
        float width = std::min(164.0f, measured.Width + 18.0f);
        float height = 22.0f;
        RectF box((kLogicalWidth - width) / 2.0f, 1.0f, width, height);
        FillRoundRect(graphics, RectF(box.X + 1.0f, box.Y + 2.0f, box.Width, box.Height), 11.0f,
                      Color(55, 0, 0, 0));
        FillRoundRect(graphics, box, 11.0f, Color(240, 255, 252, 246));
        SolidBrush textBrush(Color(255, 64, 49, 38));
        graphics.DrawString(bubble_.c_str(), static_cast<INT>(bubble_.size()), font_.get(), box,
                            &format, &textBrush);
    }

    POINT source{0, 0};
    SIZE size{windowWidth_, windowHeight_};
    BLENDFUNCTION blend{AC_SRC_OVER, 0, 255, AC_SRC_ALPHA};
    HDC screen = GetDC(nullptr);
    UpdateLayeredWindow(hwnd_, screen, nullptr, &size, memoryDc_, &source, 0, &blend, ULW_ALPHA);
    if (screen) {
        ReleaseDC(nullptr, screen);
    }
}

void PetWindow::Tick() {
    auto now = std::chrono::steady_clock::now();
    double dt = std::chrono::duration<double>(now - lastTick_).count();
    lastTick_ = now;
    if (dt < 0.0) {
        dt = 0.0;
    }
    if (dt > 0.5) {
        dt = 0.5;
    }

    ApplyDecay(dt);
    if (visible_ && !dragging_) {
        UpdateBehavior(dt);
    }
    AdvanceFrames(dt);
}

void PetWindow::ApplyDecay(double dt) {
    if (anim_ == AnimState::Sleep) {
        energy_ += 0.35 * dt;
        hunger_ -= 0.004 * dt;
        mood_ += 0.02 * dt;
    } else {
        hunger_ -= 0.020 * dt;
        energy_ -= 0.012 * dt;
        double moodRate = 0.015;
        if (hunger_ < 25.0) {
            moodRate += 0.008;
        }
        if (energy_ < 20.0) {
            moodRate += 0.006;
        }
        mood_ -= moodRate * dt;
    }
    hunger_ = Clamp01To100(hunger_);
    energy_ = Clamp01To100(energy_);
    mood_ = Clamp01To100(mood_);
}

void PetWindow::UpdateBehavior(double dt) {
    behaviorTimer_ -= dt;

    if (testActionTimer_ > 0.0) {
        testActionTimer_ -= dt;
        if (testActionTimer_ <= 0.0) {
            const ActionSpec* spec = FindAction(testAction_);
            testAction_.clear();
            if (spec) {
                PlaySpecial(spec->id, spec->bubble, spec->frameSeconds, spec->duration);
            }
        }
    }

    if (anim_ == AnimState::Special) {
        specialTimer_ -= dt;
        if (specialTimer_ <= 0.0) {
            SetAnim(AnimState::Idle);
            behaviorTimer_ = RandomRange(3.0, 6.0);
            lastInteraction_ = std::chrono::steady_clock::now();
        }
        return;
    }

    if (anim_ == AnimState::Pet) {
        reactionTimer_ -= dt;
        if (reactionTimer_ <= 0.0) {
            SetAnim(AnimState::Idle);
            behaviorTimer_ = RandomRange(3.0, 6.0);
        }
        return;
    }

    if (anim_ == AnimState::Sleep) {
        if (energy_ >= 95.0) {
            SetAnim(AnimState::Idle);
            behaviorTimer_ = 4.0;
            lastInteraction_ = std::chrono::steady_clock::now();
            Say(L"Morning!");
        }
        return;
    }

    if (energy_ < 18.0) {
        SetAnim(AnimState::Sleep);
        Say(L"Zzz...");
        return;
    }

    if (UpdateReminders(dt)) {
        return;
    }

    if (anim_ == AnimState::Walk) {
        if (MoveWalk(dt)) {
            SetAnim(AnimState::Idle);
            behaviorTimer_ = RandomRange(3.0, 7.0);
        }
        return;
    }

    if (MaybePlayIdleAction()) {
        return;
    }

    if (behaviorTimer_ <= 0.0) {
        BeginWalk();
    }
}

void PetWindow::TouchInteraction() {
    lastInteraction_ = std::chrono::steady_clock::now();
}

bool PetWindow::PlaySpecial(const std::wstring& id, const wchar_t* bubble, double frameSeconds,
                            double duration) {
    if (id.empty() || !assets_.hasAction(id)) {
        return false;
    }
    specialId_ = id;
    anim_ = AnimState::Special;
    frame_ = 0;
    frameClock_ = 0.0;
    specialTimer_ = std::max(0.5, duration);
    specialFrameSeconds_ = std::max(0.05, frameSeconds);
    util::Log(util::Format(L"action: %s", id.c_str()));
    Say(bubble, specialTimer_ + 0.4);
    return true;
}

bool PetWindow::MaybePlayIdleAction() {
    if (anim_ != AnimState::Idle) {
        return false;
    }
    auto now = std::chrono::steady_clock::now();
    double idleSeconds =
        std::chrono::duration<double>(now - lastInteraction_).count();
    if (idleSeconds < idleThreshold_) {
        return false;
    }

    const int danceCount = static_cast<int>(sizeof(kDances) / sizeof(kDances[0]));
    const int emotionCount = static_cast<int>(sizeof(kEmotions) / sizeof(kEmotions[0]));
    std::uniform_int_distribution<int> pick(0, danceCount + emotionCount - 1);
    int index = pick(rng_);
    const ActionSpec& spec = index < danceCount ? kDances[index] : kEmotions[index - danceCount];
    if (PlaySpecial(spec.id, spec.bubble, spec.frameSeconds, spec.duration)) {
        lastInteraction_ = now;
        return true;
    }
    return false;
}

bool PetWindow::IsNightNow() const {
    SYSTEMTIME local{};
    GetLocalTime(&local);
    return local.wHour >= 23 || local.wHour < 7;
}

bool PetWindow::UpdateReminders(double dt) {
    if (remindersPaused_) {
        return false;
    }
    reminderTimer_ -= dt;
    if (reminderTimer_ > 0.0) {
        return false;
    }
    if (IsNightNow()) {
        reminderTimer_ = 300.0;
        return false;
    }
    if (!visible_ || dragging_ || anim_ == AnimState::Sleep || anim_ == AnimState::Special ||
        anim_ == AnimState::Pet) {
        return false;
    }

    const int count = static_cast<int>(sizeof(kReminders) / sizeof(kReminders[0]));
    const ActionSpec& spec = kReminders[reminderIndex_ % count];
    if (PlaySpecial(spec.id, spec.bubble, spec.frameSeconds, spec.duration)) {
        reminderIndex_ = (reminderIndex_ + 1) % count;
        reminderTimer_ = reminderInterval_;
        return true;
    }
    return false;
}

void PetWindow::ToggleReminders() {
    remindersPaused_ = !remindersPaused_;
    if (!remindersPaused_) {
        reminderTimer_ = reminderInterval_;
    }
    Say(remindersPaused_ ? L"Reminders paused" : L"Reminders on");
    SaveNow();
}

void PetWindow::AdvanceFrames(double dt) {
    const FrameSet& frames = FramesFor(anim_);
    if (frames.empty()) {
        return;
    }
    double duration = 0.16;
    if (anim_ == AnimState::Walk) {
        duration = 0.09;
    } else if (anim_ == AnimState::Sleep) {
        duration = 0.45;
    } else if (anim_ == AnimState::Pet) {
        duration = 0.12;
    } else if (anim_ == AnimState::Special) {
        duration = specialFrameSeconds_;
    }
    int count = static_cast<int>(frames.frames.size());
    frameClock_ += dt;
    while (frameClock_ >= duration) {
        frameClock_ -= duration;
        frame_ = (frame_ + 1) % count;
    }
    if (frame_ >= count) {
        frame_ = 0;
    }
}

void PetWindow::BeginWalk() {
    RECT windowRect{};
    GetWindowRect(hwnd_, &windowRect);
    RECT work = WorkArea();
    int distance = static_cast<int>(RandomRange(70.0, 200.0) * scale_);
    direction_ = RandomRange(0.0, 1.0) < 0.5 ? -1 : 1;
    double target = static_cast<double>(windowRect.left + direction_ * distance);
    double minX = static_cast<double>(work.left);
    double maxX = static_cast<double>(work.right - windowWidth_);
    target = std::max(minX, std::min(maxX, target));

    if (std::abs(target - windowRect.left) < Scale(20)) {
        direction_ = -direction_;
        target = static_cast<double>(windowRect.left + direction_ * Scale(140));
        target = std::max(minX, std::min(maxX, target));
        if (std::abs(target - windowRect.left) < Scale(20)) {
            SetAnim(AnimState::Idle);
            behaviorTimer_ = RandomRange(4.0, 8.0);
            return;
        }
    }

    walkTargetX_ = target;
    SetAnim(AnimState::Walk);
}

bool PetWindow::MoveWalk(double dt) {
    RECT windowRect{};
    GetWindowRect(hwnd_, &windowRect);
    RECT work = WorkArea();
    double speed = 42.0 * scale_;
    double next = static_cast<double>(windowRect.left) + direction_ * speed * dt;
    bool reached = false;
    double minX = static_cast<double>(work.left);
    double maxX = static_cast<double>(work.right - windowWidth_);

    if (direction_ > 0 && next >= walkTargetX_) {
        next = walkTargetX_;
        reached = true;
    } else if (direction_ < 0 && next <= walkTargetX_) {
        next = walkTargetX_;
        reached = true;
    }
    if (next < minX) {
        next = minX;
        reached = true;
    }
    if (next > maxX) {
        next = maxX;
        reached = true;
    }

    SetWindowPos(hwnd_, nullptr, static_cast<int>(std::lround(next)), windowRect.top, 0, 0,
                 SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE);
    return reached;
}

void PetWindow::SetAnim(AnimState state) {
    if (anim_ == state) {
        return;
    }
    anim_ = state;
    frame_ = 0;
    frameClock_ = 0.0;
}

const FrameSet& PetWindow::FramesFor(AnimState state) const {
    if (state == AnimState::Walk && !assets_.walk().empty()) {
        return assets_.walk();
    }
    if (state == AnimState::Sleep && !assets_.sleep().empty()) {
        return assets_.sleep();
    }
    if (state == AnimState::Pet && !assets_.pet().empty()) {
        return assets_.pet();
    }
    if (state == AnimState::Special) {
        return assets_.action(specialId_);
    }
    return assets_.idle();
}

void PetWindow::Pet() {
    if (anim_ == AnimState::Pet) {
        frame_ = 0;
        frameClock_ = 0.0;
    } else {
        SetAnim(AnimState::Pet);
    }
    reactionTimer_ = 1.4;
    Say(L"Fufu~");
    mood_ = Clamp01To100(mood_ + 9.0);
    energy_ = Clamp01To100(energy_ + 0.5);
    behaviorTimer_ = std::max(behaviorTimer_, 4.0);
    SaveNow();
}

void PetWindow::Feed() {
    hunger_ = Clamp01To100(hunger_ + 24.0);
    mood_ = Clamp01To100(mood_ + 3.0);
    if (anim_ == AnimState::Sleep) {
        SetAnim(AnimState::Idle);
    }
    Say(L"Yum!");
    behaviorTimer_ = std::max(behaviorTimer_, 4.0);
    SaveNow();
}

void PetWindow::ToggleSleep() {
    if (anim_ == AnimState::Sleep) {
        SetAnim(AnimState::Idle);
        Say(L"Morning!");
        behaviorTimer_ = 3.0;
    } else {
        SetAnim(AnimState::Sleep);
        Say(L"Zzz...");
    }
    SaveNow();
}

void PetWindow::Say(const wchar_t* text, double seconds) {
    bubble_ = text ? text : L"";
    bubbleUntil_ = std::chrono::steady_clock::now() +
                   std::chrono::duration_cast<std::chrono::steady_clock::duration>(
                       std::chrono::duration<double>(seconds));
}

void PetWindow::ShowPetMenu() {
    if (!visible_) {
        return;
    }
    wchar_t status[160];
    _snwprintf(status, 159, L"饥饿 %.0f%%    精力 %.0f%%    心情 %.0f%%", hunger_, energy_, mood_);

    HMENU menu = CreatePopupMenu();
    if (!menu) {
        return;
    }
    AppendMenuW(menu, MF_STRING, kMenuFeed, L"喂食");
    AppendMenuW(menu, MF_STRING, kMenuPet, L"抚摸");
    AppendMenuW(menu, MF_STRING, kMenuSleep, anim_ == AnimState::Sleep ? L"叫醒" : L"哄睡");
    AppendMenuW(menu, MF_SEPARATOR, 0, nullptr);
    AppendActionSubmenus(menu, true);
    AppendSkinSubmenu(menu, skin_);
    AppendMenuW(menu, MF_SEPARATOR, 0, nullptr);
    AppendMenuW(menu, MF_STRING | (remindersPaused_ ? MF_CHECKED : 0), kMenuPauseReminders,
                L"暂停提醒");
    AppendMenuW(menu, MF_SEPARATOR, 0, nullptr);
    AppendMenuW(menu, MF_STRING | MF_GRAYED, 0, status);
    AppendMenuW(menu, MF_SEPARATOR, 0, nullptr);
    AppendMenuW(menu, MF_STRING, kMenuHide, L"隐藏宠物");
    AppendMenuW(menu, MF_STRING, kMenuExit, L"退出");

    POINT point{};
    GetCursorPos(&point);
    SetForegroundWindow(hwnd_);
    int command = TrackPopupMenu(menu, TPM_RETURNCMD | TPM_RIGHTBUTTON | TPM_NONOTIFY, point.x,
                                 point.y, 0, hwnd_, nullptr);
    DestroyMenu(menu);
    if (command) {
        HandleCommand(command);
    }
}

void PetWindow::ShowTrayMenu() {
    HMENU menu = CreatePopupMenu();
    if (!menu) {
        return;
    }
    AppendMenuW(menu, MF_STRING, kMenuTrayToggle, visible_ ? L"隐藏宠物" : L"显示宠物");
    AppendMenuW(menu, MF_STRING | (topmost_ ? MF_CHECKED : 0), kMenuTrayTopmost, L"总在最前");
    AppendMenuW(menu, MF_SEPARATOR, 0, nullptr);
    AppendActionSubmenus(menu, visible_);
    AppendSkinSubmenu(menu, skin_);
    AppendMenuW(menu, MF_SEPARATOR, 0, nullptr);
    AppendMenuW(menu, MF_STRING | (remindersPaused_ ? MF_CHECKED : 0), kMenuTrayPauseReminders,
                L"暂停提醒");
    AppendMenuW(menu, MF_SEPARATOR, 0, nullptr);
    AppendMenuW(menu, MF_STRING, kMenuTrayExit, L"退出");

    POINT point{};
    GetCursorPos(&point);
    SetForegroundWindow(hwnd_);
    int command = TrackPopupMenu(menu, TPM_RETURNCMD | TPM_RIGHTBUTTON | TPM_NONOTIFY, point.x,
                                 point.y, 0, hwnd_, nullptr);
    DestroyMenu(menu);
    if (command) {
        HandleCommand(command);
    }
}

void PetWindow::HandleCommand(int command) {
    if (command) {
        TouchInteraction();
    }
    // Menu-triggered dance / emotion: wake first if sleeping, then play.
    auto playAction = [this](const ActionSpec& spec) {
        if (anim_ == AnimState::Sleep) {
            SetAnim(AnimState::Idle);
            SaveNow();
        }
        PlaySpecial(spec.id, spec.bubble, spec.frameSeconds, spec.duration);
    };
    if (command >= kMenuDanceBase && command < kMenuDanceBase + kDanceCount) {
        playAction(kDances[command - kMenuDanceBase]);
        return;
    }
    if (command >= kMenuEmotionBase && command < kMenuEmotionBase + kEmotionCount) {
        playAction(kEmotions[command - kMenuEmotionBase]);
        return;
    }
    if (command == kMenuSkinA) {
        SetSkin(L"skin_a");
        return;
    }
    if (command == kMenuSkinB) {
        SetSkin(L"skin_b");
        return;
    }
    switch (command) {
        case kMenuFeed:
            Feed();
            break;
        case kMenuPet:
            Pet();
            break;
        case kMenuSleep:
            ToggleSleep();
            break;
        case kMenuPauseReminders:
        case kMenuTrayPauseReminders:
            ToggleReminders();
            break;
        case kMenuHide:
        case kMenuTrayToggle:
            ToggleVisible();
            break;
        case kMenuTrayTopmost:
            ToggleTopmost();
            break;
        case kMenuExit:
        case kMenuTrayExit:
            PostMessageW(hwnd_, WM_CLOSE, 0, 0);
            break;
        default:
            break;
    }
}

void PetWindow::ToggleVisible() {
    visible_ = !visible_;
    if (visible_) {
        lastInteraction_ = std::chrono::steady_clock::now();
        ShowWindow(hwnd_, SW_SHOWNOACTIVATE);
        SetWindowPos(hwnd_, topmost_ ? HWND_TOPMOST : HWND_NOTOPMOST, 0, 0, 0, 0,
                     SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE);
        Render();
    } else {
        ShowWindow(hwnd_, SW_HIDE);
    }
    SaveNow();
}

void PetWindow::ToggleTopmost() {
    topmost_ = !topmost_;
    SetWindowPos(hwnd_, topmost_ ? HWND_TOPMOST : HWND_NOTOPMOST, 0, 0, 0, 0,
                 SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE);
    SaveNow();
}

void PetWindow::SetSkin(const std::wstring& skinId) {
    const std::wstring target = skinId == L"skin_b" ? L"skin_b" : L"skin_a";
    if (target == skin_) {
        return;
    }
    const std::wstring previous = skin_;
    if (!assets_.Load(instance_, exeDir_, target)) {
        assets_.Load(instance_, exeDir_, previous);
        Say(L"Skin unavailable");
        return;
    }
    skin_ = target;
    save_.skin = skin_;
    anim_ = AnimState::Idle;
    specialId_.clear();
    specialTimer_ = 0.0;
    frame_ = 0;
    frameClock_ = 0.0;
    behaviorTimer_ = 4.0;
    SaveNow();
    Render();
}

void PetWindow::AddTray() {
    trayData_ = {};
    trayData_.cbSize = sizeof(trayData_);
    trayData_.hWnd = hwnd_;
    trayData_.uID = 1;
    trayData_.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP;
    trayData_.uCallbackMessage = kTrayMessage;
    trayIcon_ = assets_.LoadTrayIcon(GetSystemMetrics(SM_CXSMICON));
    trayData_.hIcon = trayIcon_ ? trayIcon_ : LoadIconW(nullptr, IDI_APPLICATION);
    lstrcpynW(trayData_.szTip, L"DeskToy 桌面宠物", ARRAYSIZE(trayData_.szTip));
    trayAdded_ = Shell_NotifyIconW(NIM_ADD, &trayData_) != FALSE;
    if (!trayAdded_) {
        util::Log(L"Shell_NotifyIcon NIM_ADD failed");
    }
}

void PetWindow::RemoveTray() {
    if (trayAdded_) {
        Shell_NotifyIconW(NIM_DELETE, &trayData_);
        trayAdded_ = false;
    }
}

void PetWindow::SaveNow() {
    if (savePath_.empty()) {
        return;
    }
    save_.stats.hunger = hunger_;
    save_.stats.energy = energy_;
    save_.stats.mood = mood_;
    save_.anim = anim_ == AnimState::Walk ? L"walk" : anim_ == AnimState::Sleep ? L"sleep" : L"idle";
    save_.topmost = topmost_;
    save_.visible = visible_;
    save_.remindersPaused = remindersPaused_;
    save_.skin = skin_;
    if (hwnd_ && IsWindow(hwnd_)) {
        RECT rect{};
        GetWindowRect(hwnd_, &rect);
        save_.x = rect.left;
        save_.y = rect.top;
    }
    save_.lastSaved = static_cast<long long>(std::time(nullptr));
    if (!state::Save(savePath_, save_)) {
        util::Log(L"state save failed");
    }
}

void PetWindow::ClampWindowToWorkArea() {
    if (!hwnd_) {
        return;
    }
    RECT rect{};
    GetWindowRect(hwnd_, &rect);
    RECT work = WorkArea();
    int x = rect.left;
    int y = rect.top;
    int left = static_cast<int>(work.left);
    int top = static_cast<int>(work.top);
    int maxX = static_cast<int>(work.right) - windowWidth_;
    int maxY = static_cast<int>(work.bottom) - windowHeight_;
    if (x < left) x = left;
    if (y < top) y = top;
    if (x > maxX) x = std::max(left, maxX);
    if (y > maxY) y = std::max(top, maxY);
    if (x != rect.left || y != rect.top) {
        SetWindowPos(hwnd_, nullptr, x, y, 0, 0, SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE);
    }
}

RECT PetWindow::WorkArea() const {
    RECT work{};
    HMONITOR monitor = hwnd_ ? MonitorFromWindow(hwnd_, MONITOR_DEFAULTTONEAREST) : nullptr;
    MONITORINFO info{};
    info.cbSize = sizeof(info);
    if (monitor && GetMonitorInfoW(monitor, &info)) {
        return info.rcWork;
    }
    SystemParametersInfoW(SPI_GETWORKAREA, 0, &work, 0);
    return work;
}

double PetWindow::RandomRange(double low, double high) {
    std::uniform_real_distribution<double> distribution(low, high);
    return distribution(rng_);
}

int PetWindow::Scale(int value) const {
    return MulDiv(value, dpi_, 96);
}
