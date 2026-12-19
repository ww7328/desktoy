# DeskToy — Windows 原生桌面宠物 MVP

一个不依赖 Electron / Tauri / WebView 的 Windows 桌面宠物。使用 **C++17 + Win32 API + GDI+**，
通过 `UpdateLayeredWindow` 实现逐像素透明、无边框、可置顶的宠物窗口，并用 MinGW-w64
交叉编译为 **x64 单文件 exe**（C/C++ 运行库静态链接，不要求用户安装 VC++ 运行库）。

![Wine 中运行的 DeskToy（点击后的气泡）](docs/wine-screenshot.png)

> 上图是在 Linux 沙箱的 Wine 10 + Xvfb 中实际运行截图。透明区域的背景为 Xvfb 的黑色桌面，
> 不是素材背景。真实 Windows 上的视觉效果与系统桌面自然融合。

## 功能

- **三种基础动画**：待机（8 帧）、走动（8 帧）、睡觉（6 帧），全部为程序化生成的占位 PNG。
- **自主行为**：待机一段时间后随机来回走动；精力过低会自动睡觉；睡觉恢复精力，精力充足后醒来。
- **鼠标交互**：按住拖动窗口；左键单击抚摸（心情 +9，出现 `Purr~` 气泡）；
  右键菜单提供喂食、抚摸、哄睡/叫醒、状态查看、隐藏、退出。
- **状态系统**：饥饿、精力、心情三条状态条常驻窗口底部，随时间衰减；睡觉时精力恢复。
- **JSON 存档**：每 20 秒及退出时写入 `%APPDATA%\DeskToy\state.json`；启动时恢复数值、位置、
  置顶与可见性；离线衰减有上限，避免长时间未启动后数值直接归零。
- **托盘图标菜单**：显示/隐藏宠物、总在最前（勾选）、退出；双击托盘图标切换显示。
- **素材可替换**：优先读取 exe 同目录的 `assets\frames\...`，找不到时回退到内嵌资源，
  因此 exe 单独复制也能运行。
- **高 DPI**：按系统 DPI 缩放窗口与绘制内容。

![睡觉状态](docs/wine-sleep.png)

三组占位帧预览（上：待机 / 中：走动 / 下：睡觉）：

![占位动画帧](docs/preview_frames.png)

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

解压 `release/DeskToy-0.1.0-win64.zip` 后双击 `DeskToy.exe`。

- 首次启动出现在主屏右下角（任务栏上方），无边框、透明背景、默认置顶。
- 左键拖动移动位置；左键单击抚摸；右键打开互动菜单。
- 托盘区右键图标：显示/隐藏、总在最前、退出；双击图标切换显示。
- 如果误点了“隐藏宠物”，从托盘菜单选择“显示宠物”即可恢复。
- 状态文件：`%APPDATA%\DeskToy\state.json`；日志：`%APPDATA%\DeskToy\desktoy.log`。
- exe 未做代码签名，Windows SmartScreen 可能提示“未知发布者”，选择“更多信息 → 仍要运行”。

## 替换宠物素材

目录结构：

```text
assets/
  icon.ico                 # 构建时内嵌的托盘图标（运行时不读取外部图标）
  frames/
    idle/frame_00.png ...  # 待机
    walk/frame_00.png ...  # 走动
    sleep/frame_00.png ... # 睡觉
```

规则：

- PNG，32 位 RGBA，透明背景；推荐 128×128（程序会缩放到窗口内 140×140 的逻辑区域）。
- 文件名必须是连续的 `frame_00.png`、`frame_01.png`……；程序从 0 开始读取，
  遇到缺号停止，最多 64 帧。每个状态至少 1 帧，建议 ≥4 帧。
- 外部目录存在且能解码时优先使用；否则回退到 exe 内嵌的占位帧。
- 修改后重启程序生效；动画帧的内嵌副本不会自动更新，若要打包新素材需重新构建。
- 托盘图标来自 exe 内嵌资源；替换 `assets/icon.ico` 后需重新构建才会生效。
- 重新生成整套占位素材：`python3 tools/gen_assets.py`。

## 存档格式

```json
{
  "version": 1,
  "hunger": 78.25,
  "energy": 71.78,
  "mood": 91.97,
  "state": "sleep",
  "x": 818,
  "y": 578,
  "topmost": true,
  "visible": true,
  "lastSaved": 1797662543
}
```

- `hunger` / `energy` / `mood`：0–100。
- `state`：`idle` / `walk` / `sleep`，启动时据此恢复（睡觉且精力未满则继续睡）。
- `x` / `y`：窗口左上角物理像素坐标，越界会自动夹回显示器工作区。
- `lastSaved`：Unix 秒；用于计算离线衰减（单次最多按 12 小时计，且每项衰减有上限）。

## 项目结构

```text
CMakeLists.txt              CMake 工程（Win32 GUI、静态链接、资源编译）
build.sh                    Linux 交叉编译脚本
package.sh                  生成可运行 zip
cmake/mingw-w64-x86_64.cmake
src/
  main.cpp                  WinMain、GDI+ 生命周期
  pet_window.h/.cpp         分层窗口、渲染、状态机、交互、托盘与菜单
  assets.h/.cpp             PNG 帧加载（磁盘优先，内嵌回退）
  state.h/.cpp              极简 JSON 读写与原子保存
  util.h/.cpp               路径、日志、格式化
  resource.h                资源 ID
res/app.rc                  图标、帧 RCDATA、版本信息
assets/                     占位帧与图标
tools/gen_assets.py         纯 Python 程序化素材生成器（无第三方依赖）
docs/                       预览图与 Wine 运行截图
```

## 已验证 / 未验证

已在当前 Linux 沙箱验证：

- MinGW-w64 GCC 14.2 交叉编译成功，产物为 PE32+ x86-64；依赖检查仅系统 DLL。
- Wine 10 + Xvfb 中：窗口透明分层渲染、待机动画、点击抚摸（`mood` 从 75 变为 83.8 并写入 JSON）、
  拖动改变窗口位置、右键菜单选择“哄睡”进入睡觉动画、菜单“退出”正常结束进程。
- 退出后重新启动：从 JSON 恢复睡觉状态、位置 `818,578` 与状态数值。
- 仅复制 exe（不带 `assets/`）时仍能从内嵌 RCDATA 加载三组动画。
- 自主走动：观察到窗口 x 坐标从 818 → 675 连续变化，y 保持不变。

未验证 / 已知限制：

- **没有真实 Windows 机器可用**，未在物理 Windows 10/11 上人工验证；以上均为 Wine 结果。
- Wine 环境缺少 32 位组件与 Explorer 系统托盘，**托盘菜单未能实测**；相关代码为常规
  `Shell_NotifyIconW` + `TrackPopupMenu` 实现。Wine 下中文菜单因缺少 CJK 字体显示为方框，
  Windows 有中文字体时正常。
- 任务栏/Explorer 重启后的托盘图标重建、多显示器热插拔、开机自启、安装器未实现。
- 未做代码签名；占位素材风格为 MVP 演示，可自行替换。

## 开发说明

- 渲染路径：GDI+ 绘制到 32bpp PARGB DIB Section，再以 `ULW_ALPHA` 调用
  `UpdateLayeredWindow`；透明像素不参与命中测试。
- 帧率：定时器 33ms（约 30 FPS）；待机 0.16s/帧、走动 0.09s/帧、睡觉 0.45s/帧。
- 走动速度约 42 px/s，实际按 DPI 缩放；活动范围限制在当前显示器工作区。
- 状态衰减（醒着，每秒）：饥饿 -0.020、精力 -0.012、心情 -0.015，低饥饿/低精力会加速掉心情；
  睡觉时精力 +0.35/s。
