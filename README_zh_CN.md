<div align="center">

<img src="assets/images/logo.svg" alt="Android Debian 13 KDE Plasma 6" width="88">

# Android Debian 13 + KDE Plasma 6

免 Root 在 Android 手机/平板上零弯路部署 Debian 13 (`trixie`) + KDE Plasma 6 + VirGL GPU 硬件加速桌面与 Windows RDP 远程办公环境。

[English](README.md) · **简体中文**

[![Debian](https://img.shields.io/badge/Debian-13%20trixie-A81D33?style=flat-square&logo=debian&logoColor=white)](https://www.debian.org/releases/trixie/)
[![KDE Plasma](https://img.shields.io/badge/KDE%20Plasma-6.3.6-1D99F3?style=flat-square&logo=kde&logoColor=white)](https://kde.org/plasma-desktop/)
[![GPU](https://img.shields.io/badge/GPU-VirGL%20%28Adreno%20%26%20Mali%29-4C1D3A?style=flat-square)](#三设备实测基线)
[![Android](https://img.shields.io/badge/Android-13%20--%2015%20%28No%20Root%29-3DDC84?style=flat-square&logo=android&logoColor=white)](#三设备实测基线)
[![License](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)](LICENSE)

[核心特性](#核心特性) · [实测基线](#三设备实测基线) · [实机预览](#实机预览) · [快速开始](#快速开始) · [完整文档](#文档目录) · [脚本清单](#脚本清单)

</div>

<p align="center"><img alt="Debian 13 KDE Plasma 6 桌面实机预览" src="assets/images/hero-desktop.png" width="92%"></p>

## 核心特性

- **免 Root 部署**：全程基于 Termux + proot-distro（Debian 13 `trixie` ARM64）+ Termux-X11，不动引导、不刷机，HyperOS / OriginOS 均实测通过。
- **VirGL GPU 硬件加速**：`virglrenderer-android` + `GALLIUM_DRIVER=virpipe`，Adreno 与 Mali 双架构实测通过（OpenGL 4.3 / GLES 3.2），拒绝 llvmpipe 软渲染。
- **KDE Plasma 6 稳定运行**：直接从 Plasma 6.3.6 起步，禁用 KWin GLX 合成防崩溃、禁用 `proot` 锁屏死循环，防崩防锁屏。
- **统一生产力套件**：WPS 365（唯一 Office）+ Obsidian Markdown 知识库 + Chromium 桌面级浏览器。
- **Windows 30 字体 + `/sdcard` 互通**：一键推送 30 个办公字体，`/sdcard` 与 `~/共享工作区` 零复制双向读写。
- **USB / Wi-Fi RDP 远程桌面**：`xrdp` + `x11vnc` 共享 `:0` 会话，Windows `mstsc` 直连，自动中文剪贴板同步。
- **Termux:Widget 一键按钮**：带序号的桌面中文快捷图标，一键启停桌面与远程服务。

## 三设备实测基线

| 设备 | 型号 / SoC | GPU | 宿主系统 | VirGL 验收结果 |
| :--- | :--- | :--- | :--- | :--- |
| Xiaomi Pad 5 Pro | `M2105K81AC` · `kona` / Snapdragon 870 | Adreno 650 | HyperOS 1.0 · Android 13（免 Root） | `virgl`（Adreno (TM) 650），OpenGL 4.3 Compatibility / GLES 3.2 / Mesa 25.0.7，`glmark2-es2` 最高 **173 FPS，Score 154**，256 MiB 同步写入 **727 MB/s** |
| Redmi K70 | `23113RKC6C` · `kalama` / Snapdragon 8 Gen 2 | Adreno 740 | HyperOS · Android 14（免 Root） | `virgl`，`glmark2-es2` 93～156 FPS，Score 124 |
| vivo Y500 (`V2506A`) | `mt6878` | ARM Mali-G615 MC2 | OriginOS · Android 15（免 Root） | `virgl`（零回退），`glmark2-es2` 39～98 FPS，**Score 83**，256 MiB 同步写入 **389 MB/s** |

**三设备共用实测规格：**

| 项目 | 实测规格 |
| :--- | :--- |
| 容器发行版 | Debian GNU/Linux 13（`trixie`，`aarch64`） |
| 图形加速 | `virglrenderer-android` + `GALLIUM_DRIVER=virpipe`（OpenGL 4.3 / OpenGL ES 3.2） |
| 桌面环境 | KDE Plasma 6.3.6（`startplasma-x11` + `kwin_x11` + `BreezeDark` + `Papirus-Dark`） |
| 远程桌面 | `xrdp` + `x11vnc`（共享 `:0` 会话，兼容 Windows `mstsc`） |

## 实机预览

| 全中文 KDE 6 菜单 | WPS 365 与共享工作区 | htop + VirGL + xrdp 运行态 |
| :---: | :---: | :---: |
| <img alt="全中文 KDE 6 菜单" src="assets/images/kde-menu.png" width="100%"> | <img alt="WPS 365 与共享工作区" src="assets/images/wps-office.png" width="100%"> | <img alt="htop + VirGL + xrdp 运行态" src="assets/images/htop-virgl.png" width="100%"> |

## 架构概览

```mermaid
flowchart LR
  A["Android 宿主 (HyperOS / OriginOS / Termux)"] --> B["Termux-X11 :0 (硬件 Scaled 缩放 + 外部指针捕获)"]
  A --> C["virgl_test_server_android (Adreno / Mali GPU 渲染桥接)"]
  A --> D["PulseAudio TCP :4713 (音频回环)"]
  A --> E["proot-distro Debian 13 (aarch64)"]
  E --> F["KDE Plasma 6.3.6 (kwin_x11 + plasmashell)"]
  F --> G["生产力套件: WPS 365 / Obsidian / Chromium"]
  E --> H["/sdcard <-> ~/共享工作区 (零复制双向读写)"]
  F --> I["x11vnc :5900 -> xrdp :3389 (Windows mstsc 直连)"]
```

## 快速开始

> 完整细节请按顺序阅读 [文档目录](#文档目录)，以下为核心链路速览。

1. **宿主准备**：安装 Termux 与 Termux-X11，配置高分屏全局缩放、外部鼠标右键捕获（[docs/01](./docs/01-requirements.md)）。
2. **容器与 GPU**：部署 Debian 13 `trixie` 容器，换源、免密 `sudo`、启动 VirGL 硬件加速并完成 GPU 验收（[docs/02](./docs/02-debian-gpu.md)）。
3. **桌面环境**：容器内初始化 KDE Plasma 6、中文与稳定配置，一键启动（[docs/03](./docs/03-kde-plasma.md)）。
4. **软件与互通**：安装 WPS 365 / Obsidian / Chromium，导入 Windows 字体，配置 `/sdcard` 互通（[docs/04](./docs/04-apps-and-fonts.md)）。
5. **远程桌面**：启动 xrdp + x11vnc，Windows `mstsc` 经 USB / Wi-Fi 直连（[docs/05](./docs/05-remote-desktop.md)）。
6. **一键按钮**：运行 `setup-shortcuts.sh` 生成 Termux:Widget 带序号中文快捷图标。

```bash
# Termux 侧：一键启动 VirGL + PulseAudio + Termux-X11 + KDE Plasma 6
./scripts/termux/start-linux.sh

# 容器侧：初始化 KDE Plasma 6、中文、时区与稳定配置
./scripts/debian/setup-kde-plasma.sh
```

## 文档目录

按照从零构建到日常使用的顺序阅读：

| 章节 | 文档 | 内容概要 |
| :--- | :--- | :--- |
| **1. 准备环境** | [01. 前置条件与宿主配置](./docs/01-requirements.md) | Termux、Termux-X11 安装，高分屏全局缩放、外部鼠标右键捕获与可选 ADB 通道 |
| **2. 容器与 GPU** | [02. Debian 13 容器与 VirGL GPU 加速](./docs/02-debian-gpu.md) | 容器部署、Debian 13 换源与证书修复、普通用户免密 `sudo`、时区与 GPU 加速验收 |
| **3. 桌面环境** | [03. 构建 KDE Plasma 6 桌面](./docs/03-kde-plasma.md) | 直接安装 KDE Plasma 6、禁用 KWin GLX 合成防崩溃、禁用 `proot` 锁屏死循环、一键启停脚本、Fcitx5 中文输入法、类 Win11 任务视图与多虚拟桌面 |
| **4. 软件与互通** | [04. 生产力软件、Windows 字体与存储互通](./docs/04-apps-and-fonts.md) | Chromium、WPS 365（唯一 Office）、Obsidian 部署，`--no-sandbox` 适配，Windows 字体导入，`/sdcard` 书签 |
| **5. 远程协助** | [05. RDP 远程桌面（xrdp + x11vnc）](./docs/05-remote-desktop.md) | 绕开 `proot` PAM 限制，保留设备 GPU 渲染，Windows `mstsc` 通过 USB / Wi-Fi 直连桌面 |
| **6. 经验复盘** | [06. 有效方法、可用软件与踩坑复盘](./docs/06-lessons-and-pitfalls.md) | 全流程有效方案汇总、实测软件矩阵、走过的弯路与 12 个真实大坑根因解析 |

## 脚本清单

实测可用的自动化与启停脚本（无硬编码密码）：

| 脚本 | 用途 |
| :--- | :--- |
| `scripts/termux/start-linux.sh` | 一键启动 VirGL + PulseAudio + Termux-X11 + KDE Plasma 6 |
| `scripts/termux/stop-linux.sh` | 一键停止容器与后台渲染服务 |
| `scripts/termux/start-rdp.sh` | 一键启动 x11vnc + xrdp 共享 `:0` 桌面 |
| `scripts/termux/stop-rdp.sh` | 一键停止远程桌面服务 |
| `scripts/termux/setup-shortcuts.sh` | 创建 Termux:Widget 桌面一键中文启停快捷图标（带序号） |
| `scripts/debian/setup-kde-plasma.sh` | 容器内初始化 KDE Plasma 6、中文、时区与稳定配置 |
| `scripts/debian/setup-sdcard-links.sh` | 配置 `/sdcard` 软链接与 KDE Dolphin 左侧书签 |
| `scripts/debian/setup-fcitx5.sh` | 容器内一键部署 Fcitx5 + 智能拼音中文输入法 |
| `scripts/debian/setup-taskview.sh` | 部署 rofi 窗口总览 + qdbus6 虚拟桌面（类 Win11 任务视图） |
| `scripts/debian/set-kde-clipboard` | KDE Klipper 剪贴板与 Windows 剪贴板同步辅助 |
| `scripts/windows/push_winfonts.py` | 从 Windows 提取 30 个办公字体一键推送到设备 |
| `scripts/windows/watch_clipboard.py` | 监听 Windows 剪贴板变化并推送（跨端剪贴板同步） |

## 许可证

本项目以 [MIT License](LICENSE) 开源发布。
