# HANDOFF — Android 平板 Debian 13 + KDE Plasma 6 容器搭建 · 任务移交

> 读者：新开的 Antigravity 会话 Agent。本文件是唯一入口，读完即可在新 Android 设备上直接复现，零弯路。
> 风格：UniXNU 工程化、零废话、LF 换行、无明文密码。

---

## 1. 移交背景与仓库速览

- **本地 Git 仓库**：`D:\agent-workspace\2026\12\16`（`main` 分支，待推送 GitHub；后台 CLI 子任务禁止执行 `git commit/push/reset`，由主控复核后按用户要求提交）。
- **参考基线设备（双设备已验证）**：
  - Xiaomi Pad 5 Pro（`M2105K81AC`，board `kona`）/ Snapdragon 870 / Adreno 650 / HyperOS 1.0（`V816`，Android 13，免 Root）；
  - Redmi K70（`23113RKC6C`）/ Snapdragon 8 Gen 2 / **Adreno 740** / HyperOS（**Android 14**，免 Root），`glmark2-es2` 实测 93～156 FPS。
- **已验证结果**：Debian 13 `trixie` (aarch64) + KDE Plasma 6.3.6 (`startplasma-x11` + `kwin_x11` + BreezeDark) + VirGL（Adreno 650 / Adreno 740 均为 `virgl` / OpenGL 4.3 / GLES 3.2）+ xrdp/x11vnc（Windows `mstsc` 直连）。

### 文件索引

| 路径 | 内容 |
| :--- | :--- |
| `README.md` | 项目总览、架构图、导航 |
| `docs/01-requirements.md` | Termux、Termux-X11 安装，高分屏 Scaled 缩放 150%~175%，外部指针捕获，ADB 通道 |
| `docs/02-debian-gpu.md` | 容器部署、Debian 13 换源与 ca-certificates 修复、免密 sudo、时区、GPU 验收 |
| `docs/03-kde-plasma.md` | 直接装 KDE Plasma 6、禁 KWin GLX 合成、禁 proot 锁屏死循环、一键启停 |
| `docs/04-apps-and-fonts.md` | Chromium / ONLYOFFICE / WPS 365 / Obsidian（`--no-sandbox`）、Windows 字体导入、`/sdcard` 书签 |
| `docs/05-remote-desktop.md` | xrdp + x11vnc 绕开 proot PAM，USB `13389` / Wi-Fi `3389` 直连 |
| `docs/06-lessons-and-pitfalls.md` | 有效方法沉淀、ARM64 软件矩阵、12 个真实大坑根因 |
| `scripts/termux/start-linux.sh` | 一键启动 VirGL + PulseAudio TCP :4713 + Termux-X11 :0 + KDE Plasma 6 |
| `scripts/termux/stop-linux.sh` | 一键停止容器与后台渲染服务 |
| `scripts/termux/start-rdp.sh` | 一键启动 x11vnc :5900 + xrdp :3389 共享 :0 |
| `scripts/termux/stop-rdp.sh` | 一键停止远程桌面服务 |
| `scripts/termux/setup-shortcuts.sh` | 创建 `Termux:Widget` 桌面一键中文启停快捷图标（启动/关闭 KDE 桌面、开启/关闭 RDP 远程） |
| `scripts/debian/setup-kde-plasma.sh` | 容器内初始化 KDE Plasma 6、中文、时区与稳定配置 |
| `scripts/debian/setup-sdcard-links.sh` | `/sdcard` 软链接 + Dolphin 左侧书签 |
| `scripts/debian/setup-fcitx5.sh` | 容器内一键部署 Fcitx5 + 智能拼音中文输入法（docs/03） |
| `scripts/debian/setup-taskview.sh` | 部署 rofi 暗黑窗口总览 + `qdbus6` 一键新建虚拟桌面（类 Win11 任务视图，docs/03） |
| `scripts/debian/set-kde-clipboard` | KDE Klipper 剪贴板同步辅助 |
| `scripts/windows/push_winfonts.py` | 从 Windows `C:\Windows\Fonts\` 提取 30 个办公字体推送到平板 |
| `scripts/windows/watch_clipboard.py` | 监听 Windows 剪贴板变化并推送（跨端剪贴板同步） |
| `scripts/windows/sync_clipboard.ps1` | Windows 剪贴板同步 PowerShell 辅助脚本 |

### Android 14 设备要点（Redmi K70 实测补充）

- **幽灵进程限制放宽（防 `Signal 9` 强杀）**：Android 12+ 系统对后台进程数限制更激进，必须先在 ADB 下执行（详见 docs/01）：
  ```sh
  adb shell device_config put activity_manager max_phantom_processes 2147483647
  adb shell settings put global settings_enable_monitor_phantom_procs false
  ```
  否则 KDE 桌面与 VirGL 后台进程会在切后台后被系统强杀（`Signal 9`）。
- **`Termux:Widget` 一键快捷图标**：从 F-Droid 安装与 Termux **同签名**的 `Termux:Widget`，执行 `bash scripts/termux/setup-shortcuts.sh` 在 `~/.shortcuts/` 生成「启动KDE桌面 / 关闭KDE桌面 / 开启RDP远程 / 关闭RDP远程」中文图标；HyperOS 必须为 Termux:Widget 开启「后台弹出界面」+「显示在其他应用的上层 / 悬浮窗」两项权限，否则点击图标无响应。

---

## 2. 新会话开场复制即用 Prompt

```text
请先读取 D:\agent-workspace\2026\12\16\HANDOFF.md 并严格按其执行：
本次任务是在一台【新 Android 设备】上复现该仓库的 Debian 13 + KDE Plasma 6 容器搭建。
要求：
1. 跳过 Xfce，默认启用 VirGL GPU，直接从 KDE Plasma 6 起步；
2. 先做第 3 节「新设备接入与硬件探测清单」确认 SoC/GPU/内存/Android 版本，再走第 4 节「黄金复现路线 7 步」；
3. 所有脚本直接复用仓库 scripts/ 下现成脚本，不要重写；.sh 一律单行无反斜杠续行符、LF 换行；
4. 严守第 5 节 Top 8 硬约束与第 6 节安全红线；
5. 长耗时安装（apt / proot-distro install）严禁短间隔轮询，用长间隔等待或通知式确认；
6. 当前会话优先通过 cospan-spark-delegation 分流执行（-Model sonnet → glm-5.3-flash，2000 万 tokens 配额）。
新设备基线可能与小米平板 5 Pro 不同，凡 GPU 非 Adreno（如 Mali）先看第 3 节渲染回退项再动手。
```

---

## 3. 新设备接入与硬件探测清单

新设备插上 USB 后首轮检查（Windows 侧 PowerShell / adb）：

```sh
adb devices -l                                    # 确认设备已授权（device 状态，非 unauthorized）
adb shell getprop ro.product.model                # 型号（对照基线 M2105K81AC）
adb shell getprop ro.board.platform               # SoC 平台（基线 kona / SM8250）
adb shell getprop ro.hardware                     # HAL（含 GPU 线索，如 qcom → Adreno 系）
adb shell getprop ro.build.version.release        # Android 版本（基线 13 / K70 为 14）
adb shell getprop ro.build.version.incremental    # ROM 版本（基线 V816 / HyperOS 1.0）
adb shell cat /proc/meminfo | head -n1            # 内存总量（Plasma 6 建议 ≥ 5.5 GiB，低于 4 GiB 谨慎）
adb shell getprop ro.hardware.egl                 # EGL 驱动名：Adreno / mali
```

随后按 `docs/01-requirements.md` 完成：

1. **Termux**（F-Droid 版，勿用 Play 商店版）+ `termux-x11` App；
2. **存储权限**：`termux-setup-storage`（Android 弹窗必须允许，否则后续 `/sdcard` 互通全失败）；
3. **ADB 转发**：镜像被墙时 `adb reverse tcp:8080 tcp:8080` 等临时借用电脑代理，装完 `adb reverse --remove`；RDP 用 `adb forward tcp:13389 tcp:3389`（Windows 本机 3389 被占用，高位口 13389，见坑 #12）；
4. **Termux-X11 App 设置**：`Display resolution mode = Scaled`（150%~175%）+ `Capture external pointer when possible`。

**非 Adreno GPU（Mali 等）渲染回退项**：

- `virgl_test_server_android` + `GALLIUM_DRIVER=virpipe` 在 Adreno（Vulkan-GLES 桥）上验证通过；Mali 设备 `virgl_test_server_android` 可能不可用或渲染异常，`eglinfo -B` 若看不到 `virgl`，回退为软渲染：删去 `GALLIUM_DRIVER=virpipe` / `MESA_*_OVERRIDE` 变量（接受 `llvmpipe`，性能显著下降但稳定）；
- KWin 侧 `KWIN_COMPOSE=N` + `QT_QUICK_BACKEND=software` 的稳定性配置与 GPU 无关，**无论什么 GPU 都保留**；
- 验证一律用 `eglinfo -B`，**不要用 `glxinfo -B`**（`virpipe` 下报 `BadMatch (X_GetImage)`，见坑 #5）。

---

## 4. 已验证黄金复现路线（7 步直通，零弯路）

**铁律：跳过 Xfce、默认启用 VirGL GPU、直接从 KDE Plasma 6 起步。** 不要重蹈「先 Xfce 再推倒重装」的弯路（docs/06 弯路 #1）。

| 步 | 阶段目标 | 执行 | 验收标准 |
| :--- | :--- | :--- | :--- |
| 1 | 宿主准备 | Termux + Termux-X11 + `termux-setup-storage` + Scaled 缩放（docs/01） | `termux-setup-storage` 后 `$HOME/storage` 出现 `shared`；Termux-X11 App 可开空屏 |
| 2 | 容器部署 | `proot-distro install debian`（被墙时 `adb reverse` 借代理）；换源先 HTTP 装 `ca-certificates` 再切 HTTPS（docs/02） | `proot-distro login debian` 可进入；`cat /etc/os-release` = Debian 13 trixie；`apt update` 无错 |
| 3 | 用户与时区 | 建普通用户 `paduser` + 免密 sudo + `TZ=Asia/Shanghai`（docs/02） | `sudo whoami` = root；`date` 与物理机一致 |
| 4 | KDE Plasma 6 直装 | 容器内 `bash scripts/debian/setup-kde-plasma.sh`（装 `kde-plasma-desktop kwin-x11 konsole dolphin` + 中文 + 禁 GLX 合成 + 禁锁屏，docs/03） | `dpkg -l | grep plasma` 命中 6.3.x；`kwinrc` 含 `Enabled=false` / `OpenGLIsUnsafe=true`；`kscreenlockerrc` 含 `Autolock=false`、`Timeout=0` |
| 5 | 一键启动桌面 | Termux 侧 `bash scripts/termux/start-linux.sh`（VirGL + PulseAudio :4713 + X11 :0 + startplasma-x11，全变量见该脚本 21 行） | Termux-X11 出现完整 Plasma 6 桌面；容器内 `eglinfo -B` 看到 **`virgl`**（Adreno 设备应显示 `virgl (Adreno (TM) 650)`）；`pgrep kwin_x11`、`pgrep plasmashell` 均存活且**无 `drkonqi` 崩溃弹窗**；无黑屏/左上角小块壁纸 |
| 6 | 字体 + 存储互通 | Windows 侧 `python scripts/windows/push_winfonts.py`（30 字体推送）；容器内 `bash scripts/debian/setup-sdcard-links.sh`（/sdcard 软链 + Dolphin 书签，docs/04） | 容器内 `fc-list | grep -iE "simsun|simhei"` 命中宋体/黑体；Dolphin 左栏出现共享工作区书签，`~/共享工作区` 与 `/sdcard` 双向读写零复制 |
| 7 | 生产力套件 + RDP | 按 docs/04 装 Chromium / ONLYOFFICE / WPS 365 / Obsidian（全加 `--no-sandbox`，Obsidian 用 `arm64.tar.gz`）；Termux 侧 `bash scripts/termux/start-rdp.sh`（docs/05） | Chromium 播 B 站有声视频；Windows PowerShell `Test-NetConnection 127.0.0.1 -Port 13389` = **True**；`mstsc` 连 `127.0.0.1:13389` 看到同一 :0 GPU 桌面 |

补充验收：容器内 `date` 正确、`pulseaudio` TCP 模块含 `auth-anonymous=1` 且 `--exit-idle-time=-1`（B 站有声的根因，坑 #10）。

---

## 5. 高危避坑速查（Top 8 硬约束）

1. **Debian 13 先装证书**：`trixie` 最小镜像无 `ca-certificates`，HTTPS 清华源直接 `Unable to locate package`。先用 `http://` 源 `apt update && apt install -y ca-certificates`，再切 HTTPS。
2. **Termux 无 `/tmp`**：所有日志/套接字一律 `$TMPDIR`（`/data/data/com.termux/files/usr/tmp`），`virgl_test_server_android > /tmp/...` 必挂。
3. **`.sh` 单行、零 `\` 续行符、LF 换行**：跨端复制在 `\` 后引入尾随空格/CRLF 会报 `command not found` 直接退 shell。所有长命令写成单行。
4. **KWin 稳定性三件套不可省**：`kwinrc` 禁 GLX 合成（`Enabled=false` + `OpenGLIsUnsafe=true`）+ 启动变量 `KWIN_COMPOSE=N` + `QT_QUICK_BACKEND=software`。缺任一即 KWin 连环崩溃黑屏；GPU 验证只用 `eglinfo -B`，禁用 `glxinfo -B`。
5. **禁用 KDE 锁屏**：`kscreenlockerrc` 设 `Autolock=false`、`Timeout=0`（`powerdevilrc` 同步禁自动休眠）。`proot` 下 `unix_chkpwd` 无真实 setuid，锁屏后密码永远「解锁失败」死循环，只能锁屏交给 Android。
6. **Electron/CEF 全加 `--no-sandbox --disable-dev-shm-usage`**（ONLYOFFICE 额外 `--disable-gpu-sandbox`）：proot 无内核 namespace，沙箱必挂；系统级与用户级 `.desktop` 都要改。**Obsidian 只发 `arm64.tar.gz`，官方无 `arm64.deb`。**
7. **`x11vnc`/`xrdp` 必须由 Termux 宿主侧拉起**：容器内启动受 `proot-distro login --kill-on-exit` 清理，SSH 断开即消失。用 `setsid nohup proot-distro login ... -- exec` 独立拉起并 `--bind` X11 套接字（`start-rdp.sh` 已实现，勿在容器内手起）。
8. **PulseAudio 永不空闲退出**：TCP 模块必须 `auth-anonymous=1` + `--exit-idle-time=-1`，否则浏览器 10 分钟后无声。RDP 端口用 `adb forward tcp:13389 tcp:3389`（Windows 本机 3389 被 mstsc 服务占用，`10013` 错误）。

---

## 6. 协作、配额与安全红线

- **分流执行**：优先通过 `cospan-spark-delegation` 分流执行；当前可用资源包 `-Model sonnet` 对应 `glm-5.3-flash`，共 2000 万 tokens。高信息密度批量探测/安装类子任务下沉给子 Agent，主会话只做决策与验收。
- **长耗时任务**：`proot-distro install`、`apt install kde-plasma-desktop` 等动辄数十分钟，**严禁短间隔轮询**——用长间隔等待/完成通知式确认，不空转烧配额。
- **SSH 远程调试**：使用 `ssh-observable-session`，会话结束立即 `kill`，不留后台连接。
- **严禁提交**（`.gitignore` 已覆盖，勿手滑 `git add -f`）：
  - `macOS 配置 _ UniXNU.html`（本地参考 HTML）；
  - 任何 `*.deb`（WPS / ONLYOFFICE 等大体积安装包）；
  - 任何明文密码、临时 `askpass` 脚本、凭据文件。
- **Git 红线**：后台 `cospan-spark-delegation` CLI 严禁执行 `git commit` / `git push` / `git reset` / `git clean`；如新设备复现产生新适配记录，由主控复核无敏感信息后再按用户指示提交并推送至 GitHub 主仓。
