# 4. Productivity Apps, Windows Fonts, and Storage Interop

> [简体中文](../04-apps-and-fonts.md) · **English**

This page covers the deployment methods for core productivity apps **verified to work in practice** inside a Debian 13 ARM64 (`aarch64`) + KDE Plasma 6 container, the workflow for importing Windows office fonts, and the zero-copy bidirectional file interop with the tablet's Android `/sdcard`. **WPS Office 365 is the one and only Office suite**; no other Office packages are introduced.

## Overview of Verified Working Software

| Category | Software | Tested Version / Source | Key Adaptation Settings |
| :--- | :--- | :--- | :--- |
| Desktop browser | **Chromium** (default browser) | Debian 13 official repo `chromium` + `chromium-l10n` | `--no-sandbox --disable-dev-shm-usage`; registered as system default browser in three places |
| Chinese PC office suite (the only Office) | **WPS Office 365** | Official ARM64 `.deb` (`12.1.2.30327`) | One-line `libm.so.6` fix + `prome_independ` standalone-component mode + Windows fonts |
| Markdown knowledge base | **Obsidian** | Official GitHub `arm64.tar.gz` (`1.15.1`) | `--no-sandbox --disable-dev-shm-usage`; Typora-like Live Preview experience |
| AI coding IDE | **Antigravity 2.0 App** | Official site Linux ARM64 `.tar.gz` (tested `v2.42.0`) | `--no-sandbox --disable-dev-shm-usage`; extracts to `/opt/Antigravity-arm64/`; do not install the legacy `antigravity-debian` 1.x IDE |
| Media playback | **VLC 3.0** | Debian 13 official repo `vlc` | Works out of the box; audio via PulseAudio |
| Screenshot annotation | **Flameshot** | Debian 13 official repo `flameshot` | Works out of the box; annotates normally under KDE |
| System monitoring | **`htop`** | Debian 13 official repo `htop` | Replaces `btop` (the latter errors on Android `/sys/devices`) |
| AI chat | **Gemini standalone window** | `chromium --app=https://gemini.google.com` | PWA mode, no address bar, launches from a desktop entry |
| Base dev environment | **Python 3.13 + Git** | `apt install python3-venv python3-pip git` | Installed system-wide under `/usr/bin/`, available to all users |

> [!NOTE]
> Google Chrome has no official Linux ARM64 `.deb`, so the same-codebase open-source **Chromium** is used instead. Obsidian has never shipped an official `arm64.deb` — download the official `obsidian-*-arm64.tar.gz` and extract it directly; avoid AppImage because of its FUSE limitations under `proot`.

---

## 1. Install the Chromium Browser

```bash
sudo apt-get update
sudo apt-get install -y chromium chromium-l10n

# Override desktop launch arguments for proot (system-level + user-level; the wrapper /usr/local/bin/chromium-proot carries the sandbox exemption itself)
mkdir -p ~/.local/share/applications
cp /usr/share/applications/chromium.desktop ~/.local/share/applications/chromium.desktop
sed -i 's|Exec=/usr/bin/chromium|Exec=/usr/bin/chromium --no-sandbox --disable-dev-shm-usage|g' ~/.local/share/applications/chromium.desktop
```

### 1.1 Set as the System Default Browser (Three Coordinated Places)

Before any app (Antigravity OAuth, command-line tools) invokes the system default browser, **all three places must be configured simultaneously**:

```bash
# ① KDE graphical layer: point kdeglobals at chromium-proot (which carries --no-sandbox and proxy injection internally)
kwriteconfig6 --file kdeglobals --group General --key BrowserApplication /usr/local/bin/chromium-proot

# ② XDG layer
xdg-settings set default-web-browser chromium.desktop
xdg-mime default chromium.desktop x-scheme-handler/http
xdg-mime default chromium.desktop x-scheme-handler/https

# ③ alternatives layer: point x-www-browser at chromium-proot
sudo update-alternatives --install /usr/bin/x-www-browser x-www-browser /usr/local/bin/chromium-proot 200
sudo update-alternatives --set x-www-browser /usr/local/bin/chromium-proot
```

### 1.2 Gemini Standalone Window (PWA Mode, No Address Bar)

```bash
cat > ~/.local/share/applications/gemini.desktop << 'EOF'
[Desktop Entry]
Name=Gemini
Comment=Google Gemini (Standalone App Window)
Exec=/usr/local/bin/chromium-proot --app=https://gemini.google.com
Icon=~/.local/share/icons/gemini.png
Type=Application
Categories=Network;Utility;
EOF
```

A window opened in `--app=` mode has no address bar or tab strip and behaves like a native app; launching it from the KDE app grid gives you a standalone Gemini window.

## 2. Install WPS Office 365 (ARM64)

Kingsoft's public direct-download links have been funneled into auth-gated download pages or the Xinchuang store. After obtaining the official `wps-office_*_arm64.deb` through a browser, place it in `/tmp` and install:

```bash
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y /tmp/wps-office_*_arm64.deb
rm -f /tmp/wps-office_*_arm64.deb
```

**Correct configuration and usage to keep "New Document" from spinning forever (critical)**:

- **The one-line `libm.so.6` fix (mandatory on Debian 13)**: the older `libm.so.6` bundled with WPS 365 ARM64 triggers a symbol conflict on `glibc 2.41`, which makes `libcef.so` fail to load (login error `-1002`, New Document spinning). Moving it away restores everything:
  ```bash
  sudo mv /opt/kingsoft/wps-office/office6/addons/cef/libm.so.6 /opt/kingsoft/wps-office/office6/addons/cef/libm.so.6.bak
  ```
- **Switch to standalone-component mode**: change `AppComponentMode=prome_fushion` to `AppComponentMode=prome_independ` in `~/.config/Kingsoft/Office.conf` (and export `QTWEBENGINE_DISABLE_SANDBOX=1` in the launch wrapper), bypassing the spin-forever problem where integrated mode tries to fetch cloud templates.
- **The correct way to create a document**: open **WPS Writer / Spreadsheets / Presentation** from the app menu, and do not click the blue "+ New" in the middle (the online template gallery will spin forever) — use the `+` at the right end of the top tab bar or **`Ctrl+N`** to create a blank document instantly.

![WPS 365 creating documents normally and interop with the shared workspace](../../assets/images/wps-office.png)

## 3. Install Obsidian (ARM64 `tar.gz`)

Download the latest `obsidian-*-arm64.tar.gz` from GitHub Releases and extract it to `/opt`:

```bash
VER="1.15.1"
wget -O /tmp/obsidian-arm64.tar.gz \
  "https://github.com/obsidianmd/obsidian-releases/releases/download/v${VER}/obsidian-${VER}-arm64.tar.gz"

sudo tar -xzf /tmp/obsidian-arm64.tar.gz -C /opt/
rm -f /tmp/obsidian-arm64.tar.gz

# Create the launch wrapper and desktop entry
sudo tee /usr/local/bin/obsidian > /dev/null << EOF
#!/usr/bin/env bash
exec /opt/obsidian-${VER}-arm64/obsidian --no-sandbox --disable-dev-shm-usage "\$@"
EOF
sudo chmod +x /usr/local/bin/obsidian

cat > ~/.local/share/applications/obsidian.desktop << 'EOF'
[Desktop Entry]
Name=Obsidian
Comment=Markdown Knowledge Base
Exec=/usr/local/bin/obsidian %U
Icon=obsidian
Type=Application
Categories=Office;Utility;
EOF
```

Obsidian 1.15's default live-editing mode provides a WYSIWYG experience close to Typora Live Preview, and it feels excellent on a tablet combined with KDE's side-panel floating windows.

## 4. Install the Antigravity 2.0 App (Linux ARM64) and System-Level Python/Git

### 4.1 Install the Antigravity 2.0 App

**You must download the Linux ARM64 `Antigravity.tar.gz` (tested `v2.42.0`) from the official website** and run it after extraction. **Do not mistakenly install the 1.x packages from the legacy `antigravity-debian` APT repo** — those are the IDE version, not the 2.0 App, and their backend processes crash easily under `proot`.

```bash
# After downloading Antigravity.tar.gz from the official site:
sudo tar -xzf /tmp/Antigravity.tar.gz -C /opt/
rm -f /tmp/Antigravity.tar.gz
# v2.42+ actually extracts to /opt/Antigravity-arm64/ with the main binary named antigravity-app
sudo ls /opt/Antigravity-arm64/

# Launch wrapper: sandbox exemption flags are mandatory under proot
sudo tee /usr/local/bin/antigravity > /dev/null << 'EOF'
#!/usr/bin/env bash
exec /opt/Antigravity-arm64/antigravity-app --no-sandbox --disable-dev-shm-usage "$@"
EOF
sudo chmod +x /usr/local/bin/antigravity
```

**Extract the official icon and create the desktop entry (mandatory on v2.42+)**: the official `icon.png` is packed inside `resources/app.asar`; without extracting it, the `.desktop` entry cannot find the icon and falls back to a black-box terminal icon.

```bash
# ① Losslessly extract the official 48 KB /icon.png from app.asar with pure Python 3
sudo mkdir -p /usr/local/share/icons
sudo python3 -c "d=open('/opt/Antigravity-arm64/resources/app.asar','rb').read(); i=d.find(b'\x89PNG'); j=d.find(b'IEND',i)+8; open('/usr/local/share/icons/antigravity.png','wb').write(d[i:j])"
ls -la /usr/local/share/icons/antigravity.png   # ~48 KB

# ② Create the desktop entry
cat > ~/.local/share/applications/antigravity.desktop << 'EOF'
[Desktop Entry]
Name=Antigravity
Comment=Antigravity 2.0 App
Exec=/usr/local/bin/antigravity %U
Icon=/usr/local/share/icons/antigravity.png
Type=Application
Categories=Development;Utility;
StartupNotify=false
EOF

# ③ Refresh the KDE menu cache
kbuildsycoca6
```

> [!TIP]
> After creating a new project in Antigravity, the file tree may appear empty because `inotify` does not work under `proot`. **Restarting Antigravity once restores everything.**

### 4.2 System-Level Python 3.13 + Git (Available to All Users)

Debian 13 ships Python 3.13 (under `/usr/bin/`); just add `venv`/`pip` and Git:

```bash
sudo apt-get install -y git python3-venv python3-pip
```

After installation, `/usr/bin/python3` and `/usr/bin/git` are immediately available to all users (including `paduser`); no Termux-side Python is needed.

## 5. Media and Productivity Utilities (VLC / `htop` / Flameshot)

```bash
sudo apt-get install -y vlc htop flameshot
```

- **VLC 3.0**: media playback works out of the box; audio goes through Termux PulseAudio to the phone's speaker.
- **`htop`**: **do not install `btop`** — Android SELinux restrictions prevent `btop` from reading `/sys/devices`, so it errors immediately on launch; `htop` has no such problem.
- **Flameshot**: screenshots with arrow/text annotation, ready to use out of the box under KDE.

## 6. Import Windows Office Fonts (Eliminate All WPS Missing-Font Popups)

WPS and Office documents depend heavily on Windows fonts: SimSun, SimHei, KaiTi, FangSong, Microsoft YaHei, plus the Wingdings / Symbol equation-symbol fonts.

On a Windows PC connected over USB ADB (`adb forward tcp:8022 tcp:8022`), simply run the one-click script provided in the repo, [`scripts/windows/push_winfonts.py`](../../scripts/windows/push_winfonts.py):

```bash
python scripts/windows/push_winfonts.py --host 127.0.0.1 --port 8022
```

The script automatically packs 30 core office fonts from `C:\Windows\Fonts\`, pushes them to `/usr/local/share/fonts/winfonts/` in the container, and rebuilds `fc-cache`. To verify:

```bash
fc-list : family | grep -iE "SimSun|宋体|SimHei|黑体|Wingdings|Symbol|Times New Roman" | sort -u
```

After restarting WPS, the missing-font popups disappear entirely.

## 7. Zero-Copy Bidirectional File Interop with the Tablet's Android `/sdcard`

`proot-distro` mounts the tablet's internal storage to `/sdcard` inside the container by default. Run the repo script [`scripts/debian/setup-sdcard-links.sh`](../../scripts/debian/setup-sdcard-links.sh):

```bash
bash scripts/debian/setup-sdcard-links.sh paduser
```

The script does three things:
1. Creates the shared working directory `/sdcard/LinuxWorkspace` (visible on the Android side as `Internal storage/LinuxWorkspace` in file managers);
2. Creates three intuitive Chinese-named symlinks under `/home/paduser/`: **`平板内部存储`** (Tablet Internal Storage), **`平板下载`** (Tablet Downloads), and **`共享工作区`** (Shared Workspace);
3. Adds **`平板内部存储`** and **`共享工作区`** to KDE Dolphin's "Common Places" bookmarks (`~/.local/share/user-places.xbel`).

> [!TIP]
> Keep your Obsidian vault and frequently used WPS documents directly in **`共享工作区`** (`/sdcard/LinuxWorkspace`); Android apps and the Linux desktop then read and write the very same files with zero copying.

Next: [05. RDP Remote Desktop (xrdp + x11vnc)](./05-remote-desktop.md)
