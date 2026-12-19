# 2. Debian 13 容器与 VirGL GPU 加速

> **简体中文** · [English](en/02-debian-gpu.md)

本页说明如何安装 Debian 13（`trixie`）ARM64 容器、解决最小化镜像的 HTTPS 证书换源问题，以及直接启用并验证 Android GPU 硬件加速。

## 1. 安装 Debian 13 容器

在 Termux 中执行：

```bash
proot-distro install debian
```

> [!WARNING]
> `proot-distro` 默认从 Docker Hub 拉取 `library/debian` 镜像（当前为 Debian 13 `trixie`）。若遇到 `Errno 110 Connection timed out`，请先配置代理环境变量（例如通过 `adb reverse` 借用电脑代理后执行 `export http_proxy=http://127.0.0.1:7897 https_proxy=http://127.0.0.1:7897`）再运行安装命令。

安装完成后登录容器：

```bash
proot-distro login debian --shared-tmp
```

## 2. 换清华源与修复 HTTPS 证书（Debian 13 必做）

Debian 13 最小化容器默认未安装 `ca-certificates`，直接写入 `https://` 软件源会导致 `apt update` 失败并报 `Unable to locate package`。**必须先通过 HTTP 源安装 `ca-certificates`**：

> [!IMPORTANT]
> **Debian 13（`trixie`）默认自带 DEB822 格式的新式源文件 `/etc/apt/sources.list.d/debian.sources`**（指向海外 `deb.debian.org`）。换源前必须先 `rm -f /etc/apt/sources.list.d/debian.sources`，否则即使改写 `/etc/apt/sources.list`，apt 仍会同时读取该 DEB822 文件走海外默认源，拖慢下载甚至覆盖你的换源效果。

```bash
# 1) 先删除 DEB822 格式默认源文件，避免仍走海外源
rm -f /etc/apt/sources.list.d/debian.sources

# 2) 动态读取发行版代号（Debian 13 为 trixie）并写入清华 HTTP 源
. /etc/os-release
cat > /etc/apt/sources.list << EOF
deb http://mirrors.tuna.tsinghua.edu.cn/debian/ ${VERSION_CODENAME} main contrib non-free non-free-firmware
deb http://mirrors.tuna.tsinghua.edu.cn/debian/ ${VERSION_CODENAME}-updates main contrib non-free non-free-firmware
deb http://mirrors.tuna.tsinghua.edu.cn/debian-security ${VERSION_CODENAME}-security main contrib non-free non-free-firmware
EOF

apt update && apt install -y ca-certificates
```

装完 `ca-certificates` 后，可按需把 `sources.list` 中的 `http://` 替换为 `https://` 并再次 `apt update`。

## 3. 配置时区、中文环境与普通用户

KDE Plasma、Chromium 和 Electron 应用均不建议直接以 `root` 运行。在容器内一次性完成时区同步（避免与物理机差 8 小时）、中文语言包和普通用户 `paduser` 的创建：

```bash
apt install -y tzdata locales sudo curl wget nano dbus-x11 x11-xserver-utils

# 同步北京时间 (UTC+8)
ln -sf /usr/share/zoneinfo/Asia/Shanghai /etc/localtime
echo "Asia/Shanghai" > /etc/timezone

# 启用 zh_CN.UTF-8
sed -i 's/^# *zh_CN.UTF-8/zh_CN.UTF-8/' /etc/locale.gen
locale-gen zh_CN.UTF-8

# 创建普通用户 paduser 并授予免密 sudo
useradd -m -s /bin/bash -G sudo paduser
echo "paduser ALL=(ALL) NOPASSWD:ALL" > /etc/sudoers.d/paduser
chmod 440 /etc/sudoers.d/paduser
```

## 4. 启用并验证 VirGL GPU 硬件加速

本方案默认启用 Android 设备 GPU 加速，不走纯 CPU 软渲染（`llvmpipe`）。

### 工作原理

| 侧 | 组件 | 作用 |
| :--- | :--- | :--- |
| Termux 宿主 | `virglrenderer-android`（`virgl_test_server_android`） | 调用 Android 原生 GLES/Vulkan 驱动并在 `$TMPDIR/.virgl_test` 暴露 Unix Socket |
| Debian 容器 | `libgl1-mesa-dri` + `GALLIUM_DRIVER=virpipe` | 通过 `--shared-tmp` 共享的 `/tmp/.virgl_test` 将 OpenGL 指令转发给宿主 GPU 执行 |

> [!WARNING]
> Termux 环境中不存在 `/tmp` 目录，所有宿主侧日志和套接字路径必须使用 `$TMPDIR`（实际路径为 `/data/data/com.termux/files/usr/tmp`），容器通过 `--shared-tmp` 将其映射为容器内的 `/tmp`。

### 安装容器侧 Mesa 驱动与验证工具

在 Debian 13 容器中执行：

```bash
apt install -y libgl1-mesa-dri mesa-utils
```

### 验证 GPU 加速生效

在 Termux 宿主侧拉起 VirGL 服务与 Termux-X11（赋予套接字权限以便容器内普通用户访问）：

```bash
virgl_test_server_android > "$TMPDIR/virgl.log" 2>&1 &
sleep 1
chmod 777 "$TMPDIR/.virgl_test"
termux-x11 :0 &
sleep 2
```

在容器内以 `paduser` 运行 `eglinfo -B` 验证渲染器：

```bash
proot-distro login debian --user paduser --shared-tmp -- env DISPLAY=:0 GALLIUM_DRIVER=virpipe MESA_GL_VERSION_OVERRIDE=4.3COMPAT eglinfo -B
```

看到如下输出即说明硬件 GPU 加速已跑通（以小米平板 5 Pro Adreno 650 为例）：

```text
OpenGL compatibility profile renderer: virgl (Adreno (TM) 650)
OpenGL compatibility profile version string: 4.3 (Compatibility Profile) Mesa ...
OpenGL ES profile renderer: virgl (Adreno (TM) 650)
OpenGL ES profile version string: OpenGL ES 3.2 Mesa ...
```

> [!NOTE]
> 在 Termux-X11 + `virpipe` 下，`glxinfo -B` 可能因 GLX `X_GetImage` 返回 `BadMatch` 报错，属正常现象；应使用 **`eglinfo -B`** 验收渲染器。

### 实测性能基线（三设备）

| 设备 / GPU | 验收结果 | 性能 |
| :--- | :--- | :--- |
| Xiaomi Pad 5 Pro / Adreno 650 | `virgl (Adreno (TM) 650)` / OpenGL 4.3 Compatibility / OpenGL ES 3.2 / Mesa 25.0.7 | `glmark2-es2`（800×600）实测最高 **173 FPS，Score 154**；容器内 `dd` 256 MiB 同步连续写入 **727 MB/s**（0.369 s） |
| Redmi K70 / Adreno 740 | `virgl (Adreno (TM) 740)` / OpenGL 4.3 / GLES 3.2 | `glmark2-es2`（800×600）实测 Score 124：`build 117 FPS` / `texture 156 FPS` / `shading 93 FPS` / `jellyfish 135 FPS` |
| **vivo Y500（V2506A）** / Mali-G615 MC2（SoC `mt6878`，OriginOS Android 15） | `virgl` / OpenGL 4.3 Compatibility / OpenGL ES 3.1 / Mesa 25.0.7（免 Root，零回退直通） | `glmark2-es2`（800×600）实测 **39～98 FPS，Score 83**；容器内 `dd` 256 MiB 同步连续写入 **389 MB/s** |

> [!TIP]
> 可在容器内安装基准工具跑分验收：`apt install -y glmark2-es2` 后执行 `glmark2-es2 --size 800x600`。Redmi K70（Adreno 740）实测较纯 CPU 软渲染（`llvmpipe`）提升 **5～8 倍**，GPU 加速收益显著。
>
> Mali 侧：Mali-G615 MC2（Valhall 架构，Android 15）已实测一次通过 VirGL 直通，无需软渲染回退；仅当其他老旧 Mali 驱动 `eglinfo -B` 无法命中 `virgl` 时，再按 HANDOFF.md 第 3.6 节回退 `llvmpipe`。

下一步：[03. 构建 KDE Plasma 6 桌面](./03-kde-plasma.md)
