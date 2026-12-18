# 1. 前置条件与宿主配置

> **简体中文** · [English](en/01-requirements.md)

本页说明在免 Root Android 平板上构建 Debian 13 + KDE Plasma 6 桌面所需的宿主软件、关键显示/输入设置以及可选的 PC 端 ADB 辅助通道。

## 硬件与系统要求

| 项目 | 建议配置 | 说明 |
| :--- | :--- | :--- |
| CPU 架构 | ARM64（`aarch64`） | 骁龙 870 及以上中高端 SoC 体验流畅 |
| GPU | Adreno / 支持 Vulkan 或 OpenGL ES 3.x | 默认启用 `virglrenderer-android` 硬件加速 |
| 可用内存 | ≥ 6 GB（容器可用 ≥ 5 GB） | KDE Plasma 6 + Chromium + WPS/Obsidian 并发约占 2.5～3.5 GB |
| 可用存储 | ≥ 15 GB | Debian 13 + KDE Plasma 6 + 全套办公软件与字体实测约占 6～8 GB |
| 宿主系统 | Android 12+ / HyperOS / MIUI / OriginOS | 需关闭 Termux 的后台省电限制，防止容器进程被系统清理 |

## 1. 安装宿主应用

务必从 **F-Droid** 或 **GitHub Releases** 获取以下两款应用（不要使用 Google Play 商店中已停更的旧版 Termux）：

| 应用 | 用途 | 获取渠道 |
| :--- | :--- | :--- |
| **Termux** | Android Linux 终端与容器宿主 | F-Droid / GitHub (`termux/termux-app`) |
| **Termux-X11** | 高性能原生 X11 显示客户端（支持硬件缩放） | GitHub (`termux/termux-x11` nightly APK) |

> [!IMPORTANT]
> **Termux-X11** 中的 `X11` 指的是 Linux 标准的 **X Window System 第 11 版协议**，与 Debian 13 或 Android 版本号无关，不存在“Termux-X13”。使用官方持续更新的 nightly 构建即可。

## 2. 配置 Termux 基础包与存储权限

打开 Termux，执行存储授权与基础软件包安装：

```bash
# 授予访问 Android 内部存储 (/sdcard) 的权限
termux-setup-storage

# 切换为国内镜像源（推荐清华 TUNA，提升下载速度）
termux-change-repo

# 更新基础包并安装 X11 仓库、GPU 加速服务、音频与容器工具
pkg update -y && pkg upgrade -y
pkg install -y x11-repo
pkg install -y termux-x11-nightly proot-distro pulseaudio virglrenderer-android angle-android openssh
```

> [!NOTE]
> 在 `pkg upgrade` 过程中若弹出 `openssl.cnf (Y/I/N/O/D/Z) [default=N] ?`，直接输入 `Y` 并回车采用维护者新配置。

> [!IMPORTANT]
> **Termux 首次装 `openssh` 避坑**：必须先执行 `pkg upgrade -y` 完成 `libopenssl` 等基础库升级，**再**安装 `openssh` 并启动 `sshd`，否则旧版 `libcrypto.so.4` 缺失会导致 `sshd` 启动失败。若启动仍报 `no hostkeys available`，补执行 `ssh-keygen -A` 生成主机密钥后再 `sshd`。

## 3. 配置 Termux-X11 显示缩放与外部鼠标（关键）

Android 平板普遍为 2K/2.5K 高分屏，Linux 下 GTK、Qt、Electron 应用各自读取不同的缩放变量，容易出现界面大小不统一、按钮过小难以点击的问题。**最治本的方法是在 Termux-X11 宿主端开启硬件全局缩放**：

打开 **Termux-X11** → 点击右上角齿轮 **Preferences**：

| 设置项 | 推荐值 | 作用 |
| :--- | :--- | :--- |
| `Display resolution mode` | **`Scaled`** | 启用宿主级统一缩放，KDE、WPS 365、Chromium 100% 同步放大 |
| `Display scale` | **`150%` ～ `175%`** | 适配 2560×1600 平板屏幕（实测逻辑分辨率约 `1424×785`，触控与键鼠均舒适） |
| `Capture external pointer when possible` | **开启** | 解决 Android 外接鼠标右键默认变成“返回键”的问题，使其成为真正的桌面右键菜单 |
| `Touchscreen input mode` | `Direct touch` 或 `Simulated touchpad` | 纯触控时双指轻点即可呼出右键菜单 |

## 3.5 Android 12–14 幽灵进程限制放宽（防 `Signal 9` 强杀，关键）

Android 12 起，系统对后台「幽灵进程」数量有严格限制，超限即向 Termux 全部子进程发送 `Signal 9` 强杀——KDE Plasma、VirGL、PulseAudio 等后台进程会在切后台或开新应用后集体死亡，容器「莫名闪退」几乎全部源于此。需通过 ADB 一次性放宽限制：

```powershell
# Windows 电脑端（平板插 USB，已授权 ADB）
adb shell device_config put activity_manager max_phantom_processes 2147483647
adb shell settings put global settings_enable_monitor_phantom_procs false
```

> [!WARNING]
> 部分设备重启后该设置会回滚，重启平板后需重新执行一次。Android 14（Redmi K70 实测）同样适用且必要。

## 3.6 `Termux:Widget` 手机桌面一键中文启停图标（可选但强烈推荐）

无需每次打开 Termux 手敲命令，直接在手机桌面点击图标启停桌面：

1. 从 **F-Droid** 安装 **`Termux:Widget`**（必须与 Termux **同签名**，即同为 F-Droid 版；Play 版与 F-Droid 版签名不同会互相不可见）；
2. 在 Termux 中执行仓库脚本 [`scripts/termux/setup-shortcuts.sh`](../scripts/termux/setup-shortcuts.sh)，自动在 `~/.shortcuts/` 下创建 4 个带序号的中文快捷方式：
   - `1-启动KDE桌面`（调用 `start-linux.sh`）
   - `2-开启RDP远程`（调用 `start-rdp.sh`，**内置自动保活 `sshd`**，ADB 断连后远程通道不掉线）
   - `3-关闭KDE桌面`（调用 `stop-linux.sh`）
   - `4-关闭RDP远程`（调用 `stop-rdp.sh`）
3. 长按桌面空白处 → 添加 **Termux:Widget** 小部件 → 把 4 个带序号按钮钉到桌面即可一键启停。

> [!IMPORTANT]
> **HyperOS / MIUI 必须为 `Termux:Widget` 开启两项权限**：①「后台弹出界面」；②「显示在其他应用的上层 / 悬浮窗」。缺任一项，点击桌面图标时脚本静默无响应。

## 3.7 国产 ROM 后台限制与悬浮窗权限（ADB 一键放开，含 vivo OriginOS 实测入口）

**vivo OriginOS（vivo Y500（V2506A）实测）** 图形界面入口：「设置 → 电池 → 后台耗电管理 → **允许后台高耗电**」，将 Termux、Termux-X11、Termux:Widget 三件全部设为允许；HyperOS / MIUI 则在「自启动管理 + 省电策略」中同样放开。

若不想逐项点设置，可在已授权 ADB 的电脑端一条命令同时完成 **电池白名单 + 后台运行（`RUN_ANY_IN_BACKGROUND`）+ 悬浮窗（`SYSTEM_ALERT_WINDOW`）** 三项放开：

```bash
adb shell 'for p in com.termux com.termux.x11 com.termux.widget; do dumpsys deviceidle whitelist +$p; appops set $p RUN_ANY_IN_BACKGROUND allow; appops set $p SYSTEM_ALERT_WINDOW allow; done'
```

> [!TIP]
> 该命令与 3.5 节的幽灵进程放宽互补：幽灵进程放宽解决 `Signal 9` 强杀，本节解决省电清理与桌面图标静默无响应。vivo Y500（V2506A）实测两者叠加后 KDE 桌面切后台零闪退。

## 4. 可选：通过 USB ADB 开启 PC 端 SSH 与代理通道

如果在电脑上批量操作、传大文件或借助电脑代理拉取 Debian 镜像，可通过 USB 线开启 ADB 端口转发：

```powershell
# 在 Termux 中设置登录密码并启动 sshd（监听 8022）
# passwd && sshd

# 在 Windows 电脑端将平板 8022 转发到本地
adb forward tcp:8022 tcp:8022

# （可选）若平板直连 Docker Hub 超时，可临时借用电脑本地代理端口（如 7897）
adb reverse tcp:7897 tcp:7897
# 用完后取消代理借用：
adb reverse --remove tcp:7897
```

下一步：[02. Debian 13 容器与 VirGL GPU 加速](./02-debian-gpu.md)
