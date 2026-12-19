# DeskToy — Windows 原生桌面宠物 MVP

一个不依赖 Electron / Tauri / WebView 的 Windows 桌面宠物。使用 **C++17 + Win32 API + GDI+**，
通过 `UpdateLayeredWindow` 实现逐像素透明、无边框、可置顶的宠物窗口，并用 MinGW-w64
交叉编译为 **x64 单文件 exe**（C/C++ 运行库静态链接，不要求用户安装 VC++ 运行库）。

当前形象是程序化生成的 **成年女仆**：约 6.5 头身、圆润柔和的脸型与身形，栗色侧分刘海与低侧发、
白色荷叶边女仆发饰、深蓝长款女仆裙、白色围裙、白手套与玛丽珍鞋。几何插画风格，
整体端庄优雅，角色完整着装，不做暴露或性化表现。

![待机状态](docs/wine-idle.png)

> 截图来自 Linux 沙箱中的 Wine 10 + Xvfb 实际运行。透明区域的黑色背景是虚拟桌面，
> 不是素材背景；在真实 Windows 桌面上会与壁纸自然融合。

## 功能

- **四组动画**：待机（8 帧）、走动（8 帧）、睡觉（6 帧）、点击害羞反应（6 帧）。
- **自主行为**：待机一段时间后随机来回走动；精力过低会自动睡觉；睡觉恢复精力，精力充足后醒来。
- **鼠标交互**：按住拖动窗口；左键单击触发含蓄的害羞/被抚摸反应（低头、浅笑、脸红，
  双手叠放，心情 +9，气泡 `Fufu~`，不使用夸张特效）；右键菜单提供喂食、抚摸、
  哄睡/叫醒、状态查看、隐藏、退出。
- **状态系统**：饥饿、精力、心情三条状态条常驻窗口底部，随时间衰减；睡觉时精力恢复。
- **JSON 存档**：每 20 秒及退出时写入 `%APPDATA%\DeskToy\state.json`；启动时恢复数值、位置、
  置顶与可见性；离线衰减有上限，避免长时间未启动后数值直接归零。
- **托盘图标菜单**：显示/隐藏宠物、总在最前（勾选）、退出；双击托盘图标切换显示。
- **素材可替换**：优先读取 exe 同目录的 `assets\frames\...`，找不到时回退到内嵌资源，
  因此 exe 单独复制也能运行。
- **高 DPI**：按系统 DPI 缩放窗口与绘制内容。

| 待机 | 点击害羞反应 | 睡觉 |
| --- | --- | --- |
| ![待机](docs/wine-idle.png) | ![点击](docs/wine-pet.png) | ![睡觉](docs/wine-sleep.png) |

四组占位帧预览（第 1 行待机 / 第 2 行走动 / 第 3 行睡觉 / 第 4 行点击反应）：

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

解压 `release/DeskToy-0.3.0-win64.zip` 后双击 `DeskToy.exe`。

- 首次启动出现在主屏右下角（任务栏上方），无边框、透明背景、默认置顶。
- 左键拖动移动位置；左键单击触发害羞反应；右键打开互动菜单。
- 托盘区右键图标：显示/隐藏、总在最前、退出；双击图标切换显示。
- 如果误点了“隐藏宠物”，从托盘菜单选择“显示宠物”即可恢复。
- 状态文件：`%APPDATA%\DeskToy\state.json`；日志：`%APPDATA%\DeskToy\desktoy.log`。
- exe 未做代码签名，Windows SmartScreen 可能提示“未知发布者”，选择“更多信息 → 仍要运行”。

## 用美术或 AI 序列帧替换占位图

### 目录与命名

```text
assets/
  icon.ico                 # 构建时内嵌的托盘图标（运行时不读取外部图标）
  frames/
    idle/frame_00.png ...  # 待机循环
    walk/frame_00.png ...  # 走动循环
    sleep/frame_00.png ... # 睡觉循环
    pet/frame_00.png ...   # 点击害羞/被抚摸反应，播放约 1.4 秒后回到待机
```

- 文件名必须连续：`frame_00.png`、`frame_01.png`……，从 0 开始，遇到缺号即停止，最多 64 帧。
- 每个状态至少 1 帧，建议 4–8 帧。`pet` 是点击时的一次性反应，建议 4–8 帧的低头浅笑/脸红，
  保持含蓄，不使用夸张特效。
- 替换外部 `assets/frames` 后重启程序即可，**不需要重新编译**；内置资源只在外部目录缺失时使用。

### 尺寸与锚点

- 画布：**128×128 PNG，32 位 RGBA，透明背景**。其他正方形尺寸也能用，程序会缩放进窗口内
  140×140 的显示区域；但同一套帧必须尺寸一致。
- 锚点：角色水平中心在 **x = 64**，脚底/底部基准线在 **y ≈ 122**（底部留约 6 px 透明边）。
  所有帧必须使用相同的画布和锚点，否则播放时会上下/左右跳动。
- 建议角色主体控制在 `x ≈ 18–110`、`y ≈ 18–122` 内，四周留透明边；阴影可选，但各帧要一致。
- 不要裁掉头发、裙摆、手套等动画元素；也不要把不同尺寸的帧混在同一目录。

### 帧率

程序按帧时长推进，不读取 PNG 元数据。当前占位素材的节奏：

| 状态 | 每帧时长 | 约合帧率 | 播放方式 |
| --- | --- | --- | --- |
| `idle` | 0.16 s | 6.25 FPS | 循环 |
| `walk` | 0.09 s | 11.1 FPS | 循环 |
| `sleep` | 0.45 s | 2.2 FPS | 循环 |
| `pet` | 0.12 s | 8.3 FPS | 点击触发，循环约 1.4 s 后回待机 |

- 动画总时长 = 帧数 × 每帧时长；可通过增删帧调整节奏（改代码中的帧时长需重新编译）。
- 走动动画不必绘制位移，程序会自动移动窗口；只需画交替迈步/身体起伏。
- 需要面向左/右时，程序只在走动时水平翻转整帧，因此左右朝向不必各画一套。

### 美术 / AI 生成流程

1. 用同一角色设定、同一画风、同一比例生成每个状态的序列帧，保持发饰、围裙、裙摆轮廓一致。
2. 输出为正方形透明背景 PNG，角色脚底对齐同一基线，不要带文字、水印或对话框（气泡由程序绘制）。
3. 按上面的命名放入 `assets/frames/<state>/`，重启 `DeskToy.exe` 检查循环是否连贯、锚点是否稳定。
4. 若要随安装包分发新素材，再把这套文件放进仓库并重新构建；`assets/icon.ico` 目前只在构建时内嵌，
   替换后必须重新编译。
5. 重新生成当前这套程序化女仆占位素材：`python3 tools/gen_assets.py`。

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
- `state`：`idle` / `walk` / `sleep`，启动时据此恢复（睡觉且精力未满则继续睡）；
  点击反应是临时的，不会写入存档。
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
assets/                     女仆占位帧与图标
tools/gen_assets.py         纯 Python 程序化素材生成器（无第三方依赖）
docs/                       预览图与 Wine 运行截图
```

## 已验证 / 未验证

已在当前 Linux 沙箱验证：

- MinGW-w64 GCC 14.2 交叉编译成功，产物为 PE32+ x86-64；依赖检查仍仅系统 DLL。
- 女仆帧由 `gen_assets.py` 重新生成（约 6.5 头身），idle/walk/sleep/pet 四组均从外部目录加载成功。
- Wine 10 + Xvfb 中：分层透明渲染、待机、点击害羞反应（`Fufu~` 气泡、低头、浅笑、脸红，
  `mood` 80 → 88.94 并写入 JSON）、右键菜单选择“哄睡”进入睡觉动画、菜单“退出”正常结束进程。
- 退出后重新启动：从 JSON 恢复睡觉状态与位置 `818,578`。
- 仅复制 exe（不带 `assets/`）时仍能从内嵌 RCDATA 加载四组动画。
- 自主走动：窗口 x 坐标连续变化，y 保持不变。
- 体积：exe 约 1.23 MB，0.3.0 压缩包约 636 KB；比上一版 0.2.0（约 847 KB）更小，未见膨胀。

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
- 帧率：定时器 33ms（约 30 FPS）；待机 0.16s/帧、走动 0.09s/帧、睡觉 0.45s/帧、
  点击反应 0.12s/帧。
- 走动速度约 42 px/s，实际按 DPI 缩放；活动范围限制在当前显示器工作区。
- 状态衰减（醒着，每秒）：饥饿 -0.020、精力 -0.012、心情 -0.015，低饥饿/低精力会加速掉心情；
  睡觉时精力 +0.35/s。
