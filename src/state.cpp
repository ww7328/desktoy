#include "state.h"

#include <windows.h>

#include <cctype>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iterator>

#include "util.h"

namespace state {
namespace {

bool findValue(const std::string& text, const std::string& key, size_t& pos) {
    const std::string needle = "\"" + key + "\"";
    size_t found = text.find(needle);
    if (found == std::string::npos) {
        return false;
    }
    size_t colon = text.find(':', found + needle.size());
    if (colon == std::string::npos) {
        return false;
    }
    pos = colon + 1;
    while (pos < text.size() && std::isspace(static_cast<unsigned char>(text[pos]))) {
        ++pos;
    }
    return pos < text.size();
}

bool getNumber(const std::string& text, const std::string& key, double& value) {
    size_t pos = 0;
    if (!findValue(text, key, pos)) {
        return false;
    }
    char* end = nullptr;
    double parsed = std::strtod(text.c_str() + pos, &end);
    if (end == text.c_str() + pos) {
        return false;
    }
    value = parsed;
    return true;
}

bool getBool(const std::string& text, const std::string& key, bool& value) {
    size_t pos = 0;
    if (!findValue(text, key, pos)) {
        return false;
    }
    if (text.compare(pos, 4, "true") == 0) {
        value = true;
        return true;
    }
    if (text.compare(pos, 5, "false") == 0) {
        value = false;
        return true;
    }
    return false;
}

bool getString(const std::string& text, const std::string& key, std::wstring& value) {
    size_t pos = 0;
    if (!findValue(text, key, pos) || text[pos] != '"') {
        return false;
    }
    size_t end = text.find('"', pos + 1);
    if (end == std::string::npos) {
        return false;
    }
    std::string raw = text.substr(pos + 1, end - pos - 1);
    int wideLength = MultiByteToWideChar(CP_UTF8, 0, raw.c_str(), -1, nullptr, 0);
    if (wideLength <= 1) {
        value.clear();
        return true;
    }
    std::wstring wide(static_cast<size_t>(wideLength), L'\0');
    MultiByteToWideChar(CP_UTF8, 0, raw.c_str(), -1, wide.data(), wideLength);
    wide.resize(static_cast<size_t>(wideLength - 1));
    value = wide;
    return true;
}

double clampStat(double v) {
    if (!std::isfinite(v)) {
        return 50.0;
    }
    if (v < 0.0) {
        return 0.0;
    }
    if (v > 100.0) {
        return 100.0;
    }
    return v;
}

}  // namespace

std::wstring DefaultPath() {
    return (std::filesystem::path(util::AppDataDir()) / L"state.json").wstring();
}

bool Load(const std::wstring& path, PetSave& save) {
    try {
        std::ifstream in(std::filesystem::path(path), std::ios::binary);
        if (!in) {
            return false;
        }
        std::string text((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
        if (text.empty()) {
            return false;
        }

        double number = 0.0;
        if (getNumber(text, "hunger", number)) save.stats.hunger = clampStat(number);
        if (getNumber(text, "energy", number)) save.stats.energy = clampStat(number);
        if (getNumber(text, "mood", number)) save.stats.mood = clampStat(number);
        if (getNumber(text, "x", number)) save.x = static_cast<int>(number);
        if (getNumber(text, "y", number)) save.y = static_cast<int>(number);
        if (getNumber(text, "lastSaved", number)) save.lastSaved = static_cast<long long>(number);

        getBool(text, "topmost", save.topmost);
        getBool(text, "visible", save.visible);
        getBool(text, "remindersPaused", save.remindersPaused);
        getString(text, "state", save.anim);
        getString(text, "skin", save.skin);
        return true;
    } catch (...) {
        return false;
    }
}

bool Save(const std::wstring& path, const PetSave& input) {
    try {
        std::filesystem::path target(path);
        std::filesystem::create_directories(target.parent_path());
        std::filesystem::path temp = target;
        temp += L".tmp";

        const PetStats& stats = input.stats;
        char buffer[640];
        std::snprintf(buffer, sizeof(buffer),
                      "{\n"
                      "  \"version\": 3,\n"
                      "  \"hunger\": %.2f,\n"
                      "  \"energy\": %.2f,\n"
                      "  \"mood\": %.2f,\n"
                      "  \"state\": \"%s\",\n"
                      "  \"skin\": \"%s\",\n"
                      "  \"x\": %d,\n"
                      "  \"y\": %d,\n"
                      "  \"topmost\": %s,\n"
                      "  \"visible\": %s,\n"
                      "  \"remindersPaused\": %s,\n"
                      "  \"lastSaved\": %lld\n"
                      "}\n",
                      stats.hunger, stats.energy, stats.mood,
                      input.anim == L"walk" ? "walk" : input.anim == L"sleep" ? "sleep" : "idle",
                      input.skin == L"skin_b" ? "skin_b" : "skin_a",
                      input.x, input.y, input.topmost ? "true" : "false",
                      input.visible ? "true" : "false",
                      input.remindersPaused ? "true" : "false", input.lastSaved);

        {
            std::ofstream out(temp, std::ios::binary | std::ios::trunc);
            if (!out) {
                return false;
            }
            out.write(buffer, static_cast<std::streamsize>(std::char_traits<char>::length(buffer)));
            out.flush();
            if (!out) {
                return false;
            }
        }
        if (!MoveFileExW(temp.c_str(), target.c_str(), MOVEFILE_REPLACE_EXISTING)) {
            std::filesystem::remove(temp);
            return false;
        }
        return true;
    } catch (...) {
        return false;
    }
}

}  // namespace state
