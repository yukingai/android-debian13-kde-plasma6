# 1. 前置条件与宿主配置

本页说明在免 Root Android 平板上构建 Debian 13 + KDE Plasma 6 桌面所需的宿主软件、关键显示/输入设置以及可选的 PC 端 ADB 辅助通道。

## 硬件与系统要求

| 项目 | 建议配置 | 说明 |
| :--- | :--- | :--- |
| CPU 架构 | ARM64（`aarch64`） | 骁龙 870 及以上中高端 SoC 体验流畅 |
| GPU | Adreno / 支持 Vulkan 或 OpenGL ES 3.x | 默认启用 `virglrenderer-android` 硬件加速 |
| 可用内存 | ≥ 6 GB（容器可用 ≥ 5 GB） | KDE Plasma 6 + Chromium + WPS/Obsidian 并发约占 2.5～3.5 GB |
| 可用存储 | ≥ 15 GB | Debian 13 + KDE Plasma 6 + 全套办公软件与字体实测约占 6～8 GB |
| 宿主系统 | Android 12+ / HyperOS / MIUI | 需关闭 Termux 的后台省电限制，防止容器进程被系统清理 |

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

## 3. 配置 Termux-X11 显示缩放与外部鼠标（关键）

Android 平板普遍为 2K/2.5K 高分屏，Linux 下 GTK、Qt、Electron 应用各自读取不同的缩放变量，容易出现界面大小不统一、按钮过小难以点击的问题。**最治本的方法是在 Termux-X11 宿主端开启硬件全局缩放**：

打开 **Termux-X11** → 点击右上角齿轮 **Preferences**：

| 设置项 | 推荐值 | 作用 |
| :--- | :--- | :--- |
| `Display resolution mode` | **`Scaled`** | 启用宿主级统一缩放，KDE、WPS、ONLYOFFICE、Chromium 100% 同步放大 |
| `Display scale` | **`150%` ～ `175%`** | 适配 2560×1600 平板屏幕（实测逻辑分辨率约 `1424×785`，触控与键鼠均舒适） |
| `Capture external pointer when possible` | **开启** | 解决 Android 外接鼠标右键默认变成“返回键”的问题，使其成为真正的桌面右键菜单 |
| `Touchscreen input mode` | `Direct touch` 或 `Simulated touchpad` | 纯触控时双指轻点即可呼出右键菜单 |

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
