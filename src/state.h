#pragma once

#include <string>

struct PetStats {
    double hunger = 80.0;
    double energy = 70.0;
    double mood = 75.0;
};

struct PetSave {
    PetStats stats;
    std::wstring anim = L"idle";
    int x = -100000;
    int y = -100000;
    bool topmost = true;
    bool visible = true;
    bool remindersPaused = false;
    std::wstring skin = L"skin_a";
    long long lastSaved = 0;
};

namespace state {

std::wstring DefaultPath();
bool Load(const std::wstring& path, PetSave& save);
bool Save(const std::wstring& path, const PetSave& save);

}  // namespace state
