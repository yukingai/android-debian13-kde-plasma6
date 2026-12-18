# 3. Building the KDE Plasma 6 Desktop

> [简体中文](../03-kde-plasma.md) · **English**

This page assumes Android GPU acceleration is available (root-free VirGL passthrough, validated via `eglinfo -B` in part 02) and builds the modern **KDE Plasma 6** desktop environment directly inside the Debian 13 (`trixie`) container, while handling the two core stability issues under `proot` in one pass (the KWin GLX compositing crash and the lock-screen PAM loop).

## Why We Go Straight to KDE Plasma 6

| Desktop environment | Behavior on Debian 13 + proot + X11 | Verdict |
| :--- | :--- | :--- |
| **KDE Plasma 6 (X11)** | Modern frosted-glass bottom panel, app grid/launcher, unified system settings, and a touch-friendly layout; supports `startplasma-x11` | **Recommended (this guide's default)** |
| GNOME 48 | Strongly depends on `systemd`, `logind`, and Wayland; black-screen errors are common under root-free `proot` | Not recommended |

## 1. One-Shot Install and Initialization

The repo ships a verified in-container init script, [`scripts/debian/setup-kde-plasma.sh`](../../scripts/debian/setup-kde-plasma.sh). You can also run the following manually as `root` inside the Debian 13 container:

```bash
DEBIAN_FRONTEND=noninteractive apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y \
  kde-plasma-desktop kwin-x11 konsole dolphin \
  fonts-noto-cjk fonts-noto-color-emoji papirus-icon-theme
```

Verify the X11 session entry exists:

```bash
which startplasma-x11
# Expected output: /usr/bin/startplasma-x11
```

## 2. The 4 KDE Stability Configs You Must Write

Under root-free `proot` + Termux-X11 + VirGL, none of the following can be skipped (all are included in `setup-kde-plasma.sh`):

### ① Disable the KWin GLX Compositor (Prevents `KWin closed unexpectedly` black screens)

`kwin_x11` by default tries to enable GLX `texture_from_pixmap` compositing effects on X11; on the Termux-X11 + VirGL forwarding layer this triggers a graphics-driver anomaly detection and KWin crashes out repeatedly. Write to `/home/paduser/.config/kwinrc`:

```ini
[Compositing]
Enabled=false
OpenGLIsUnsafe=true
```

### ② Fully Disable KDE Auto-Lock and Suspend (Prevents a `proot` Unlock Loop)

The KDE lock-screen process `kscreenlocker_greet` relies on `unix_chkpwd`'s `setuid root` privilege to check `/etc/shadow`. In a root-free `proot` container, **even a correct password will always report "unlock failed"**. The physical tablet already has its own Android lock screen, so simply disable lock-screen inside the container:

`/home/paduser/.config/kscreenlockerrc`:

```ini
[Daemon]
Autolock=false
LockOnResume=false
LockOnStart=false
Timeout=0
```

`/home/paduser/.config/powerdevilrc`:

```ini
[AC][SuspendAndShutdown]
AutoSuspendAction=0

[Battery][SuspendAndShutdown]
AutoSuspendAction=0
```

### ③ Preset the Modern Dark Appearance

`/home/paduser/.config/kdeglobals`:

```ini
[General]
ColorScheme=BreezeDark

[Icons]
Theme=Papirus-Dark
```

After editing, fix ownership:

```bash
chown -R paduser:paduser /home/paduser/.config
```

## 3. Configure the Termux One-Tap Start and Stop Scripts

Copy the repo's [`scripts/termux/start-linux.sh`](../../scripts/termux/start-linux.sh) and [`scripts/termux/stop-linux.sh`](../../scripts/termux/stop-linux.sh) into the Termux home directory and grant execute permission:

```bash
chmod +x ~/start-linux.sh ~/stop-linux.sh
```

Key environment variables in `~/start-linux.sh`:

| Environment variable | Purpose |
| :--- | :--- |
| `GALLIUM_DRIVER=virpipe` + `MESA_GL_VERSION_OVERRIDE=4.3COMPAT` | Provides Adreno GPU hardware acceleration for apps inside the container |
| `KWIN_COMPOSE=N` | Fully prevents KWin from attempting GLX compositing at startup |
| `QT_QUICK_BACKEND=software` | Runs only the Plasma desktop shell on safe software rendering to avoid full-screen rendering artifacts, while keeping VirGL GPU for the app layer |
| `TZ=Asia/Shanghai` + `LANG=zh_CN.UTF-8` | Unifies Beijing time and the all-Chinese UI |
| `xset s off -dpms` | Disables the X11 screensaver and DPMS blanking |

> [!WARNING]
> When writing the start script in Termux, **keep long commands on a single line — do not use `\` backslash line continuations**, to avoid trailing spaces or CRLF line endings sneaking in from cross-device copy-paste between phone and PC and causing `command not found`.

## 4. Start, Stop, and First-Launch Dialogs

- **Start the desktop**: run `~/start-linux.sh` in Termux, wait 2–3 seconds, then switch to the **Termux-X11** app to enter the full-screen KDE Plasma 6 desktop.

![KDE Plasma 6 Chinese desktop and start menu](../../assets/images/kde-menu.png)

![Konsole htop with VirGL/xrdp process status](../../assets/images/htop-virgl.png)
- **Fully stop and free memory**: run `~/stop-linux.sh` in Termux (do not run `shutdown`/`poweroff` inside the container; there is no `systemd` under `proot`).
- **First browser launch pops up "KDE Wallet Service (KWallet)"**: choose **"Classic, blowfish-encrypted file"** → Next → **leave every password field empty** → Finish; it will not pop up again.
- **Switch to the full-screen launcher**: right-click the app launcher in the bottom-left → **Show Alternative Widgets** → select **Application Dashboard**.

## 5. Chinese Input Method: Fcitx5 + Smart Pinyin

Deploy the repo script [`scripts/debian/setup-fcitx5.sh`](../../scripts/debian/setup-fcitx5.sh) inside the container in one step (installs `fcitx5` + `fcitx5-chinese-addons` Smart Pinyin, and writes the autostart entry). Or run manually:

```bash
sudo apt install -y fcitx5 fcitx5-chinese-addons fcitx5-config-qt
```

The input-method environment variables are injected into container processes uniformly by the Termux-side [`scripts/termux/start-linux.sh`](../../scripts/termux/start-linux.sh) — no per-app configuration inside KDE needed:

| Environment variable | Value | Purpose |
| :--- | :--- | :--- |
| `GTK_IM_MODULE` | `fcitx` | GTK apps (Chromium, etc.) use Fcitx5 input |
| `QT_IM_MODULE` | `fcitx` | Qt apps (the whole KDE suite, Konsole) use Fcitx5 input |
| `XMODIFIERS` | `@im=fcitx` | Generic X11-level fallback |

Both scenarios, measured:

| Scenario | Input method |
| :--- | :--- |
| RDP remote (Windows `mstsc` + physical keyboard) | `Ctrl+Space` toggles Chinese/English; candidate words selected via keyboard number keys |
| Phone Termux-X11 pure touch | Toggle via the Fcitx5 tray icon; **candidate words can be tapped directly** |

> [!NOTE]
> If a few apps (e.g. Electron-based ones) do not follow the cursor with the candidate window, that is normal `XIM` fallback behavior and does not affect the typed content.

## 6. Win11-Style Task View and Multiple Virtual Desktops

Under the stability constraint of `KWIN_COMPOSE=N` (GLX compositing disabled), KWin's built-in desktop effects are unavailable, so lightweight components provide the Win11-style task-view experience. Deploy the repo script [`scripts/debian/setup-taskview.sh`](../../scripts/debian/setup-taskview.sh) inside the container in one step; it includes three pieces:

| Component | Purpose |
| :--- | :--- |
| **`rofi`** (dark-themed window overview) | A hotkey summons a thumbnail overview of all windows (replacing KWin's native "Present Windows" effect); picking one jumps to it |
| **`qdbus6`** one-tap virtual desktop creation | Create/switch virtual desktops dynamically with a single command, no need to add them one by one in System Settings |
| **KDE taskbar pager (Pager)** | Add the Pager widget to the bottom panel; multiple virtual desktops page horizontally and switch by tap, just like the Win11 task view |

Core usage:

```bash
# qdbus6 one-tap virtual desktop creation (Plasma 6 requires the 2-arg createDesktop; single-line command)
qdbus6 org.kde.KWin /KWin org.kde.KWin.createDesktop 0 "新桌面"

# rofi window overview (bind to a global shortcut, e.g. Meta+W)
rofi -show window -theme dark
```

> [!IMPORTANT]
> **Plasma 6 two-argument `createDesktop` signature (fixed and verified on vivo Y500 (V2506A))**: Plasma 6's KWin DBus has removed the no-arg `slotAddDesktop()`; creating a virtual desktop must call the `createDesktop(uint position, QString name)` two-arg signature (e.g. `createDesktop 0 "新桌面"`) — one-arg or no-arg calls fail silently. Also, custom `.desktop` entries such as "Task View" must set `StartupNotify=false`; otherwise the launcher considers the program not ready after the tap and the taskbar icon **spins with no reaction**. Both fixes are already applied in [`scripts/debian/setup-taskview.sh`](../../scripts/debian/setup-taskview.sh); root causes are detailed in part 06, pitfall #22.

### 1. The "Task View" Entry and Pinning It to the Taskbar

The `任务视图` (Task View) entry registered by `scripts/debian/setup-taskview.sh` lives in the **"System" category** of the KDE start menu, with its icon unified to overlapping windows, `Icon=window-duplicate` (replacing the previously unintuitive `view-close`).

To pin it to the taskbar: open the start menu in the bottom-left → search `任务视图` (or go to the "System" category) → right-click and choose **"Pin to Task Manager"**.

### 2. Debian 13 `rofi 1.7.5` Theme Syntax Change

Debian 13's bundled `rofi 1.7.5` deprecates the `configuration { theme: "Arc-Dark"; }` form and shows a dialog error at startup: `The option: configuration { theme: "Arc-Dark"; } is deprecated`. You must move `@theme "Arc-Dark"` outside the `configuration { ... }` block (`scripts/debian/setup-taskview.sh` has been fixed accordingly).

> [!TIP]
> Multiple virtual desktops pair especially well with RDP remote work: put the browser for research on desktop 1, WPS 365 for writing on desktop 2, and switch horizontally with one tap on the taskbar Pager — interaction habits identical to Win11.

Next: [04. Productivity Apps, Windows Fonts, and Storage Interop](./04-apps-and-fonts.md)
