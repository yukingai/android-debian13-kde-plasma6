# 6. Proven Methods, Working Software, and Pitfall Retrospective

> [简体中文](../06-lessons-and-pitfalls.md) · **English**

This page is the complete record of everything distilled from building the Debian 13 desktop container from scratch on the three-device baseline: the **methods proven to work**, the **software matrix verified in practice**, and the **detours taken and pitfalls actually hit**, so that future reproductions or ports to other Android devices can avoid the same traps.

**Three-device baseline**:
- Xiaomi Pad 5 Pro (Snapdragon 870 / Adreno 650 / HyperOS 1.0)
- Redmi K70 (Snapdragon 8 Gen 2 / Adreno 740 / Android 14)
- vivo Y500 (V2506A) (SoC `mt6878` / Mali-G615 MC2 / OriginOS Android 15, root-free VirGL passthrough with zero fallback, `glmark2-es2` 39–98 FPS / Score 83)

---

## I. Proven Methods

| Area | Method Verified to Work | Core Benefit |
| :--- | :--- | :--- |
| **Desktop choice** | The default Android GPU is usable, so install **KDE Plasma 6 (`startplasma-x11`) directly** | Native modern dark UI, app-grid launcher, unified settings center; no need to assemble docks/launchers |
| **Unified scaling on high-DPI screens** | In the **Termux-X11 app settings**, set `Display resolution mode = Scaled` (`150%`–`175%`) | Unified hardware scaling from the host layer, ending GTK / Qt / Electron scaling fragmentation for good |
| **External mouse right-click** | In Termux-X11, enable `Capture external pointer when possible` | Right-click becomes a real Linux context menu again instead of triggering Android Back |
| **GPU hardware acceleration** | `virglrenderer-android` + `chmod 777 "$TMPDIR/.virgl_test"` + `GALLIUM_DRIVER=virpipe` | Tested `virgl (Adreno (TM) 650/740)` / OpenGL 4.3 / OpenGL ES 3.2; smooth browser video and graphics; Mali-G615 MC2 also passes through to `virgl` with zero fallback |
| **KDE stability double insurance** | Disable GLX compositing in `kwinrc` + `KWIN_COMPOSE=N` + `QT_QUICK_BACKEND=software` | Eliminates KWin crashes and black screens entirely while keeping application-layer VirGL GPU acceleration |
| **Screen lock and timezone** | Disable autolock in `kscreenlockerrc` and `powerdevilrc` + `TZ=Asia/Shanghai` | Avoids the unlock-failure deadlock from PAM screen locking under `proot`; time stays in sync with the physical device |
| **Proxy strategy** | Use the Android device's own on-device proxy app directly (VPN/TUN mode of Clash / FlClash / v2rayNG) | Every app in the container gets a true global transparent proxy with zero configuration; see "V. Container Network Model and Proxy Strategy" |
| **Office fonts** | Bulk-import 30 office fonts from Windows `C:\Windows\Fonts\` and run `fc-cache -fv` | Eliminates all WPS popups about missing SimSun, SimHei, Wingdings, and Symbol fonts |
| **Bidirectional file interop** | `/sdcard/LinuxWorkspace` + home-directory symlinks + Dolphin `user-places.xbel` bookmarks | Android and Debian read and write the same notes and documents with zero copying |
| **RDP remote desktop** | On the Termux side, `setsid nohup` launches `x11vnc :5900` + `xrdp :3389` (`libvnc.so`) | Bypasses `proot` PAM limitations, keeps GPU-rendered frames, and works with Windows `mstsc` |
| **RDP Chinese clipboard** | Windows-side `watch_clipboard.py` polling + in-container `set-kde-clipboard` writing to Klipper over DBus | Bypasses the RFB 3.8 Latin-1 protocol limitation; UTF-8 Chinese syncs automatically and losslessly |
| **x11vnc rotation resilience** | `-noshm -xrandr resize` + `LANG=zh_CN.UTF-8 LC_ALL=zh_CN.UTF-8` | Immune to the `MIT-SHM BadMatch` crashes triggered by screen rotation |

---

## II. Verified Working ARM64 Software Matrix

| Software | Install Method | Status | Notes |
| :--- | :--- | :--- | :--- |
| **KDE Plasma 6.3.6** | `apt install kde-plasma-desktop kwin-x11 konsole dolphin` | ✅ Stable | Requires disabling KWin GLX compositing and screen locking |
| **Chromium** (default browser) | `apt install chromium chromium-l10n` | ✅ Stable | Needs `--no-sandbox --disable-dev-shm-usage`; Bilibili video plays fine; registered as default browser in three coordinated places |
| **Gemini standalone window** | `chromium --app=https://gemini.google.com` | ✅ Stable | PWA mode with no address bar; launches from a desktop entry |
| **WPS Office 365 (12.1)** (the only Office) | Official ARM64 `.deb` (downloaded via browser) | ✅ Stable | One-line `libm.so.6` fix + imported Windows fonts give excellent typography |
| **Obsidian 1.15** | Official GitHub `arm64.tar.gz` | ✅ Stable | Typora-like Live Preview; needs `--no-sandbox --disable-dev-shm-usage` |
| **Antigravity 2.0 App (`v2.42.0`)** | Official site Linux ARM64 `.tar.gz` | ✅ Stable | Needs `--no-sandbox --disable-dev-shm-usage`; extracts to `/opt/Antigravity-arm64/`; do not install the legacy `antigravity-debian` 1.x IDE |
| **LibreOffice (GTK3)** | `apt install libreoffice libreoffice-gtk3 libreoffice-l10n-zh-cn` | ✅ Stable | Set `SAL_USE_VCLPLUGIN=gtk3` + `notebookbar.ui` modern tabbed UI |
| **VLC 3.0** | `apt install vlc` | ✅ Stable | Media playback; audio goes through PulseAudio to the phone's speaker |
| **Flameshot** | `apt install flameshot` | ✅ Stable | Screenshot annotation works out of the box |
| **`htop`** | `apt install htop` | ✅ Stable | Replaces `btop` (the latter cannot read Android `/sys/devices`) |
| **Python 3.13 + Git** | `apt install git python3-venv python3-pip` | ✅ Stable | Installed system-wide under `/usr/bin/`, available to all users |
| **xrdp + x11vnc** | `apt install xrdp x11vnc` | ✅ Stable | Windows `mstsc` connects directly via USB `13389` or Wi-Fi `3389` |

---

## III. Detours Worth Revisiting

1. **Mistakenly installing the 1.x IDE from the legacy `antigravity-debian` APT repo**
   - **Lesson**: the 1.x packages in that APT repo are the IDE version, not the 2.0 App, and their backend processes crash easily under `proot`. **You must download the Linux ARM64 `Antigravity.tar.gz` (tested `v2.42.0`) from the official site** and install it after extraction, adding `--no-sandbox --disable-dev-shm-usage` to the launch wrapper.
2. **Hard-coding the LAN proxy IP and port in container startup scripts**
   - **Lesson**: as soon as the LAN proxy's IP/port changes, every `.sh` script and config file has to be edited one by one — tedious to maintain and easy to miss. **The right answer is to use the Android device's own on-device proxy app in VPN/TUN mode directly** (see section V), giving the container a true global transparent proxy with zero configuration; script-level proxying is reserved only for one-off `adb reverse` scenarios.
3. **Trying to sideload the official "PC-grade WPS" APK onto the tablet via ADB**
   - **Lesson**: Xiaomi's official PC-grade WPS (`com.xiaomi.wpslauncher`) is bound to the Pengpai OS underlying PC engine framework and whitelist of Xiaomi Pad 6 series and newer; no standalone APK is available for the Xiaomi Pad 5 Pro. The correct answer is to install the native Linux ARM64 WPS 365 inside the Debian 13 container (the only Office suite in use).
4. **Trying to probe WPS's public CDN historical direct links**
   - **Lesson**: Kingsoft's public CDN direct links for historical ARM64 builds all now return `403/404`; obtain the `.deb` through the official download page or Xinchuang channels and install it offline.
5. **Installing `btop` for system monitoring**
   - **Lesson**: Android SELinux restrictions prevent `btop` from reading `/sys/devices`, so it errors immediately on launch. **Use `htop` directly** — fully sufficient and error-free.

---

## IV. Real Pitfalls and Root-Cause Fixes

| # | Symptom | Root Cause | Final Solution |
| :--- | :--- | :--- | :--- |
| 1 | Termux's first `pkg install openssh` reports missing `libcrypto.so.4`, and `ssh-keygen -A` also fails | A fresh Termux was not `pkg upgrade`d first, so stale repo indexes pulled packages mismatched with the current environment | Run `pkg upgrade -y` to refresh all base packages before `pkg install openssh`; if keys are missing, regenerate with `ssh-keygen -A` |
| 2 | `proot-distro install debian` fails with `Errno 110` timeout | The image is pulled from Docker Hub by default, and direct connections are blocked | Temporarily borrow the PC's proxy port via `adb reverse`, then `adb reverse --remove` after installation |
| 3 | After switching Debian 13 to the Tsinghua HTTPS mirror, `Unable to locate package` appears | The Debian 13 (`trixie`) minimal image does not preinstall `ca-certificates` and may retain the official `debian.sources` | First run `apt update && apt install -y ca-certificates` against the Tsinghua mirror over `http://`, then switch back to HTTPS; check and clear leftover official sources in `/etc/apt/sources.list.d/debian.sources` |
| 4 | The startup script reports `--load=...: command not found` and drops straight back to the shell | Cross-device copy/paste introduced trailing spaces or CRLF after a `\` line continuation | Write all long commands in `.sh` scripts as a **single line with zero `\` continuations**, and use LF line endings |
| 5 | `virgl_test_server_android > /tmp/virgl.log` errors out | The Termux host has no `/tmp` directory | Use `$TMPDIR` uniformly (`/data/data/com.termux/files/usr/tmp`) |
| 6 | `glxinfo -B` reports `X Error: BadMatch (X_GetImage)` | Termux-X11 + `virpipe` has an `X_GetImage` limitation on the GLX path | Verify the GPU with `eglinfo -B` (correctly shows `virgl (Adreno (TM) 650/740)`) |
| 7 | Black screen after KDE starts + repeated `KWin closed unexpectedly` dialogs | `kwin_x11` enabling GLX compositing on VirGL triggers the driver-instability detection and crashes | Set `Enabled=false` and `OpenGLIsUnsafe=true` in `kwinrc`, and add `KWIN_COMPOSE=N` and `QT_QUICK_BACKEND=software` to the launch variables |
| 8 | After KDE's timeout screen lock, entering the password always says "unlock failed" | `kscreenlocker_greet` calls `unix_chkpwd`, which needs real `setuid root` to read `/etc/shadow` — permanently failing under `proot` | Disable autolock entirely in `kscreenlockerrc` (`Autolock=false`, `Timeout=0`) and let the Android device's own screen lock take over |
| 9 | Clicking menu icons in Chromium / Obsidian / Antigravity does nothing | Electron/CEF sandboxes lack kernel namespace privileges on root-free `proot`, and the DE prefers system-level `.desktop` files | Add `--no-sandbox --disable-dev-shm-usage` to both the system-level and user-level `.desktop` entries |
| 10 | Container system time is 8 hours behind the physical device | The Debian minimal image defaults to UTC | Symlink `/usr/share/zoneinfo/Asia/Shanghai` to `/etc/localtime` and add `TZ=Asia/Shanghai` in the startup script |
| 11 | Browser video plays with picture but no sound (the tab's little speaker icon is on) | `pulseaudio`'s `--exit-idle-time=600` auto-exits after 10 minutes idle, or the TCP module lacks `auth-anonymous=1` | Change to `--exit-idle-time=-1` (never time out) and explicitly add `auth-anonymous=1` |
| 12 | `x11vnc` / `xrdp` started inside the container vanish the moment the SSH session ends | `proot-distro login`'s `--kill-on-exit` cleans up child processes | Launch them independently from the Termux host side via `setsid nohup proot-distro login ... -- exec`, and `--bind` the X11 socket |
| 13 | After screen rotation, RDP reports `VNC error - problem connecting` | Resolution/orientation changes trigger the `x11vnc` `MIT-SHM (X_ShmGetImage) BadMatch` crash | Add `-noshm -xrandr resize` to `x11vnc` and launch it with `LANG=zh_CN.UTF-8 LC_ALL=zh_CN.UTF-8` (see section 1.1 of doc 05) |
| 14 | Windows `adb forward tcp:3389 tcp:3389` fails (10013) | Windows' own Remote Desktop service already occupies port `3389` | Forward a local high port instead: `adb forward tcp:13389 tcp:3389`, and have `mstsc` connect to `127.0.0.1:13389` |
| 15 | Under Android 14 / HyperOS, container processes are occasionally killed by the system with `Signal 9` | Android 12–14's phantom process killer defaults to `max_phantom_processes=32` | Via ADB run `device_config put activity_manager max_phantom_processes 2147483647` and `settings put global settings_enable_monitor_phantom_procs false` |
| 16 | WPS Office 365 login reports "Page failed to load, error code: -1002", and clicking the blue "+ New" spins forever | WPS 365 ARM64 bundles an older `libm.so.6` in `addons/cef/`, which triggers missing GLIBC symbols on Debian 13 (glibc 2.41), so `libcef.so` cannot load | Run `sudo mv /opt/kingsoft/wps-office/office6/addons/cef/libm.so.6 /opt/kingsoft/wps-office/office6/addons/cef/libm.so.6.bak` to fall back to the system glibc; also set `AppComponentMode=prome_independ` and create blank documents instantly with the top tab bar's `+` / `Ctrl+N` |
| 17 | After connecting over RDP, Chinese text copied from Windows is lost/garbled when pasted into KDE | ① `xrdp (libvnc.so) → x11vnc` uses the legacy RFB 3.8 Latin-1 clipboard protocol, which inherently filters Chinese; ② a resident `xclip` inside the container gets killed by `proot --kill-on-exit` | Abandon the VNC clipboard channel: Windows-side `watch_clipboard.py` listens every 1 second + in-container `set-kde-clipboard` writes into the resident KDE Klipper over DBus; UTF-8 Chinese stays lossless (see section 4 of doc 05) |
| 18 | Antigravity 2.0's file tree stays empty and never refreshes after creating a project | `inotify` is unavailable under `proot`, so file-change watching fails | Restarting Antigravity once restores everything; make restarting after creating a vault a habit |
| 19 | `Termux:Widget` desktop widgets do not show scripts | ① `Termux:Widget` and the main Termux app have different F-Droid signatures; ② the "display pop-up windows while running in the background" and "display over other apps" permissions were not granted | Install same-signature versions from the same channel (F-Droid), and enable both the background pop-up and overlay permissions in system settings; on HyperOS the two-layer `--uid` + package-level `appops` grant is also required (see #26) |
| 20 | After connecting, `mstsc` pops a `Connection Log`: `VNC tcp connected` → `VNC security level is 2` → `VNC password failed` → `Error connecting to user session` | `/tmp/x11vnc.log` reports `Couldn't read password file: /home/paduser/.vnc/passwd`: either the password file was never generated, or when running `x11vnc -storepasswd ~/.vnc/passwd` from the Termux host side, `~` was expanded too early by the outer Termux shell into `/data/data/com.termux/files/home/.vnc/passwd`, leaving the path inside the container still empty | Regenerate the password with the container-internal absolute path: `proot-distro login debian --user paduser -- x11vnc -storepasswd /home/paduser/.vnc/passwd` (only the first 8 characters are valid; 6–8 recommended), confirm it is roughly 8 bytes with `ls -la /home/paduser/.vnc/passwd`; no need to restart `xrdp` — reconnect with `mstsc` and you are on the desktop in seconds (see section 5 of doc 05) |
| 21 | Launching `rofi` pops a dialog: `The option: configuration { theme: "Arc-Dark"; } is deprecated` | Debian 13's bundled `rofi 1.7.5` has deprecated the old syntax of writing `theme:` inside a `configuration { ... }` block | Move `@theme "Arc-Dark"` outside the `configuration { ... }` block (`scripts/debian/setup-taskview.sh` already fixes this) |
| 22 | On vivo Y500 (V2506A), clicking "Task View" leaves the taskbar icon **spinning with no response** and no virtual desktop is created | ① Plasma 6's KWin DBus removed the zero-argument `slotAddDesktop()`; creating a virtual desktop now requires the two-argument `createDesktop(uint position, QString name)` signature; ② the custom `.desktop` entry lacked `StartupNotify=false`, so the launcher kept waiting for the Startup Notification readiness signal | Call `qdbus6 org.kde.KWin /KWin org.kde.KWin.createDesktop <position> "<name>"` with both arguments, and write `StartupNotify=false` into the "Task View" `.desktop` (`scripts/debian/setup-taskview.sh` already fixes this; mirrored in section 6 of doc 03) |
| 23 | `apt install papirus-icon-theme` inside the container hangs at the install stage for a very long time, looking stuck enough to make you interrupt and reinstall | `papirus-icon-theme`'s `postinst` runs two rounds of `gtk-update-icon-cache` on each of 3 icon themes (Papirus / Papirus-Dark / Papirus-Light, each containing tens of thousands of files), which is inherently slow under `proot` I/O passthrough | **This is normal — do not kill the process**: just wait patiently for installation to finish; if you truly need it faster, install a lightweight theme instead, but Plasma's default Papirus-Dark looks the best |
| 24 | After closing and restarting the desktop via `Termux:Widget`, `Termux-X11` stays black for a long time showing only the empty X11 `❌` cursor; `$TMPDIR/kde-session.log` reports `$DISPLAY is not set or cannot connect to the X server.` | `Termux:Widget` does not automatically export `TMPDIR` when spawning subprocesses, so `termux-x11 :0` never creates its socket at `$PREFIX/tmp/.X11-unix/X0`, and the container's `--shared-tmp` cannot find the `X0` socket | `scripts/termux/start-linux.sh` (and `start-rdp.sh`) force `export PREFIX="${PREFIX:-/data/data/com.termux/files/usr}"`, `export TMPDIR="${TMPDIR:-$PREFIX/tmp}"`, and `mkdir -p "$TMPDIR"` at the top, clean stale `.X0-lock`/`.X11-unix/X0`/`.virgl_test`, and loop-wait for the `$TMPDIR/.X11-unix/X0` socket to actually be ready before launching `startplasma-x11` |
| 25 | After restarting the desktop and tapping "Enable RDP", `mstsc` pops the `xrdp` login box, but entering the correct password and clicking OK hangs forever without reaching the desktop; `$TMPDIR/x11vnc.log` reports `ListenOnTCPPort: Address already in use` | The old `x11vnc` goes zombie under proot after losing its old `:0` and ignores the default `SIGTERM`, keep holding port `5900`; the new `x11vnc` fails to bind and exits instantly, so `xrdp` ends up talking to the zombie old instance | Both `scripts/termux/start-rdp.sh` and `scripts/termux/stop-rdp.sh` now first `pkill -f` (`SIGTERM`), wait `0.5s`, then follow with `pkill -9 -f` (`SIGKILL`) as a fallback to force-clear zombie processes, ensuring ports `5900`/`3389` are fully released |
| 26 | On HyperOS (reproduced on a real Xiaomi Pad 5 Pro), `appops set <pkg> SYSTEM_ALERT_WINDOW allow` was already executed, yet tapping `Termux:Widget` still reports `Display over other apps`, and the grant gets reset back to `ignore` after a while | HyperOS controls the overlay permission with a two-layer "uid-level + package-level" model; writing only the package-level `appops` gets reset to `ignore` by the system | The one-shot ADB grant must write both `--uid` and package-level `allow` for `com.termux`, `com.termux.x11`, and `com.termux.widget` simultaneously: `appops set --uid $p SYSTEM_ALERT_WINDOW allow; appops set $p SYSTEM_ALERT_WINDOW allow`; also add the GUI path "Settings → Apps → Manage apps → Termux → Permission manager → enable both 'Display pop-up windows while running in the background' and 'Display over other apps'" |
| 27 | After a `Termux:Widget` cold start the screen stays black with only the `❌` cursor, or mid-session no desktop app opens anymore and `set-kde-clipboard` reports `dbus socket FileNotFound`; the `X0` socket clearly exists, yet `kde-session.log` still reports `$DISPLAY is not set or cannot connect to the X server.` | **Confirmed root cause: a Termux cold start (tapping `Termux:Widget`, or re-launching after swiping the main Termux app away) asynchronously wipes `$PREFIX/tmp`**, deleting every running or freshly created `.X11-unix/X0`, `.virgl_test`, and `dbus-*` socket (`/proc/<pid>/fd/1` shows `(deleted)`); this leaves `startplasma-x11` on a black screen with only the `❌` cursor, or kills DBus sockets mid-session. The earlier finding — "cold-started `termux-x11` (an Android ART process) is slow, so a freshly appeared X0 may not have finished its `listen()` handshake" — was only a contributing factor | **Architectural, definitive fix**: `scripts/termux/start-linux.sh`, `scripts/termux/start-rdp.sh`, and `scripts/windows/watch_clipboard.py` now uniformly use the dedicated runtime directory **`$HOME/.kde-tmp`** (`export TMPDIR="$HOME/.kde-tmp"` + `virgl_test_server_android --socket-path "$TMPDIR/.virgl_test"` + container `--bind "$HOME/.kde-tmp:/tmp"` replacing `--shared-tmp`), physically outside the `$PREFIX/tmp` wipe scope; in a stress test that deliberately ran `rm -rf $PREFIX/tmp/*`, the desktop, X11, VirGL, RDP, and clipboard were **100% unaffected** (the existing X0 polling wait + `sleep 1` fallback remain in place) |
| 28 | After running `x11vnc -storepasswd /home/paduser/.vnc/passwd` inside the container it still reports `VNC password failed`, and the password file does not exist at all | `x11vnc -storepasswd` **does not create the directory automatically**; if `/home/paduser/.vnc` is missing inside the container, the password file write fails silently | First run `mkdir -p /home/paduser/.vnc && chmod 700 /home/paduser/.vnc`, then write a 6–8 character password using the container-internal absolute path and restart `bash ~/start-rdp.sh` |
| 29 | After the USB cable blips, is unplugged/replugged, or the device reboots, `mstsc` suddenly cannot reach `127.0.0.1:13389`, and manually restarting RDP does not help | USB disconnection/reconnection changes the ADB `transport_id` and clears the Windows-side `adb forward tcp:13389 tcp:3389` / `8022` rules; port forwards never come back on their own | `scripts/windows/watch_clipboard.py` now has built-in low-frequency ADB `transport_id` tracking and automatic port-forward self-healing — before launching `mstsc` it detects online devices and restores `8022→8022` and `13389→3389`; while running, a detected `transport_id` change or SSH failure automatically rebuilds the forwards and retries the sync; new flags `--serial`, `--ssh-port`, `--adb-check-interval`, `--no-adb-forward` (skippable for pure Wi-Fi direct connections) |
| 30 | Running `proot-distro remove debian` reports `container 'debian' is busy`, and repeated retries never succeed; yet `ps -ef` in Termux shows no obvious `proot` process | When running processes inside the container, `proot` fakes `argv[0]` (in Termux `ps -ef` they appear as `startplasma-x11` etc., not `proot`), so a plain `pkill proot` never matches; the leftover orphan processes make proot-distro consider the container busy | Check `ps -ef` for leftover processes like `startplasma-x11` and `kill -9 <pid>` to clear the orphans, then run `proot-distro remove debian`; finally confirm `proot-distro list` prints `No containers are installed` |
| 31 | After extracting the Antigravity 2.0 ARM64 `.tar.gz` (`v2.42+`) per the old docs, the binary cannot be found, and the `.desktop` icon falls back to a black-box terminal icon | ① The new version extracts to `/opt/Antigravity-arm64/` with the main binary `antigravity-app` (no longer `/opt/Antigravity/antigravity`); ② the official `icon.png` is packed inside `resources/app.asar`, leaving no standalone icon file on disk | Point both the launch wrapper and the `.desktop` entry at `/opt/Antigravity-arm64/antigravity-app`; extract `/icon.png` from `app.asar` to `/usr/local/share/icons/antigravity.png` with pure Python 3 per section 4 of doc 04, write a `.desktop` containing `Icon=` and `StartupNotify=false`, then refresh the menu cache with `kbuildsycoca6` to restore the native icon |

---

## V. Container Network Model and Proxy Strategy

### 1. Network Model

Root-free `proot` is not Docker or bridged networking — it **directly shares the Android device's network stack**: there is no separate Network Namespace and no `/dev/net/tun` access. Therefore **TUN mode cannot be enabled inside the container** — TUN requires creating a virtual network interface at the kernel level, which a `proot` container cannot do. Every flow leaving the container is, in essence, the Android device's own network stack.

### 2. Core Principle: Use the Android Device's On-Device Proxy Directly (The Preferred and Only Recommended Approach)

Enable the proxy app's **VPN / TUN mode** directly on the Android device (all of Clash / FlClash / v2rayNG support it), and confirm two things:

- **Termux is not in the per-app bypass list (per-app proxy / exclusion list)** — otherwise Termux's traffic, and the `proot` container inside it, bypasses the VPN and goes direct, manifesting as "the phone's browser can reach Google but everything inside the container fails";
- **Android Wi-Fi's manual proxy setting is turned off** — the system-level manual proxy only affects Android framework-layer apps; it neither goes through TUN nor injects any proxy environment variables into Termux/`proot`, so keeping it only creates "partly working, partly broken" troubleshooting noise.

Once configured correctly, **every app inside the container (Chromium, Antigravity, terminal curl/apt/git, etc.) transparently goes through the proxy globally with zero configuration**, behaving exactly like native Android apps on the network.

**Hard-coding the LAN proxy IP and port in `.sh` startup scripts or container config files is strongly discouraged**:

- As soon as the LAN IP (DHCP reassignment) or the proxy app's port (switching tools/ports) changes, every script breaks, and the scattered configs are tedious to hunt down;
- Proxy logic should be consolidated at the Android device layer, with the container keeping zero proxy configuration — that is the maintenance-free answer.

Only in one-off scenarios that the device proxy cannot cover — such as **the first Docker Hub image pull** — temporarily borrow the PC's proxy via `adb reverse`:

```bash
# One-time borrow of the PC's proxy port (installation period only)
adb reverse tcp:7897 tcp:7897
# …… run proot-distro install debian ……
# Remove it immediately after completion; leave no leftover configuration
adb reverse --remove
```

### 3. Default Browser Coordination

**All three places must be configured simultaneously**, to avoid crashes or proxy bypass when Antigravity / the command line pops an OAuth login page:

- **`kdeglobals`**: sets the KDE graphical-layer default browser;
- **`xdg-settings` / `xdg-mime`**: sets the XDG-layer default browser;
- **`update-alternatives`**: points `x-www-browser` at `/usr/local/bin/chromium-proot` (which carries `--no-sandbox` internally).

Once all three point to the same sandbox-exempt launcher, any app invoking the system default browser automatically gets the correct launch arguments.
