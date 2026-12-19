<div align="center">

<img src="assets/images/logo.svg" alt="Android Debian 13 KDE Plasma 6" width="88">

# Android Debian 13 + KDE Plasma 6

No-root Debian 13 (`trixie`) + KDE Plasma 6 + VirGL hardware-accelerated GPU desktop & Windows RDP workspace on Android smartphones and tablets.

**English** · [简体中文](README_zh_CN.md)

[![Debian](https://img.shields.io/badge/Debian-13%20trixie-A81D33?style=flat-square&logo=debian&logoColor=white)](https://www.debian.org/releases/trixie/)
[![KDE Plasma](https://img.shields.io/badge/KDE%20Plasma-6.3.6-1D99F3?style=flat-square&logo=kde&logoColor=white)](https://kde.org/plasma-desktop/)
[![GPU](https://img.shields.io/badge/GPU-VirGL%20%28Adreno%20%26%20Mali%29-4C1D3A?style=flat-square)](#verified-devices)
[![Android](https://img.shields.io/badge/Android-13%20--%2015%20%28No%20Root%29-3DDC84?style=flat-square&logo=android&logoColor=white)](#verified-devices)
[![License](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)](LICENSE)

[Features](#features) · [Verified Devices](#verified-devices) · [Screenshots](#screenshots) · [Quick Start](#quick-start) · [Documentation](#documentation) · [Scripts](#scripts)

</div>

<p align="center"><img alt="Debian 13 KDE Plasma 6 Desktop Preview" src="assets/images/hero-desktop.png" width="92%"></p>

## Features

- **No-root deployment**: everything runs on Termux + proot-distro (Debian 13 `trixie` ARM64) + Termux-X11 — no bootloader changes, no flashing. Verified on HyperOS / OriginOS devices.
- **VirGL GPU hardware acceleration**: `virglrenderer-android` + `GALLIUM_DRIVER=virpipe`, verified on both Adreno and Mali GPUs (OpenGL 4.3 / GLES 3.2). No llvmpipe software rendering fallback.
- **KDE Plasma 6 out of the box**: starts directly from Plasma 6.3.6, with KWin GLX compositing disabled to prevent crashes and the `proot` lock-screen loop neutralized.
- **Unified productivity suite**: WPS 365 (the only Office suite) + Obsidian Markdown knowledge base + Chromium desktop-grade browser.
- **30 Windows fonts + `/sdcard` interop**: push 30 office fonts in one command; zero-copy two-way read/write between `/sdcard` and `~/共享工作区` (shared workspace).
- **USB / Wi-Fi RDP remote desktop**: `xrdp` + `x11vnc` share the `:0` session, so Windows `mstsc` connects directly with automatic Chinese clipboard sync.
- **Termux:Widget one-tap buttons**: numbered Chinese shortcut icons on the home screen to start/stop the desktop and remote services.

## Verified Devices

| Device | Model / SoC | GPU | Host system | VirGL acceptance result |
| :--- | :--- | :--- | :--- | :--- |
| Xiaomi Pad 5 Pro | `M2105K81AC` · `kona` / Snapdragon 870 | Adreno 650 | HyperOS 1.0 · Android 13 (no root) | `virgl` (Adreno (TM) 650), OpenGL 4.3 Compatibility / GLES 3.2 / Mesa 25.0.7, `glmark2-es2` up to **173 FPS, Score 154**, 256 MiB sync write **727 MB/s** |
| Redmi K70 | `23113RKC6C` · `kalama` / Snapdragon 8 Gen 2 | Adreno 740 | HyperOS · Android 14 (no root) | `virgl`, `glmark2-es2` 93–156 FPS, Score 124 |
| vivo Y500 (`V2506A`) | `mt6878` | ARM Mali-G615 MC2 | OriginOS · Android 15 (no root) | `virgl` (zero fallback), `glmark2-es2` 39–98 FPS, **Score 83**, 256 MiB sync write **389 MB/s** |

**Shared verified configuration across all three devices:**

| Item | Verified configuration |
| :--- | :--- |
| Container distro | Debian GNU/Linux 13 (`trixie`, `aarch64`) |
| Graphics acceleration | `virglrenderer-android` + `GALLIUM_DRIVER=virpipe` (OpenGL 4.3 / OpenGL ES 3.2) |
| Desktop environment | KDE Plasma 6.3.6 (`startplasma-x11` + `kwin_x11` + `BreezeDark` + `Papirus-Dark`) |
| Remote desktop | `xrdp` + `x11vnc` (shared `:0` session, compatible with Windows `mstsc`) |

## Screenshots

| Fully localized KDE 6 menu | WPS 365 & shared workspace | htop + VirGL + xrdp runtime |
| :---: | :---: | :---: |
| <img alt="Fully localized KDE 6 menu" src="assets/images/kde-menu.png" width="100%"> | <img alt="WPS 365 & shared workspace" src="assets/images/wps-office.png" width="100%"> | <img alt="htop + VirGL + xrdp runtime" src="assets/images/htop-virgl.png" width="100%"> |

## Architecture

```mermaid
flowchart LR
  A["Android host (HyperOS / OriginOS / Termux)"] --> B["Termux-X11 :0 (hardware Scaled scaling + external pointer capture)"]
  A --> C["virgl_test_server_android (Adreno / Mali GPU rendering bridge)"]
  A --> D["PulseAudio TCP :4713 (audio loopback)"]
  A --> E["proot-distro Debian 13 (aarch64)"]
  E --> F["KDE Plasma 6.3.6 (kwin_x11 + plasmashell)"]
  F --> G["Productivity suite: WPS 365 / Obsidian / Chromium"]
  E --> H["/sdcard <-> ~/shared workspace (zero-copy two-way read/write)"]
  F --> I["x11vnc :5900 -> xrdp :3389 (direct Windows mstsc connection)"]
```

## Quick Start

> For full details, read the [Documentation](#documentation) in order. The core path at a glance:

1. **Host setup**: install Termux and Termux-X11; configure high-DPI global scaling and external mouse right-click capture ([docs/en/01](./docs/en/01-requirements.md)).
2. **Container & GPU**: deploy the Debian 13 `trixie` container, switch mirrors, enable passwordless `sudo`, start VirGL acceleration and pass GPU acceptance ([docs/en/02](./docs/en/02-debian-gpu.md)).
3. **Desktop environment**: initialize KDE Plasma 6, Chinese localization and stability configuration inside the container, with one-command startup ([docs/en/03](./docs/en/03-kde-plasma.md)).
4. **Apps & interop**: install WPS 365 / Obsidian / Chromium, import Windows fonts, and configure `/sdcard` interop ([docs/en/04](./docs/en/04-apps-and-fonts.md)).
5. **Remote desktop**: start xrdp + x11vnc; connect directly from Windows `mstsc` over USB / Wi-Fi ([docs/en/05](./docs/en/05-remote-desktop.md)).
6. **One-tap buttons**: run `setup-shortcuts.sh` to generate numbered Termux:Widget shortcuts.

```bash
# Termux side: one command to start VirGL + PulseAudio + Termux-X11 + KDE Plasma 6
./scripts/termux/start-linux.sh

# Container side: initialize KDE Plasma 6, Chinese localization, timezone and stability settings
./scripts/debian/setup-kde-plasma.sh
```

## Documentation

Read in order, from a blank device to daily use:

| Chapter | Document | Summary |
| :--- | :--- | :--- |
| **1. Host setup** | [01. Requirements & host configuration](./docs/en/01-requirements.md) | Termux and Termux-X11 installation, high-DPI global scaling, external mouse right-click capture, optional ADB channel |
| **2. Container & GPU** | [02. Debian 13 container & VirGL GPU acceleration](./docs/en/02-debian-gpu.md) | Container deployment, Debian 13 mirror switching and certificate fixes, passwordless `sudo` for regular users, timezone, GPU acceleration acceptance |
| **3. Desktop** | [03. Building the KDE Plasma 6 desktop](./docs/en/03-kde-plasma.md) | Installing KDE Plasma 6 directly, disabling KWin GLX compositing against crashes, neutralizing the `proot` lock-screen loop, start/stop scripts, Fcitx5 Chinese input, Win11-style task view and virtual desktops |
| **4. Apps & interop** | [04. Productivity apps, Windows fonts & storage interop](./docs/en/04-apps-and-fonts.md) | Chromium, WPS 365 (the only Office suite), Obsidian deployment, `--no-sandbox` adaptation, Windows font import, `/sdcard` bookmarks |
| **5. Remote access** | [05. RDP remote desktop (xrdp + x11vnc)](./docs/en/05-remote-desktop.md) | Working around the `proot` PAM limits, keeping device GPU rendering, connecting from Windows `mstsc` over USB / Wi-Fi |
| **6. Lessons learned** | [06. What works, usable software & pitfalls](./docs/en/06-lessons-and-pitfalls.md) | Summary of what works end to end, the verified software matrix, dead ends, and root-cause analysis of 12 real pitfalls |

## Scripts

Automation and start/stop scripts verified in real use (no hard-coded credentials):

| Script | Purpose |
| :--- | :--- |
| `scripts/termux/start-linux.sh` | Start VirGL + PulseAudio + Termux-X11 + KDE Plasma 6 in one command |
| `scripts/termux/stop-linux.sh` | Stop the container and background rendering services in one command |
| `scripts/termux/start-rdp.sh` | Start x11vnc + xrdp sharing the `:0` desktop |
| `scripts/termux/stop-rdp.sh` | Stop the remote desktop services |
| `scripts/termux/setup-shortcuts.sh` | Create numbered Chinese Termux:Widget start/stop shortcuts on the home screen |
| `scripts/debian/setup-kde-plasma.sh` | Initialize KDE Plasma 6, Chinese localization, timezone and stability settings in the container |
| `scripts/debian/setup-sdcard-links.sh` | Configure `/sdcard` symlinks and KDE Dolphin side bookmarks |
| `scripts/debian/setup-fcitx5.sh` | Deploy Fcitx5 + Smart Pinyin Chinese input in the container |
| `scripts/debian/setup-taskview.sh` | Deploy rofi window overview + qdbus6 virtual desktops (Win11-style task view) |
| `scripts/debian/set-kde-clipboard` | Klipper-to-Windows clipboard sync helper |
| `scripts/windows/push_winfonts.py` | Extract 30 office fonts from Windows and push them to the device |
| `scripts/windows/watch_clipboard.py` | Watch Windows clipboard changes and push them across devices |

## License

This project is released under the [MIT License](LICENSE).
