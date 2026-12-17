# Android Pad Debian 13 + KDE Plasma 6 配置指南

在免 Root 的 Android 平板上，基于 **Termux + proot-distro（Debian 13 `trixie` ARM64）+ Termux-X11 + VirGL GPU 硬件加速** 直接构建现代化的 **KDE Plasma 6** 桌面环境，实现完整的 PC 级办公（WPS Office 365、ONLYOFFICE）、Markdown 知识库（Obsidian）、桌面级浏览器（Chromium）、原生安卓存储互通以及 Windows `mstsc` RDP 远程桌面接入。

本仓库文档参考 [UniXNU](https://unixnu.com/) 的工程文档风格编写，**跳过 Xfce 等老旧桌面弯路，默认启用 Android GPU 硬件加速，直接从 KDE Plasma 6 起步**。

## 验证环境

**已验证基线设备（双设备实测）：**

| 项目 | 设备 1（首发基线） | 设备 2（升级复现） |
| :--- | :--- | :--- |
| 设备型号 | Xiaomi Pad 5 Pro（`M2105K81AC`，board `kona`） | Redmi K70（`23113RKC6C`） |
| SoC | Qualcomm Snapdragon 870 | Qualcomm Snapdragon 8 Gen 2 |
| GPU | Adreno 650 | Adreno 740 |
| 宿主系统 | HyperOS 1.0（`V816` / Android 13，免 Root） | HyperOS（Android 14，免 Root） |
| GPU 验收 | `virgl (Adreno (TM) 650)` / OpenGL 4.3 / GLES 3.2 | `virgl (Adreno (TM) 740)` / OpenGL 4.3 / GLES 3.2 |
| 渲染性能 | VirGL 硬件加速流畅 | `glmark2-es2` 93～156 FPS |

**双设备共用实测规格：**

| 项目 | 实测规格 |
| :--- | :--- |
| 容器发行版 | Debian GNU/Linux 13（`trixie`，`aarch64`） |
| 图形加速 | `virglrenderer-android` + `GALLIUM_DRIVER=virpipe`（OpenGL 4.3 / OpenGL ES 3.2） |
| 桌面环境 | KDE Plasma 6.3.6（`startplasma-x11` + `kwin_x11` + `BreezeDark` + `Papirus-Dark`） |
| 远程桌面 | `xrdp` + `x11vnc`（共享 `:0` 会话，兼容 Windows `mstsc`） |

## 架构概览

```mermaid
flowchart LR
  A["Android 宿主 (HyperOS / Termux)"] --> B["Termux-X11 :0 (硬件 Scaled 缩放 + 外部指针捕获)"]
  A --> C["virgl_test_server_android (Adreno GPU 渲染桥接)"]
  A --> D["PulseAudio TCP :4713 (音频回环)"]
  A --> E["proot-distro Debian 13 (aarch64)"]
  E --> F["KDE Plasma 6.3.6 (kwin_x11 + plasmashell)"]
  F --> G["生产力套件: WPS / ONLYOFFICE / Obsidian / Chromium"]
  E --> H["/sdcard <-> ~/共享工作区 (零复制双向读写)"]
  F --> I["x11vnc :5900 -> xrdp :3389 (Windows mstsc 直连)"]
```

## 文档目录

按照从零构建到日常使用的顺序阅读：

| 章节 | 文档 | 内容概要 |
| :--- | :--- | :--- |
| **1. 准备环境** | [01. 前置条件与宿主配置](./docs/01-requirements.md) | Termux、Termux-X11 安装，高分屏全局缩放、外部鼠标右键捕获与可选 ADB 通道 |
| **2. 容器与 GPU** | [02. Debian 13 容器与 VirGL GPU 加速](./docs/02-debian-gpu.md) | 容器部署、Debian 13 换源与证书修复、普通用户免密 `sudo`、时区与 GPU 加速验收 |
| **3. 桌面环境** | [03. 构建 KDE Plasma 6 桌面](./docs/03-kde-plasma.md) | 直接安装 KDE Plasma 6、禁用 KWin GLX 合成防崩溃、禁用 `proot` 锁屏死循环、一键启停脚本、Fcitx5 中文输入法、类 Win11 任务视图与多虚拟桌面 |
| **4. 软件与互通** | [04. 生产力软件、Windows 字体与存储互通](./docs/04-apps-and-fonts.md) | Chromium、ONLYOFFICE、WPS 365、Obsidian 部署，`--no-sandbox` 适配，Windows 字体导入，`/sdcard` 书签 |
| **5. 远程协助** | [05. RDP 远程桌面（xrdp + x11vnc）](./docs/05-remote-desktop.md) | 绕开 `proot` PAM 限制，保留平板 GPU 渲染，Windows `mstsc` 通过 USB / Wi-Fi 直连平板桌面 |
| **6. 经验复盘** | [06. 有效方法、可用软件与踩坑复盘](./docs/06-lessons-and-pitfalls.md) | 全流程有效方案汇总、实测软件矩阵、走过的弯路与 12 个真实大坑根因解析 |

## 仓库目录结构

```text
.
├── README.md                          # 项目总览与导航
├── .gitignore                         # 排除本地 HTML 参考、大体积 .deb 与临时凭据
├── docs/                              # UniXNU 风格工程配置文档（主线：KDE Plasma 6 + GPU）
│   ├── 01-requirements.md
│   ├── 02-debian-gpu.md
│   ├── 03-kde-plasma.md
│   ├── 04-apps-and-fonts.md
│   ├── 05-remote-desktop.md
│   └── 06-lessons-and-pitfalls.md
├── scripts/                           # 实测可用的自动化与启停脚本（无硬编码密码）
│   ├── termux/
│   │   ├── start-linux.sh             # 一键启动 VirGL + PulseAudio + Termux-X11 + KDE Plasma 6
│   │   ├── stop-linux.sh              # 一键停止容器与后台渲染服务
│   │   ├── start-rdp.sh               # 一键启动 x11vnc + xrdp 共享 :0 桌面
│   │   ├── stop-rdp.sh                # 一键停止远程桌面服务
│   │   └── setup-shortcuts.sh         # 创建 Termux:Widget 桌面一键中文启停快捷图标
│   ├── debian/
│   │   ├── setup-kde-plasma.sh        # 容器内初始化 KDE Plasma 6、中文、时区与稳定配置
│   │   ├── setup-sdcard-links.sh      # 配置 /sdcard 软链接与 KDE Dolphin 左侧书签
│   │   ├── setup-fcitx5.sh            # 容器内一键部署 Fcitx5 + 智能拼音中文输入法
│   │   ├── setup-taskview.sh          # 部署 rofi 窗口总览 + qdbus6 虚拟桌面（类 Win11 任务视图）
│   │   └── set-kde-clipboard          # KDE Klipper 剪贴板与 Windows 剪贴板同步辅助
│   └── windows/
│       ├── push_winfonts.py           # 从 Windows 提取 30 个办公字体一键推送到平板
│       ├── watch_clipboard.py         # 监听 Windows 剪贴板变化并推送（跨端剪贴板同步）
│       └── sync_clipboard.ps1         # Windows 剪贴板同步 PowerShell 辅助脚本
```
