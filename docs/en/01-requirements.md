# 1. Prerequisites and Host Configuration

> [简体中文](../01-requirements.md) · **English**

This page covers the host-side software, key display/input settings, and the optional PC-side ADB helper channel required to build a Debian 13 + KDE Plasma 6 desktop on a root-free Android tablet.

## Hardware and System Requirements

| Item | Recommended | Notes |
| :--- | :--- | :--- |
| CPU architecture | ARM64 (`aarch64`) | Mid-to-high-end SoCs from Snapdragon 870 upward run smoothly |
| GPU | Adreno / Vulkan or OpenGL ES 3.x capable | `virglrenderer-android` hardware acceleration enabled by default |
| Available memory | ≥ 6 GB (≥ 5 GB available to the container) | KDE Plasma 6 + Chromium + WPS/Obsidian running concurrently uses roughly 2.5–3.5 GB |
| Available storage | ≥ 15 GB | Measured footprint of Debian 13 + KDE Plasma 6 + the full office suite and fonts is about 6–8 GB |
| Host system | Android 12+ / HyperOS / MIUI / OriginOS | Termux's background battery restrictions must be disabled so the OS does not kill container processes |

## 1. Install the Host Apps

Always obtain these two apps from **F-Droid** or **GitHub Releases** (do not use the outdated Termux versions from the Google Play store):

| App | Purpose | Source |
| :--- | :--- | :--- |
| **Termux** | Android Linux terminal and container host | F-Droid / GitHub (`termux/termux-app`) |
| **Termux-X11** | High-performance native X11 display client (supports hardware scaling) | GitHub (`termux/termux-x11` nightly APK) |

> [!IMPORTANT]
> The `X11` in **Termux-X11** refers to the Linux-standard **X Window System version 11 protocol** and has nothing to do with the Debian 13 or Android version numbers — there is no "Termux-X13". Just use the officially maintained nightly builds.

## 2. Configure Termux Base Packages and Storage Permission

Open Termux and grant storage access, then install the base packages:

```bash
# Grant permission to access Android internal storage (/sdcard)
termux-setup-storage

# Switch to a China mirror (Tsinghua TUNA recommended, for faster downloads)
termux-change-repo

# Update base packages and install the X11 repo, GPU acceleration service, audio, and container tools
pkg update -y && pkg upgrade -y
pkg install -y x11-repo
pkg install -y termux-x11-nightly proot-distro pulseaudio virglrenderer-android angle-android openssh
```

> [!NOTE]
> If `pkg upgrade` prompts `openssl.cnf (Y/I/N/O/D/Z) [default=N] ?`, just type `Y` and press Enter to accept the maintainer's new configuration.

> [!IMPORTANT]
> **Pitfall when installing `openssh` on a fresh Termux**: you must first run `pkg upgrade -y` to upgrade base libraries such as `libopenssl`, **then** install `openssh` and start `sshd`. Otherwise the missing legacy `libcrypto.so.4` causes `sshd` startup failure. If startup still reports `no hostkeys available`, run `ssh-keygen -A` to generate host keys, then start `sshd` again.

## 3. Configure Termux-X11 Display Scaling and External Mouse (Critical)

Android tablets generally have 2K/2.5K high-resolution screens. Under Linux, GTK, Qt, and Electron apps each read different scaling variables, which easily leads to inconsistent UI sizes and buttons too small to tap. **The most fundamental fix is to enable hardware-level global scaling on the Termux-X11 host side**:

Open **Termux-X11** → tap the gear icon in the top-right corner, **Preferences**:

| Setting | Recommended value | Effect |
| :--- | :--- | :--- |
| `Display resolution mode` | **`Scaled`** | Enables unified host-level scaling; KDE, WPS 365, and Chromium scale up 100% in sync |
| `Display scale` | **`150%` – `175%`** | Fits 2560×1600 tablet screens (measured logical resolution of about `1424×785`; comfortable for touch, keyboard, and mouse) |
| `Capture external pointer when possible` | **On** | Fixes Android external-mouse right-click defaulting to a "Back key" press, making it a true desktop right-click menu |
| `Touchscreen input mode` | `Direct touch` or `Simulated touchpad` | In pure-touch mode, a two-finger tap brings up the right-click menu |

## 3.5 Relax Android 12–14 Phantom Process Limits (Prevent `Signal 9` Kills, Critical)

Starting with Android 12, the system strictly limits the number of background "phantom processes" and sends `Signal 9` to kill all of Termux's child processes once the limit is exceeded — KDE Plasma, VirGL, PulseAudio, and other background processes die en masse after switching apps or backgrounding. Nearly all "container exits for no reason" cases stem from this. Relax the limit once via ADB:

```powershell
# On the Windows PC (tablet plugged in via USB, ADB already authorized)
adb shell device_config put activity_manager max_phantom_processes 2147483647
adb shell settings put global settings_enable_monitor_phantom_procs false
```

> [!WARNING]
> On some devices this setting rolls back after a reboot; re-run it after restarting the tablet. Android 14 (verified on Redmi K70) also needs it, and it works there.

## 3.6 One-Tap Chinese Start/Stop Icons on the Phone Home Screen via `Termux:Widget` (Optional but Strongly Recommended)

No need to type commands in Termux every time — start/stop the desktop by tapping icons on the home screen:

1. Install **`Termux:Widget`** from **F-Droid** (it must be **signed identically** to Termux, i.e. both from F-Droid; the Play Store and F-Droid builds have different signatures and cannot see each other);
2. In Termux, run the repo script [`scripts/termux/setup-shortcuts.sh`](../../scripts/termux/setup-shortcuts.sh), which automatically creates 4 numbered Chinese shortcuts under `~/.shortcuts/`:
   - `1-启动KDE桌面` (Start KDE Desktop) — calls `start-linux.sh`
   - `2-开启RDP远程` (Enable RDP Remote) — calls `start-rdp.sh`, **with built-in `sshd` keep-alive**, so the remote channel survives an ADB disconnect
   - `3-关闭KDE桌面` (Stop KDE Desktop) — calls `stop-linux.sh`
   - `4-关闭RDP远程` (Disable RDP Remote) — calls `stop-rdp.sh`
3. Long-press an empty spot on the home screen → add the **Termux:Widget** widget → pin the 4 numbered buttons to the home screen for one-tap start/stop.

> [!IMPORTANT]
> **On HyperOS / MIUI, `Termux:Widget` needs two permissions enabled**: ① "Display pop-up windows while running in the background"; ② "Show on top of other apps / Overlay window". Missing either one makes the script silently fail when you tap the home-screen icon.

## 3.7 Background Restrictions and Overlay Permission on Chinese ROMs (One-Shot ADB Fix, with vivo OriginOS Menu Paths Verified)

**vivo OriginOS (verified on vivo Y500 (V2506A))** GUI path: "Settings → Battery → Background power consumption management → **Allow high background power consumption**" — set all three of Termux, Termux-X11, and Termux:Widget to Allow. On HyperOS / MIUI, do the same under "Autostart management + power saving policy".

If you would rather not tap through settings one by one, on an ADB-authorized PC a single command grants all three at once: **battery whitelist + background execution (`RUN_ANY_IN_BACKGROUND`) + overlay windows (`SYSTEM_ALERT_WINDOW`)**:

```bash
adb shell 'for p in com.termux com.termux.x11 com.termux.widget; do dumpsys deviceidle whitelist +$p; appops set $p RUN_ANY_IN_BACKGROUND allow; appops set $p SYSTEM_ALERT_WINDOW allow; done'
```

> [!TIP]
> This command complements the phantom-process relaxation in section 3.5: the relaxation fixes `Signal 9` kills, while this section fixes battery-related cleanup and the silent unresponsive home-screen icons. On vivo Y500 (V2506A), with both applied, the KDE desktop has zero crashes when backgrounded.

## 4. Optional: Enable PC-Side SSH and Proxy Channels over USB ADB

For batch operations from a PC, transferring large files, or pulling Debian images through a PC proxy, set up ADB port forwarding over USB:

```powershell
# In Termux, set a login password and start sshd (listening on 8022)
# passwd && sshd

# On the Windows PC, forward the tablet's 8022 to local
adb forward tcp:8022 tcp:8022

# (Optional) If the tablet times out connecting to Docker Hub, temporarily borrow the PC's local proxy port (e.g. 7897)
adb reverse tcp:7897 tcp:7897
# When done, remove the borrowed proxy:
adb reverse --remove tcp:7897
```

Next: [02. Debian 13 Container and VirGL GPU Acceleration](./02-debian-gpu.md)
