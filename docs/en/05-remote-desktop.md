# 5. RDP Remote Desktop (xrdp + x11vnc)

> [简体中文](../05-remote-desktop.md) · **English**

This page explains how to deploy an **RDP remote desktop service** inside a root-free `proot` container, so that a Windows PC can take over the tablet's running KDE Plasma `:0` desktop directly with the built-in **Remote Desktop Connection (`mstsc`)**.

## Why the `xrdp + x11vnc` Combination

| Dimension | Traditional `xrdp + xorgxrdp` | `xrdp (libvnc.so) + x11vnc` (this guide) |
| :--- | :--- | :--- |
| `proot` PAM password check | Fails (no `setuid root` to read `/etc/shadow`) | **Cleanly bypassed** (validates only against `x11vnc`'s standalone password file) |
| Desktop session | Spawns a separate session, disconnected from the tablet's screen | **Shares the `:0` desktop directly**; tablet and PC stay in sync |
| GPU hardware acceleration | Lost (pure 2D software rendering) | **Preserves the tablet's Adreno VirGL GPU rendering** (RDP only grabs and encodes the screen) |

## 1. Install and Configure Inside the Container

Install `x11vnc` and `xrdp` in the Debian 13 container and set a standalone connection password:

```bash
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y x11vnc xrdp

# Set a standalone connection password for x11vnc (enter interactively when prompted; never hard-code it in a script)
# Note: you must use an absolute path inside the container — never `~`. If you run
# `proot-distro login ... -- x11vnc -storepasswd ~/.vnc/passwd` from the Termux host side,
# `~` is expanded too early by the outer Termux shell to /data/data/com.termux/files/home/.vnc/passwd,
# leaving the path inside the container still empty
mkdir -p /home/paduser/.vnc && chmod 700 /home/paduser/.vnc
x11vnc -storepasswd /home/paduser/.vnc/passwd
chmod 600 /home/paduser/.vnc/passwd

# Make sure the xrdp runtime directory exists
sudo mkdir -p /var/run/xrdp && sudo chmod 777 /var/run/xrdp
```

Back up and edit `/etc/xrdp/xrdp.ini`, configuring the first session section to connect straight to local `127.0.0.1:5900` (`x11vnc` listens on the loopback only; port 5900 is never exposed externally):

```ini
[PadKDE]
name=Pad KDE Desktop (:0)
lib=libvnc.so
ip=127.0.0.1
port=5900
username=na
password=ask
```

Confirm `security_layer=negotiate` and `crypt_level=high` under `[Globals]` for compatibility with Windows 11 `mstsc`.

### 1.1 Key `x11vnc` Arguments: `-noshm -xrandr resize` + Chinese Locale

Termux-X11's `:0` display is rebuilt whenever the screen rotates or the resolution changes. `x11vnc` grabs the screen through `MIT-SHM` shared memory by default, which inevitably triggers a `BadMatch` crash the instant the X server resets (on the RDP side this shows up as `VNC error - problem connecting`). The startup script must satisfy two requirements:

```bash
# ① Pin the UTF-8 Chinese locale to avoid extra BadMatch caused by inconsistent X client property encodings
export LANG=zh_CN.UTF-8 LC_ALL=zh_CN.UTF-8

# ② -noshm switches to plain XGetImage screen capture (immune to MIT-SHM BadMatch); -xrandr resize follows resolution changes
x11vnc -display :0 -rfbport 5900 -localhost -noshm -xrandr resize \
  -rfbauth /home/paduser/.vnc/passwd -forever -shared
```

The `-noshm` capture path does not depend on shared-memory segments, so rotating back and forth no longer crashes; `-xrandr resize` makes the VNC resolution follow the Termux-X11 output size in real time, avoiding stretched or distorted RDP frames.

## 2. Start and Stop from Termux Scripts

> [!IMPORTANT]
> `proot-distro login` carries `--kill-on-exit` semantics by default: background processes spawned inside the container with `-bg` or `&` are terminated when the login session exits. **Long-lived processes must be kept alive from the Termux host side via `setsid nohup proot-distro login ... -- exec ...`**, with `--bind "$TMPDIR:/tmp"` (`TMPDIR=$HOME/.kde-tmp`, the dedicated runtime directory replacing `--shared-tmp`, fully immune to Termux cold starts asynchronously wiping `$PREFIX/tmp`) so that `x11vnc` can reach Termux-X11's `:0` socket.

Copy the repo's [`scripts/termux/start-rdp.sh`](../../scripts/termux/start-rdp.sh) and [`scripts/termux/stop-rdp.sh`](../../scripts/termux/stop-rdp.sh) to your Termux home directory:

```bash
chmod +x ~/start-rdp.sh ~/stop-rdp.sh

# Start the remote desktop
~/start-rdp.sh

# Shut it down any time
~/stop-rdp.sh
```

## 3. Connect from Windows `mstsc`

### Option A: Direct USB Connection (Lowest Latency, Recommended)

Windows' own always-on Remote Desktop service may occupy local port `3389` (making `adb forward tcp:3389` fail with `10013`); it is recommended to map to the local high port `13389` instead:

```powershell
adb forward tcp:13389 tcp:3389
Test-NetConnection 127.0.0.1 -Port 13389
```

Once `TcpTestSucceeded : True` is confirmed, press `Win + R` and run `mstsc`:
- **Computer**: `127.0.0.1:13389`
- **Session**: `Pad KDE Desktop (:0)` selected by default
- **Password**: the password set for `x11vnc` in step 1

> [!NOTE]
> A USB cable blip, unplug/replug, or device reboot changes the ADB `transport_id` and clears the `adb forward` rules above, leaving `mstsc` suddenly unable to reach `127.0.0.1:13389`. Launching RDP via `watch_clipboard.py` self-heals automatically (it detects online devices and restores the `8022→8022` and `13389→3389` forwards; see section 4).

### Option B: Direct Connection over the Same Wi-Fi LAN (No Cable Needed)

Check the tablet's Wi-Fi IP printed by `~/start-rdp.sh` (the script's actual output is authoritative) and enter that IP directly in `mstsc` to connect.

## 4. Fix RDP Pasting of Chinese Text Being Filtered (Windows → KDE Klipper Auto-Sync)

### 4.1 Root Cause

1. **The RFB 3.8 clipboard protocol only understands Latin-1**: the `xrdp (libvnc.so) → x11vnc` chain uses the legacy VNC clipboard negotiation (RFB 3.8), which transmits clipboard contents as single-byte Latin-1; UTF-8 Chinese text is filtered/truncated before it ever reaches the X side — an inherent protocol defect that no parameter can fix.
2. **A resident `xclip` gets killed by `--kill-on-exit`**: the usual approach is to run a persistent `xclip` inside the container as a clipboard bridge, but `proot-distro login`'s `--kill-on-exit` cleans up `xclip` when the login session exits, making the approach unreliable.

### 4.2 The Definitive Fix: Windows-Side Polling + KDE Klipper DBus Write

Abandon the VNC clipboard channel entirely and use **out-of-band sync**: the Windows side watches the local clipboard → pushes the content via adb shell into the resident KDE Klipper inside the container (over DBus). This bypasses the RFB protocol entirely and keeps UTF-8 Chinese text intact.

**① Inside the container**: deploy [`scripts/debian/set-kde-clipboard`](../../scripts/debian/set-kde-clipboard), which invokes Klipper over DBus to write stdin content into the resident clipboard:

```bash
install -m 755 scripts/debian/set-kde-clipboard /usr/local/bin/set-kde-clipboard
# Verify: after `echo "中文测试" | set-kde-clipboard`, Ctrl+V inside KDE should yield 「中文测试」
```

**② On Windows**: run the pure-standard-library script [`scripts/windows/watch_clipboard.py`](../../scripts/windows/watch_clipboard.py):

```powershell
python scripts/windows/watch_clipboard.py
```

A dialog on startup offers one-click actions: launching `mstsc` windowed with `redirectclipboard:i:0` (blocking RDP itself from seizing/writing back the clipboard and preventing bidirectional overwrites), and listening for Windows clipboard changes every 1 second with zero overhead; any new content is automatically pushed via adb to the container's Klipper. No temp files and no disk cache litter throughout; both Chinese text and emoji sync losslessly.

The script also has built-in **ADB self-healing**: it tracks the device's `transport_id` at low frequency, and before launching `mstsc` it detects online devices and restores `adb forward tcp:8022 tcp:8022` and `tcp:13389 tcp:3389`; while running, a detected `transport_id` change (USB blip, unplug/replug, device reboot) or SSH failure automatically rebuilds the forwards and retries the sync. Optional flags: `--serial <serial>` (pick a device when several are attached), `--ssh-port` (default `8022`), `--adb-check-interval` (default `5` seconds), and `--no-adb-forward` (skip ADB forward self-healing for pure Wi-Fi direct connections).

When launching the container, the script **automatically prefers mounting the dedicated runtime directory `$HOME/.kde-tmp:/tmp`** (with `--shared-tmp` kept as a fallback), and injects `LANG=zh_CN.UTF-8 LC_ALL=zh_CN.UTF-8` to silence the Qt `Detected locale "C"` warning; a built-in **10-second backoff** on sync failures prevents log spam.

## 5. Troubleshooting: `mstsc` Shows `VNC password failed`

**Symptom**: after `mstsc` connects to `127.0.0.1:13389`, a `Connection Log` window appears showing, in order:

```
VNC tcp connected
VNC security level is 2
VNC password failed
Error connecting to user session
```

**Root cause**: `/tmp/x11vnc.log` shows `Couldn't read password file: /home/paduser/.vnc/passwd`, i.e. the password file for `x11vnc`'s `-rfbauth` does not exist. Two common causes:

1. `/home/paduser/.vnc/passwd` has not been generated inside the container yet;
2. When running `proot-distro login debian --user paduser -- x11vnc -storepasswd ~/.vnc/passwd` from the Termux host side, `~/.vnc/passwd` is **expanded too early by the outer Termux shell** into `/data/data/com.termux/files/home/.vnc/passwd`, leaving `/home/paduser/.vnc/` inside the container still empty;
3. The `/home/paduser/.vnc` directory does not exist inside the container at all — `x11vnc -storepasswd` **does not create the directory automatically**, so the password file write fails silently.

**Fix**: create the directory first, then specify the absolute path inside the container explicitly (never use `~` on the outer side):

```bash
mkdir -p /home/paduser/.vnc && chmod 700 /home/paduser/.vnc
proot-distro login debian --user paduser -- x11vnc -storepasswd /home/paduser/.vnc/passwd
```

Enter the access password twice when prompted (the standard VNC protocol only honors the first **8 characters**; 6–8 characters is recommended) and confirm to save, then verify the file exists:

```bash
ls -la /home/paduser/.vnc/passwd   # roughly 8 bytes
```

Re-run `bash ~/start-rdp.sh`, then reconnect with `mstsc` using the same password and you are on the desktop in seconds.

## 6. Why RDP Is Silent but the Phone's Speaker Sounds

**The VNC (RFB) protocol carries only video and input — never audio**: with the `xrdp + x11vnc` scheme, the `mstsc` side is naturally silent. Audio from apps inside the container goes from PulseAudio over TCP straight to Termux's PulseAudio and finally out of the **tablet/phone's physical speaker** — this is by design, not a fault.

If you really need to hear audio on the PC, capture Android's audio output via scrcpy on the side:

```powershell
scrcpy --no-video --audio-source=output
```

Next: [06. Proven Methods, Working Software, and Pitfall Retrospective](./06-lessons-and-pitfalls.md)
