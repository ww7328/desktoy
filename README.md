# DeskToy — Windows 原生桌面宠物 MVP

一个不依赖 Electron / Tauri / WebView 的 Windows 桌面宠物。使用 **C++17 + Win32 API + GDI+**，
通过 `UpdateLayeredWindow` 实现逐像素透明、无边框、可置顶的宠物窗口，并用 MinGW-w64
交叉编译为 **x64 单文件 exe**（C/C++ 运行库静态链接，不要求用户安装 VC++ 运行库）。

内置两套程序化生成的 Q 版皮肤，可在右键/托盘菜单随时切换：

- **女仆（skin_a）**：约 3 头身，红色长卷发（侧分、发梢翘起）、琥珀眼、微挑眉；深红长款女仆裙、
  奶白围裙、白手套、荷叶边发饰与酒红披肩。
- **旗袍（skin_b）**：深棕双马尾，两侧奶油色包子头饰配粉色花与红色流苏；深正红高领旗袍、
  金色包边与刺绣、黄色毛披肩。分层渐变阴影、轮廓补光、布料褶皱、发丝高光与绒毛质感；
  待机为单手轻抬、单手叉腰、下巴略扬的端庄姿态。领口闭合到锁骨以上、裙长过膝、
  开叉不高于膝，配不透明白色打底，无腿部暴露、无吊带袜。

两套皮肤都是几何插画风格、角色完整着装，不做暴露或性化表现；只影响帧资源，动作逻辑完全共用。

| 女仆待机 | 旗袍待机 |
| --- | --- |
| ![女仆待机](docs/wine-idle-skin-a.png) | ![旗袍待机](docs/wine-idle-skin-b.png) |

> 截图来自 Linux 沙箱中的 Wine 10 + Xvfb 实际运行。透明区域的黑色背景是虚拟桌面，
> 不是素材背景；在真实 Windows 桌面上会与壁纸自然融合。

> 截图来自 Linux 沙箱中的 Wine 10 + Xvfb 实际运行。透明区域的黑色背景是虚拟桌面，
> 不是素材背景；在真实 Windows 桌面上会与壁纸自然融合。

## 功能

- **基础动画**：待机（8 帧）、走动（8 帧）、睡觉（6 帧）、点击害羞反应（6 帧）。
- **六种舞蹈**：中国古典舞（水袖/回身）、印度舞（手印/扭腰）、舞剑（持剑劈刺）、
  体操（舒展/平衡）、劲舞（快节奏律动）、钢管健身（正常着装、无挑逗姿态）。
- **五种情绪**：发脾气、恐惧、嬉皮笑脸、恶心作呕、顽皮耍赖（躺地打滚），各有专属帧与气泡。
- **三种定时提醒**：喝水、上厕所、起来活动，每 15 分钟轮换，各有专属动作与气泡。
- **待机调度**：连续 5 分钟没有鼠标交互时，随机播放一个舞蹈或情绪动作，播完回待机；
  睡觉、隐藏、拖动中不触发。
- **提醒开关**：右键菜单「暂停提醒」（勾选即暂停），默认开启；暂停状态写入 JSON；
  夜间 23:00–07:00 不提醒，睡觉/隐藏/拖动中也不弹。
- **动作菜单**：右键菜单与托盘菜单均有「舞蹈」「情绪」子菜单，点选后立即播放对应动作与气泡，
  播完回待机；播放期间不会被待机随机动作打断。睡觉时点舞蹈会先叫醒再播放。
- **双皮肤**：右键菜单与托盘菜单的「皮肤」子菜单可在女仆 / 旗袍之间切换，立即重载帧并回待机，
  选择写入 `state.json` 的 `skin`，重启沿用。
- **鼠标交互**：按住拖动窗口；左键单击触发含蓄的害羞反应（低头、浅笑、脸红，`Fufu~`）；
  右键菜单提供喂食、抚摸、哄睡/叫醒、舞蹈、情绪、暂停提醒、状态查看、隐藏、退出。
- **状态系统**：饥饿、精力、心情三条状态条常驻窗口底部，随时间衰减；睡觉时精力恢复。
- **JSON 存档**：每 20 秒及退出时写入 `%APPDATA%\DeskToy\state.json`；启动时恢复数值、位置、
  置顶、可见性与提醒暂停状态；离线衰减有上限。
- **托盘图标菜单**：显示/隐藏宠物、总在最前（勾选）、舞蹈、情绪、暂停提醒（勾选）、退出；
  宠物隐藏时「舞蹈」「情绪」置灰；双击托盘图标切换显示。
- **素材可替换**：优先读取 exe 同目录的 `assets\frames\...`，找不到时回退到内嵌资源，
  因此 exe 单独复制也能运行。
- **高 DPI**：按系统 DPI 缩放窗口与绘制内容。

| 待机 | 舞剑 | 发脾气 | 喝水提醒 | 睡觉 |
| --- | --- | --- | --- | --- |
| ![待机](docs/wine-idle.png) | ![舞剑](docs/wine-dance.png) | ![发脾气](docs/wine-emotion.png) | ![喝水提醒](docs/wine-reminder.png) | ![睡觉](docs/wine-sleep.png) |

右键菜单「舞蹈」「皮肤」子菜单展开效果（Wine 下截图）：

![舞蹈子菜单](docs/wine-menu-dance.png)

![皮肤子菜单](docs/wine-menu-skin.png)

旗袍皮肤点击反应：

![旗袍点击反应](docs/wine-pet-skin-b.png)

四组基础帧预览（第 1 行待机 / 第 2 行走动 / 第 3 行睡觉 / 第 4 行点击反应）：

![基础动画帧](docs/preview_frames.png)

新增动作帧预览（每行 6 帧，顺序见下方动作表）：

![动作动画帧](docs/preview_actions.png)

旗袍皮肤的基础帧与动作帧预览：

![旗袍基础帧](docs/preview_frames_skin_b.png)

![旗袍动作帧](docs/preview_actions_skin_b.png)

## 动作、情绪与提醒

所有动作均为 6 帧、128×128、锚点 x=64 / y≈122。动作时长由程序控制，帧序列在时长内循环。
气泡使用英文短句，避免 Wine 缺少中文字体时截图出现方框；中文名称见下表。

| 动作 ID | 内容 | 帧数 | 每帧 | 播放时长 | 气泡 |
| --- | --- | --- | --- | --- | --- |
| `dance_chinese` | 中国古典舞（水袖/回身） | 6 | 0.14 s | 3.0 s | `Water sleeves~` |
| `dance_indian` | 印度舞（手印/扭腰） | 6 | 0.14 s | 3.0 s | `Mudra rhythm!` |
| `dance_sword` | 舞剑（持剑劈刺） | 6 | 0.14 s | 3.0 s | `Sword dance!` |
| `dance_gym` | 体操（舒展/平衡） | 6 | 0.14 s | 3.0 s | `Stretch & balance!` |
| `dance_energetic` | 劲舞（快节奏律动） | 6 | 0.12 s | 2.8 s | `Feel the beat!` |
| `dance_pole` | 钢管健身（正常着装/无挑逗） | 6 | 0.14 s | 3.0 s | `Pole fitness!` |
| `emotion_angry` | 发脾气（跺脚/抱臂） | 6 | 0.18 s | 2.4 s | `Hmph!` |
| `emotion_fear` | 恐惧（发抖/后退） | 6 | 0.16 s | 2.4 s | `Eek...!` |
| `emotion_cheeky` | 嬉皮笑脸（挤眼/坏笑） | 6 | 0.18 s | 2.4 s | `Hehe~` |
| `emotion_disgust` | 恶心作呕（捂嘴/扭头） | 6 | 0.18 s | 2.4 s | `Yuck...` |
| `emotion_spoiled` | 顽皮耍赖（躺地打滚） | 6 | 0.18 s | 2.8 s | `Nooo~` |
| `remind_drink` | 喝水提醒 | 6 | 0.16 s | 3.0 s | `Drink water!` |
| `remind_toilet` | 上厕所提醒 | 6 | 0.16 s | 3.0 s | `Restroom break!` |
| `remind_move` | 起来活动提醒 | 6 | 0.16 s | 3.0 s | `Stretch time!` |

- **待机调度**：5 分钟无鼠标交互后，从 6 个舞蹈 + 5 个情绪中随机选一个播放；播放结束回待机。
- **提醒轮换**：每 15 分钟按「喝水 → 上厕所 → 起来活动」循环；默认开启。
- **暂停提醒**：右键宠物或托盘菜单勾选「暂停提醒」后不再弹提醒，设置持久化；取消勾选立即恢复。
- **夜间静默**：本地时间 23:00–07:00 不触发提醒。
- **不打扰状态**：睡觉、隐藏、拖动中不触发待机动作或提醒。
- 钢管舞按健身风格绘制：完整长裙、正常站姿/平衡动作，无挑逗姿态。

## 构建（Linux 交叉编译）

依赖（Debian/Ubuntu）：

```bash
sudo apt-get install mingw-w64 cmake make
```

构建：

```bash
./build.sh
```

产物：`build/DeskToy.exe`。构建脚本会同时把可替换素材复制到 `build/assets/`。

关键链接参数（见 `CMakeLists.txt`）：

```text
-static -static-libgcc -static-libstdc++ -Wl,--gc-sections -s
```

检查依赖：

```bash
x86_64-w64-mingw32-objdump -p build/DeskToy.exe | grep "DLL Name"
```

当前产物只依赖 Windows 自带组件：`KERNEL32.dll`、`USER32.dll`、`GDI32.dll`、
`gdiplus.dll`、`SHELL32.dll`、`ole32.dll`、`msvcrt.dll`，不含 `libstdc++-6.dll`
或 `libwinpthread-1.dll`。

如需在 Windows 本机构建，可用 Visual Studio 2022 打开 CMake 工程（`MSVC` 分支已做基础适配），
但本仓库的主要构建路径是 Linux → MinGW-w64 交叉编译。

## 运行

解压 `release/DeskToy-0.6.1-win64.zip` 后双击 `DeskToy.exe`。

- 首次启动出现在主屏右下角（任务栏上方），无边框、透明背景、默认置顶。
- 左键拖动移动位置；左键单击触发害羞反应；右键打开互动菜单（含舞蹈、情绪、皮肤子菜单）。
- 托盘区右键图标：显示/隐藏、总在最前、舞蹈、情绪、皮肤、暂停提醒、退出；双击图标切换显示。
- 如果误点了“隐藏宠物”，从托盘菜单选择“显示宠物”即可恢复。
- 状态文件：`%APPDATA%\DeskToy\state.json`；日志：`%APPDATA%\DeskToy\desktoy.log`。
- exe 未做代码签名，Windows SmartScreen 可能提示“未知发布者”，选择“更多信息 → 仍要运行”。

## 用美术或 AI 序列帧替换占位图

### 目录与命名

```text
assets/
  icon.ico                       # 构建时内嵌的托盘图标（运行时不读取外部图标）
  frames/
    skin_a/                      # 女仆皮肤（默认）
      idle/          frame_00.png ...  # 待机循环
      walk/          frame_00.png ...  # 走动循环
      sleep/         frame_00.png ...  # 睡觉循环
      pet/           frame_00.png ...  # 点击害羞反应
      dance_chinese/ frame_00.png ...  # 以下动作 ID 见上表
      dance_indian/
      dance_sword/
      dance_gym/
      dance_energetic/
      dance_pole/
      emotion_angry/
      emotion_fear/
      emotion_cheeky/
      emotion_disgust/
      emotion_spoiled/
      remind_drink/
      remind_toilet/
      remind_move/
    skin_b/                      # 旗袍皮肤，目录结构与 skin_a 完全相同
      idle/ walk/ sleep/ pet/
      dance_chinese/ dance_indian/ dance_sword/ dance_gym/
      dance_energetic/ dance_pole/
      emotion_angry/ emotion_fear/ emotion_cheeky/
      emotion_disgust/ emotion_spoiled/
      remind_drink/ remind_toilet/ remind_move/
```

- 两套皮肤各有 **18 组**动画，动作 ID 与帧数完全一致（见上方动作表）。
- 文件名必须连续：`frame_00.png`、`frame_01.png`……，从 0 开始，最多 64 帧。
- 每个状态至少 1 帧，建议 4–8 帧；新增动作当前为 6 帧。
- 替换外部 `assets/frames/skin_x/...` 后重启程序即可，**不需要重新编译**。

### 缺帧回退

逐帧按以下顺序查找，任一帧缺失都不会留白：

1. 当前皮肤目录，如 `assets/frames/skin_b/dance_sword/frame_03.png`；
2. 默认皮肤 `skin_a` 的同名文件；
3. 旧版扁平目录 `assets/frames/dance_sword/frame_03.png`（兼容 0.5.x 素材）；
4. exe 内嵌资源（女仆帧）。

因此只复制 exe 时，选择旗袍会自动回退到内嵌女仆帧，不会出现白框或崩溃。
切换皮肤后如果某个动作在当前皮肤完全缺失，也会显示默认皮肤的同名动作。

### 一键替换

1. 备份 `DeskToy-0.6.1-win64\assets\frames`。
2. 用新素材按 **`皮肤ID/动作ID` 同名目录** 覆盖对应目录（保持 `frame_00.png` 连续命名）。
   例如替换旗袍的舞剑：`assets\frames\skin_b\dance_sword\frame_00.png ...`。
3. 重新启动 `DeskToy.exe`，无需改代码或重新编译。
4. 若要分发给最终用户并保留“仅 exe 也能运行”的内嵌回退，需要把新素材放进仓库并重新构建。

### 尺寸与锚点

- 画布：**128×128 PNG，32 位 RGBA，透明背景**。其他正方形尺寸也能用，程序会缩放进窗口内
  140×140 的显示区域；但同一套帧必须尺寸一致。
- 锚点：角色水平中心在 **x = 64**，脚底/底部基准线在 **y ≈ 122**（底部留约 6 px 透明边）。
  所有帧必须使用相同的画布和锚点，否则播放时会上下/左右跳动。
- 建议角色主体控制在 `x ≈ 8–120`、`y ≈ 6–122` 内（Q 版大发量可以接近边缘），四周留透明边；
  阴影可选，但各帧要一致。
- 不要裁掉头发、裙摆、手套、道具等动画元素；也不要把不同尺寸的帧混在同一目录。

### 帧率与时长

程序按帧时长推进，不读取 PNG 元数据。当前节奏：

| 状态 | 每帧时长 | 约合帧率 | 播放方式 |
| --- | --- | --- | --- |
| `idle` | 0.16 s | 6.25 FPS | 循环 |
| `walk` | 0.09 s | 11.1 FPS | 循环 |
| `sleep` | 0.45 s | 2.2 FPS | 循环 |
| `pet` | 0.12 s | 8.3 FPS | 点击触发，循环约 1.4 s |
| 舞蹈 | 0.12–0.14 s | 7.1–8.3 FPS | 特殊动作，按时长循环后回待机 |
| 情绪 | 0.16–0.18 s | 5.6–6.25 FPS | 特殊动作，按时长循环后回待机 |
| 提醒 | 0.16 s | 6.25 FPS | 特殊动作，按时长循环后回待机 |

- 动画总时长 = 帧数 × 每帧时长；特殊动作的播放总时长固定（见动作表），帧数变化只会改变循环次数。
- 走动动画不必绘制位移，程序会自动移动窗口；只需画交替迈步/身体起伏。
- 需要面向左/右时，程序只在走动时水平翻转整帧，因此左右朝向不必各画一套。

### 美术 / AI 生成流程

1. 用同一角色设定、同一画风、同一比例生成每个状态的序列帧，保持发饰、服装、裙摆轮廓一致。
2. 输出为正方形透明背景 PNG，角色脚底对齐同一基线，不要带文字、水印或对话框（气泡由程序绘制）。
3. 按上面的命名放入 `assets/frames/<skin_id>/<action_id>/`，重启 `DeskToy.exe` 检查循环、锚点与道具。
4. 若要随安装包分发新素材，再把这套文件放进仓库并重新构建；`assets/icon.ico` 目前只在构建时内嵌，
   替换后必须重新编译。
5. 重新生成当前两套皮肤、共 18 组动作占位素材：`python3 tools/gen_assets.py`。

## 存档格式

```json
{
  "version": 3,
  "hunger": 78.25,
  "energy": 71.78,
  "mood": 91.97,
  "state": "sleep",
  "skin": "skin_b",
  "x": 818,
  "y": 578,
  "topmost": true,
  "visible": true,
  "remindersPaused": false,
  "lastSaved": 1797662543
}
```

- `hunger` / `energy` / `mood`：0–100。
- `state`：`idle` / `walk` / `sleep`；启动时据此恢复（睡觉且精力未满则继续睡）；
  点击、舞蹈、情绪、提醒均为临时状态，不会写入存档。
- `skin`：`skin_a`（女仆）/ `skin_b`（旗袍）；启动时按此加载对应皮肤。
- `x` / `y`：窗口左上角物理像素坐标，越界会自动夹回显示器工作区。
- `remindersPaused`：提醒暂停开关；默认 `false`（提醒开启）。
- `lastSaved`：Unix 秒；用于计算离线衰减（单次最多按 12 小时计，且每项衰减有上限）。

## 项目结构

```text
CMakeLists.txt              CMake 工程（Win32 GUI、静态链接、资源编译）
build.sh                    Linux 交叉编译脚本
package.sh                  生成可运行 zip
cmake/mingw-w64-x86_64.cmake
src/
  main.cpp                  WinMain、GDI+ 生命周期
  pet_window.h/.cpp         分层窗口、渲染、状态机、特殊动作、提醒、托盘与菜单
  assets.h/.cpp             PNG 帧加载（磁盘优先，内嵌回退）
  state.h/.cpp              极简 JSON 读写与原子保存
  util.h/.cpp               路径、日志、格式化
  resource.h                资源 ID
res/app.rc                  图标、内嵌的女仆帧 RCDATA、版本信息
assets/                     两套皮肤占位帧（skin_a 女仆 / skin_b 旗袍）与图标
tools/gen_assets.py         纯 Python 程序化素材生成器（无第三方依赖）
docs/                       预览图与 Wine 运行截图
```

## 已验证 / 未验证

已在当前 Linux 沙箱验证：

- MinGW-w64 GCC 14.2 交叉编译成功，产物为 PE32+ x86-64；依赖检查仍仅系统 DLL。
- 两套皮肤 × 18 组动画（idle/walk/sleep/pet + 6 舞蹈 + 5 情绪 + 3 提醒）均能从外部目录加载，
  共 224 张 128×128 帧。
- 仅复制 exe（不带 `assets/`）时，即使存档选择 `skin_b`，18 组动画也会逐帧回退到内嵌帧，
  日志为 `fallback=yes`，没有白框。
- Wine 10 + Xvfb 中截取并验证：女仆/旗袍待机、旗袍点击反应（`Fufu~`）、皮肤子菜单、
  舞剑（`Sword dance!`）、发脾气（`Hmph!`）、喝水提醒（`Drink water!`）、睡觉。
- 旗袍皮肤 18 组动画全部使用升级后的分层阴影、轮廓补光、褶皱、发丝高光、金线刺绣与绒毛质感；
  待机/点击/走动/睡觉四组在 Wine 中逐帧检查过锚点与循环。
- 提醒轮换：用 5 秒测试间隔连续触发 `remind_drink` → `remind_toilet`，顺序正确。
- 暂停提醒：右键菜单勾选后 `state.json` 的 `remindersPaused` 变为 `true`，重启可恢复。
- 待机调度：用 5 秒测试阈值触发随机动作（`emotion_cheeky`），播完回待机。
- 菜单动作：右键菜单「舞蹈 → 中国古典舞」实测触发 `action: dance_chinese` 并显示气泡；
  子菜单中文渲染与布局见 [docs/wine-menu-dance.png](docs/wine-menu-dance.png)。
- 睡觉状态选舞蹈：先切回 `idle` 并写回存档，再播放动作（实测 `state` 由 `sleep` 变为 `idle`）。
- 皮肤切换：右键「皮肤 → 旗袍」后立即重载 `skin_b` 的 18 组帧并回待机，
  `state.json` 写入 `"skin": "skin_b"`；重启后仍为旗袍，菜单单选项同步。
- 点击反应、睡觉、存档恢复、内嵌回退、自主走动均正常。
- 体积：exe 2,067,968 字节（约 1.97 MiB，内嵌女仆帧）；0.6.1 压缩包 4,179,512 字节
  （约 3.99 MiB）。增加部分是外置的 112 张旗袍帧，升级后的渐变与刺绣细节让 PNG 更难压缩；
  仍只依赖系统 DLL，无新增运行库。

未验证 / 已知限制：

- **没有真实 Windows 机器可用**，未在物理 Windows 10/11 上人工验证；以上均为 Wine 结果。
- Wine 环境缺少 32 位组件与 Explorer 系统托盘，**托盘菜单未能实测**；相关代码为常规
  `Shell_NotifyIconW` + `TrackPopupMenu` 实现，菜单构建逻辑与右键菜单共用。
- Wine 默认字体不含中文，测试时通过 `HKCU\Software\Wine\Fonts\Replacements` 把
  `MS Shell Dlg` / `Tahoma` 映射到 `Noto Sans CJK SC` 后菜单中文正常；真实 Windows 自带中文字体，
  无需该设置。气泡仍使用英文，避免不同系统字体缺失。
- 夜间静默逻辑按本地时间判断，未通过修改系统时间做端到端验证。
- 任务栏/Explorer 重启后的托盘图标重建、多显示器热插拔、开机自启、安装器未实现。
- 未做代码签名；占位素材风格为 MVP 演示，可自行替换。

## 开发说明

- 渲染路径：GDI+ 绘制到 32bpp PARGB DIB Section，再以 `ULW_ALPHA` 调用
  `UpdateLayeredWindow`；透明像素不参与命中测试。
- 帧率：定时器 33ms（约 30 FPS）；基础状态帧率见上表。
- 待机调度：默认 300 秒无鼠标交互触发；睡觉/隐藏/拖动/特殊动作播放中不触发。
- 提醒：默认每 900 秒轮换一次；23:00–07:00 跳过；暂停状态持久化。
- 皮肤：`Assets::Load(instance, exeDir, skin)` 按帧查找
  `skin_x/action` → `skin_a/action` → 旧扁平 `action` → 内嵌 RCDATA；
  切换皮肤时重新加载全部帧并回到 `idle`，动作逻辑与计时器保持不变。
- 走动速度约 42 px/s，实际按 DPI 缩放；活动范围限制在当前显示器工作区。
- 状态衰减（醒着，每秒）：饥饿 -0.020、精力 -0.012、心情 -0.015，低饥饿/低精力会加速掉心情；
  睡觉时精力 +0.35/s。
- 测试用环境变量（不影响默认行为）：
  - `DESKTOY_REMIND_SECONDS=5`：覆盖提醒间隔（秒）。
  - `DESKTOY_IDLE_SECONDS=5`：覆盖待机调度阈值（秒）。
  - `DESKTOY_TEST_ACTION=dance_sword`：启动约 2.5 秒后强制播放指定动作，便于截图。
