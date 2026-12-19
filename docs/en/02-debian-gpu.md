# 2. Debian 13 Container and VirGL GPU Acceleration

> [简体中文](../02-debian-gpu.md) · **English**

This page covers installing the Debian 13 (`trixie`) ARM64 container, fixing the HTTPS certificate issue that comes with switching mirrors on the minimal image, and enabling and verifying Android GPU hardware acceleration directly.

## 1. Install the Debian 13 Container

In Termux, run:

```bash
proot-distro install debian
```

> [!WARNING]
> `proot-distro` pulls the `library/debian` image from Docker Hub by default (currently Debian 13 `trixie`). If you hit `Errno 110 Connection timed out`, set proxy environment variables first (for example, after borrowing the PC's proxy via `adb reverse`, run `export http_proxy=http://127.0.0.1:7897 https_proxy=http://127.0.0.1:7897`), then run the install command again.

Once installed, log into the container:

```bash
proot-distro login debian --shared-tmp
```

## 2. Switch to the Tsinghua Mirror and Fix HTTPS Certificates (Mandatory on Debian 13)

The minimal Debian 13 container does not ship `ca-certificates` by default, so writing `https://` sources directly makes `apt update` fail with `Unable to locate package`. **You must install `ca-certificates` over HTTP first**:

> [!IMPORTANT]
> **Debian 13 (`trixie`) ships the modern DEB822-format source file `/etc/apt/sources.list.d/debian.sources` by default** (pointing at the overseas `deb.debian.org`). Before switching mirrors you must `rm -f /etc/apt/sources.list.d/debian.sources`; otherwise, even after rewriting `/etc/apt/sources.list`, apt still reads the DEB822 file and pulls from the overseas default mirror, slowing downloads down or even overriding your mirror switch.

```bash
# 1) Delete the DEB822-format default source file first to avoid still hitting the overseas mirror
rm -f /etc/apt/sources.list.d/debian.sources

# 2) Read the distro codename dynamically (trixie on Debian 13) and write the Tsinghua HTTP sources
. /etc/os-release
cat > /etc/apt/sources.list << EOF
deb http://mirrors.tuna.tsinghua.edu.cn/debian/ ${VERSION_CODENAME} main contrib non-free non-free-firmware
deb http://mirrors.tuna.tsinghua.edu.cn/debian/ ${VERSION_CODENAME}-updates main contrib non-free non-free-firmware
deb http://mirrors.tuna.tsinghua.edu.cn/debian-security ${VERSION_CODENAME}-security main contrib non-free non-free-firmware
EOF

apt update && apt install -y ca-certificates
```

After `ca-certificates` is installed, you may replace `http://` with `https://` in `sources.list` as needed and run `apt update` again.

## 3. Configure Time Zone, Chinese Locale, and a Regular User

KDE Plasma, Chromium, and Electron apps should not be run directly as `root`. Inside the container, complete time zone sync (avoid an 8-hour offset from the physical device), the Chinese language packs, and the regular user `paduser` in one pass:

```bash
apt install -y tzdata locales sudo curl wget nano dbus-x11 x11-xserver-utils

# Sync to Beijing time (UTC+8)
ln -sf /usr/share/zoneinfo/Asia/Shanghai /etc/localtime
echo "Asia/Shanghai" > /etc/timezone

# Enable zh_CN.UTF-8
sed -i 's/^# *zh_CN.UTF-8/zh_CN.UTF-8/' /etc/locale.gen
locale-gen zh_CN.UTF-8

# Create the regular user paduser with passwordless sudo
useradd -m -s /bin/bash -G sudo paduser
echo "paduser ALL=(ALL) NOPASSWD:ALL" > /etc/sudoers.d/paduser
chmod 440 /etc/sudoers.d/paduser
```

## 4. Enable and Verify VirGL GPU Hardware Acceleration

This solution enables GPU acceleration on the Android device by default, and does not fall back to pure CPU software rendering (`llvmpipe`).

### How It Works

| Side | Component | Role |
| :--- | :--- | :--- |
| Termux host | `virglrenderer-android` (`virgl_test_server_android`) | Invokes the Android native GLES/Vulkan driver and exposes a Unix socket at `$TMPDIR/.virgl_test` |
| Debian container | `libgl1-mesa-dri` + `GALLIUM_DRIVER=virpipe` | Forwards OpenGL commands over the `/tmp/.virgl_test` socket shared via `--shared-tmp` to the host GPU for execution |

> [!WARNING]
> There is no `/tmp` directory in the Termux environment; all host-side log and socket paths must use `$TMPDIR` (actual path `/data/data/com.termux/files/usr/tmp`). The container maps it to its own `/tmp` via `--shared-tmp`.

### Install Container-Side Mesa Drivers and Verification Tools

Inside the Debian 13 container, run:

```bash
apt install -y libgl1-mesa-dri mesa-utils
```

### Verify GPU Acceleration

On the Termux host side, start the VirGL server and Termux-X11 (grant socket permissions so the regular user inside the container can access it):

```bash
virgl_test_server_android > "$TMPDIR/virgl.log" 2>&1 &
sleep 1
chmod 777 "$TMPDIR/.virgl_test"
termux-x11 :0 &
sleep 2
```

Inside the container, run `eglinfo -B` as `paduser` to verify the renderer:

```bash
proot-distro login debian --user paduser --shared-tmp -- env DISPLAY=:0 GALLIUM_DRIVER=virpipe MESA_GL_VERSION_OVERRIDE=4.3COMPAT eglinfo -B
```

If you see output like the following, hardware GPU acceleration is working (using a Xiaomi Pad 5 Pro with Adreno 650 as the example):

```text
OpenGL compatibility profile renderer: virgl (Adreno (TM) 650)
OpenGL compatibility profile version string: 4.3 (Compatibility Profile) Mesa ...
OpenGL ES profile renderer: virgl (Adreno (TM) 650)
OpenGL ES profile version string: OpenGL ES 3.2 Mesa ...
```

> [!NOTE]
> Under Termux-X11 + `virpipe`, `glxinfo -B` may fail because GLX `X_GetImage` returns `BadMatch` — this is normal. Use **`eglinfo -B`** to validate the renderer.

### Measured Performance Baselines (Three Devices)

| Device / GPU | Validation result | Performance |
| :--- | :--- | :--- |
| Xiaomi Pad 5 Pro / Adreno 650 | `virgl (Adreno (TM) 650)` / OpenGL 4.3 Compatibility / OpenGL ES 3.2 / Mesa 25.0.7 | `glmark2-es2` (800×600) measured up to **173 FPS, Score 154**; in-container `dd` 256 MiB synchronous sequential write at **727 MB/s** (0.369 s) |
| Redmi K70 / Adreno 740 | `virgl (Adreno (TM) 740)` / OpenGL 4.3 / GLES 3.2 | `glmark2-es2` (800×600) measured Score 124: `build 117 FPS` / `texture 156 FPS` / `shading 93 FPS` / `jellyfish 135 FPS` |
| **vivo Y500 (V2506A)** / Mali-G615 MC2 (SoC `mt6878`, OriginOS Android 15) | `virgl` / OpenGL 4.3 Compatibility / OpenGL ES 3.1 / Mesa 25.0.7 (root-free, zero-fallback passthrough) | `glmark2-es2` (800×600) measured **39–98 FPS, Score 83**; in-container `dd` 256 MiB synchronous sequential write at **389 MB/s** |

> [!TIP]
> You can install the benchmark tool in the container to validate: `apt install -y glmark2-es2`, then run `glmark2-es2 --size 800x600`. On Redmi K70 (Adreno 740), measured results are **5–8× faster** than pure CPU software rendering (`llvmpipe`) — a substantial GPU acceleration win.
>
> Mali side: the Mali-G615 MC2 (Valhall architecture, Android 15) has been verified to pass VirGL passthrough on the first try with no software-rendering fallback. Only if another, older Mali driver's `eglinfo -B` fails to hit `virgl` should you fall back to `llvmpipe` per section 3.6 of HANDOFF.md.

Next: [03. Building the KDE Plasma 6 Desktop](./03-kde-plasma.md)
