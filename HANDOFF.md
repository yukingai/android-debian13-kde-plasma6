# HANDOFF — Android 平板 Debian 13 + KDE Plasma 6 容器搭建 · 任务移交（唯一权威入口）

> 读者：新开的 Antigravity 会话 Agent。本文件是唯一入口，读完即可在任意新 Android 设备上完整复现本会话全部成果，零弯路。
> 风格：UniXNU 工程化、零废话、LF 换行、无明文密码、无真实局域网 IP / 设备序列号 / 私人姓名。

---

## 1. 移交背景、双仓信息与三设备已验证基线

- **本地 Git 仓库**：`D:\agent-workspace\2026\12\16`（`main` 分支；后台 CLI 子任务禁止执行 `git commit/push/reset`，由主控复核后按用户要求提交）。
- **双仓信息**：
  - **GitHub 主仓（Single Source of Truth，公开，MIT）**：`https://github.com/yukingai/android-debian13-kde-plasma6`；
  - **Gitee 自动镜像仓**：`https://gitee.com/yukingai/android-debian13-kde-plasma6`——由 GitHub Actions `.github/workflows/mirror-gitee.yml` 单向自动同步（GitHub → Gitee），**本地不做双推**，只提交 GitHub。
- **三设备已验证基线（免 Root，覆盖高通 Adreno + 联发科 Mali，Android 13 / 14 / 15）**：
  - Xiaomi Pad 5 Pro（`M2105K81AC`，board `kona`）/ Snapdragon 870 / Adreno 650 / HyperOS 1.0（Android 13）：`virgl (Adreno (TM) 650)` / OpenGL 4.3 Compatibility / OpenGL ES 3.2 / Mesa 25.0.7，`glmark2-es2 --size 800x600` 实测 **Score 154（各场景最高 173 FPS）**；容器内 `dd` 256 MiB 同步连续写入（`conv=fdatasync`）**727 MB/s**（0.369 s）；
  - Redmi K70（`23113RKC6C`，board `kalama`）/ Snapdragon 8 Gen 2 / **Adreno 740** / HyperOS（**Android 14**），`glmark2-es2` 实测 **93～156 FPS，Score 124**；
  - **vivo Y500（`V2506A`，board `mt6878`）/ ARM Mali-G615 MC2 / OriginOS（Android 15）**：免 Root，VirGL 零回退直通（OpenGL 4.3 Compatibility / OpenGL ES 3.1 / Mesa 25.0.7），`glmark2-es2 --size 800x600` 实测 **39～98 FPS，Score 83**；容器内 `dd` 256 MiB 同步连续写入 **389 MB/s**。
- **已验证结果**：Debian 13 `trixie` (aarch64) + KDE Plasma 6.3.6 (`startplasma-x11` + `kwin_x11` + BreezeDark + Papirus-Dark) + VirGL（Adreno 650 / Adreno 740 / Mali-G615 MC2 均为 `virgl`，OpenGL 4.3，GLES 3.2 / 3.1）+ xrdp/x11vnc（Windows `mstsc` 直连）。

### 文件索引（与最新仓库 100% 一致；无已删除的 `doc/` 目录，已彻底移除 ONLYOFFICE 与 Xfce）

| 路径 | 内容 |
| :--- | :--- |
| `README.md` | **英文主入口（FlClash 风格，GitHub 主页默认显示）**，双语链接切换 |
| `README_zh_CN.md` | **中文完整首页** |
| `LICENSE` | MIT 许可证 |
| `.github/workflows/mirror-gitee.yml` | GitHub → Gitee 单向自动镜像工作流 |
| `docs/01-requirements.md` ~ `docs/06-lessons-and-pitfalls.md` | 中文文档 6 篇（宿主配置 / 容器与 GPU / KDE Plasma 6 / 应用与字体 / 远程桌面 / 经验与坑） |
| `docs/en/01-requirements.md` ~ `docs/en/06-lessons-and-pitfalls.md` | 英文文档 6 篇（与中文一一对应） |
| `assets/images/` | `logo.svg`、`hero-desktop.png`、`kde-menu.png`、`wps-office.png`、`htop-virgl.png`（全部已隐私脱敏并遮挡第三方商标） |
| `scripts/termux/start-linux.sh` | 一键启动 VirGL + PulseAudio TCP :4713 + Termux-X11 :0 + KDE Plasma 6（`TMPDIR=$HOME/.kde-tmp` 独立运行时目录 + X0 套接字就绪轮询 + `sleep 1` 兜底，防冷启动黑屏） |
| `scripts/termux/stop-linux.sh` | 一键停止容器与后台渲染服务 |
| `scripts/termux/start-rdp.sh` | 一键启动 x11vnc :5900 + xrdp :3389 共享 :0（`TMPDIR=$HOME/.kde-tmp` 独立运行时目录；**内置自动保活 `sshd`**） |
| `scripts/termux/stop-rdp.sh` | 一键停止远程桌面服务 |
| `scripts/termux/setup-shortcuts.sh` | `Termux:Widget` 桌面 4 个带序号中文一键按钮：`1-启动KDE桌面` / `2-开启RDP远程` / `3-关闭KDE桌面` / `4-关闭RDP远程` |
| `scripts/debian/setup-kde-plasma.sh` | 容器内初始化 KDE Plasma 6、中文、时区与稳定配置 |
| `scripts/debian/setup-sdcard-links.sh` | `/sdcard` 软链接 + Dolphin 左侧书签 |
| `scripts/debian/setup-fcitx5.sh` | 容器内一键部署 Fcitx5 + 智能拼音中文输入法 |
| `scripts/debian/setup-taskview.sh` | rofi 暗黑窗口总览 + 一键新建虚拟桌面（类 Win11 任务视图；含 `Icon=window-duplicate`、`rofi 1.7.5` `@theme` 修复、Plasma 6 双参数 `createDesktop` + `StartupNotify=false`） |
| `scripts/debian/set-kde-clipboard` | KDE Klipper 剪贴板同步辅助 |
| `scripts/windows/push_winfonts.py` | 从 Windows `C:\Windows\Fonts\` 提取 30 个办公字体推送到平板（支持 `--host termux-adb`） |
| `scripts/windows/watch_clipboard.py` | Windows 侧监听剪贴板变化并推送（跨端剪贴板自动同步，窗口化运行；自动优先挂载 `$HOME/.kde-tmp:/tmp` 并注入中文 locale；内置 ADB `transport_id` 跟踪与端口转发自动自愈 `8022→8022`/`13389→3389`，支持 `--serial` / `--ssh-port` / `--adb-check-interval` / `--no-adb-forward`） |

明确终态：`scripts/windows/` 仅 `push_winfonts.py` 与 `watch_clipboard.py`（**已删除 `sync_clipboard.ps1`**）；无 `doc/` 目录；Office 仅保留 WPS 365；**已彻底移除 ONLYOFFICE 与 Xfce**。

---

## 2. 新会话开场复制即用 Prompt

```text
请先读取 D:\agent-workspace\2026\12\16\HANDOFF.md 并严格按其执行：
本次任务是在一台【新 Android 设备】上零弯路复现该仓库的 Debian 13 + KDE Plasma 6 容器搭建。要求：
1. 可观测规范：ADB 操作一律走全局 Skill「adb-observable-session」，Termux SSH 一律走「ssh-observable-session」，
   所有操作在 Background Tasks 面板实时可见，用完即 kill，不留后台连接；
2. 常规文档/脚本类任务走「cospan-spark-delegation」分流（-Model sonnet → glm-5.3-flash，2000 万 tokens 配额），
   主会话只做决策与验收；
3. 先做第 3 节「新设备接入、硬件探测与宿主前置」（含幽灵进程放宽与 Termux 三件套 ADB 授权命令），
   再按第 4 节「黄金 8 步直通路线」复现：默认 Android GPU 可用，直接从 KDE Plasma 6 起步，
   先 eglinfo -B 验 VirGL 再装桌面；
4. 网络代理优先直接使用 Android 物理机代理软件（Clash/FlClash TUN VPN，Termux 不绕过），
   严禁在任何脚本或配置文件中写死代理 IP/端口；
5. 所有脚本直接复用 scripts/ 现成脚本，不要重写；.sh 单行、零 \ 续行符、LF 换行；
   严守第 5 节 Top 20 硬约束与第 6 节安全红线；
6. 长耗时安装（apt / proot-distro install，尤其步 4 的 papirus-icon-theme 双轮建缓存 20～40 分钟）
   严禁短间隔轮询，设 5～10 分钟长间隔等待或通知式确认，勿误判卡死而强杀。
新设备基线可能与小米平板 5 Pro / Redmi K70 / vivo Y500（V2506A）不同，凡 GPU 非 Adreno（如 Mali）先看第 3 节渲染回退项再动手。
```

---

## 3. 新设备接入、硬件探测与宿主前置（Android 13–15 / HyperOS & OriginOS）

### 3.1 硬件探测（ADB 命令全部单引号，防 PowerShell 5.1 展开）

新设备插上 USB 后首轮检查（Windows 侧 PowerShell / adb）：

```sh
adb devices -l                                    # 确认已授权（device 状态，非 unauthorized）
adb shell getprop 'ro.product.model'              # 型号（基线 M2105K81AC / 23113RKC6C / V2506A）
adb shell getprop 'ro.board.platform'             # SoC 平台（基线 kona / kalama / mt6878）
adb shell getprop 'ro.hardware'                   # HAL（qcom → Adreno 系）
adb shell getprop 'ro.build.version.release'      # Android 版本（基线 13 / 14 / 15）
adb shell getprop 'ro.build.version.incremental'  # ROM 版本（HyperOS / OriginOS）
adb shell getprop 'ro.hardware.egl'               # EGL 驱动名：Adreno / mali
adb shell 'cat /proc/meminfo | head -n1'          # 内存总量
adb shell 'df -h /data | tail -n1'                # 存储评估：建议 ≥ 15 GB 可用（容器+Plasma 6+应用套件）
```

内存 < 4 GiB 或存储 < 15 GB 时先与用户确认再动手；Plasma 6 建议 ≥ 5.5 GiB。

### 3.2 Android 12–14 幽灵进程限制放宽（防 `Signal 9` 强杀，必做）

```sh
adb shell device_config put activity_manager max_phantom_processes 2147483647
adb shell settings put global settings_enable_monitor_phantom_procs false
```

否则 KDE 桌面与 VirGL 后台进程切后台即被系统强杀。设备重启后需重放。

### 3.3 一键 ADB 电源无限制 + 悬浮窗授权（vivo OriginOS / HyperOS 必做）

防 Termux:Widget 报 `Display over other apps` 权限错误及后台强杀。**HyperOS 上悬浮窗是「uid 级 + 包级」双层控制，仅写包级 `appops` 会被系统重置回 `ignore`**，必须对 Termux 三件套同时写入 `--uid` 与包级双层 `allow`：

```sh
adb shell 'for p in com.termux com.termux.x11 com.termux.widget; do dumpsys deviceidle whitelist +$p; appops set $p RUN_ANY_IN_BACKGROUND allow; appops set --uid $p SYSTEM_ALERT_WINDOW allow; appops set $p SYSTEM_ALERT_WINDOW allow; done'
```

OriginOS 图形入口补充授权：「设置 → 电池 → 后台耗电管理 → 允许后台高耗电」（对 Termux 三件套逐个开启）；HyperOS 图形入口补充授权：「设置 → 应用设置 → 应用管理 → Termux → 权限管理 → 开启『显示悬浮窗』与『后台弹出界面』」。

### 3.4 HyperOS 安装受限 App 的替代通道

HyperOS 下 `adb install` 报 `INSTALL_FAILED_USER_RESTRICTED` 时，改走：

```sh
adb push <apk> /sdcard/Download/
adb shell 'am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d file:///sdcard/Download/<apk>'
```

触发 MediaStore 扫描后在设备上手动点击安装。

### 3.5 Termux 免密 SSH 通道

1. Windows 侧生成专用密钥：`ssh-keygen -t ed25519 -f ~\.ssh\id_ed25519_termux -N '""'`；
2. 推公钥：`adb push ~\.ssh\id_ed25519_termux.pub /sdcard/Download/`，Termux 内
   `mkdir -p ~/.ssh && cat /sdcard/Download/id_ed25519_termux.pub >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys`；
3. 通道：`adb forward tcp:8022 tcp:8022`，Windows 侧 `ssh -p 8022 -i ~\.ssh\id_ed25519_termux <user>@127.0.0.1`；
4. **Termux 首次装 `openssh` 必先 `pkg upgrade -y`**（防 `libcrypto.so.4` 缺失）；SSH 报 `no hostkeys` 时补 `ssh-keygen -A`。
   SSH 操作一律走 `ssh-observable-session`，用完即 `kill`。

### 3.6 宿主前置其余项

- Termux（F-Droid 版，勿用 Play 商店版）+ `termux-x11` App；存储权限 `termux-setup-storage`（弹窗必须允许）；
- Termux-X11 App：`Display resolution mode = Scaled`（150%~175%）+ `Capture external pointer when possible`；
- 镜像被墙时临时 `adb reverse tcp:8080 tcp:8080` 借电脑代理，装完 `adb reverse --remove`（**不写死代理 IP/端口**）；
- RDP 端口转发：`adb forward tcp:13389 tcp:3389`。

### 3.7 非 Adreno（Mali）GPU 回退策略

- `virgl_test_server_android` + `GALLIUM_DRIVER=virpipe` 在 Adreno（Vulkan-GLES 桥）验证通过；Mali 侧 **Mali-G615 MC2（`mt6878`，Android 15）已实测一次直通 VirGL 成功（`virgl` / OpenGL 4.3 Compatibility / GLES 3.1 / Mesa 25.0.7），无需软渲染回退**；仅当其他老旧 Mali 驱动 `eglinfo -B` 无法命中 `virgl` 时，再回退软渲染——删去 `GALLIUM_DRIVER=virpipe` / `MESA_*_OVERRIDE`（接受 `llvmpipe`，性能下降但稳定）；
- KWin 侧 `KWIN_COMPOSE=N` + `QT_QUICK_BACKEND=software` 与 GPU 无关，**无论什么 GPU 都保留**；
- 验证一律用 `eglinfo -B`，**禁用 `glxinfo -B`**（`virpipe` 下报 `BadMatch (X_GetImage)`）。

---

## 4. 黄金复现路线（8 步直通，零弯路）

**铁律：默认 Android GPU 可用，先 `eglinfo -B` 验 VirGL 再直接从 KDE Plasma 6 构建桌面。**

### 步 1：宿主准备

- F-Droid **同签名**三件套：Termux + Termux-X11 + `Termux:Widget`；`termux-setup-storage` 授权存储；
- Termux-X11 App 设 `Scaled` 缩放（150%~175%）+ 外部指针捕获；
- 执行第 3.2 节幽灵进程放宽 + 第 3.3 节一键 ADB 电源无限制 + 悬浮窗授权（`SYSTEM_ALERT_WINDOW` / `deviceidle whitelist`，OriginOS 另走图形入口开「允许后台高耗电」）；
- 执行 `bash scripts/termux/setup-shortcuts.sh` 生成 4 个带序号中文一键桌面按钮（`1-启动KDE桌面` / `2-开启RDP远程` / `3-关闭KDE桌面` / `4-关闭RDP远程`），其中 `2-开启RDP远程` 内置自动保活 `sshd`。

验收：`$HOME/storage` 出现 `shared`；Termux-X11 可开空屏；`~/.shortcuts/` 含 4 个脚本；点桌面按钮无 `Display over other apps` 报错。

### 步 2：Debian 13 容器 + 优先 GPU 验收

- `proot-distro install debian`（被墙时临时 `adb reverse`）；
- **换源前必先 `rm -f /etc/apt/sources.list.d/debian.sources`**，再用 HTTP 清华源 `apt update && apt install -y ca-certificates`，然后切 HTTPS；
- **先装 GPU 栈：`apt install -y libgl1-mesa-dri mesa-utils`，跑 `eglinfo -B` 确认出现 `virgl` 后再装桌面**（Adreno 设备应显示 `virgl (Adreno (TM) 650/740)`）。

验收：`cat /etc/os-release` = Debian 13 trixie；`apt update` 无错；`eglinfo -B` 见 `virgl`。

### 步 3：普通用户与时区

建普通用户 `paduser` + 免密 sudo + `TZ=Asia/Shanghai` + `zh_CN.UTF-8`（docs/02）。

验收：`sudo whoami` = root；`date` 与物理机一致；`locale` 含 `zh_CN.UTF-8`。

### 步 4：KDE Plasma 6 直装 + 中文输入法 + 任务视图

容器内依次：`bash scripts/debian/setup-kde-plasma.sh` → `bash scripts/debian/setup-fcitx5.sh` → `bash scripts/debian/setup-taskview.sh`。

**注意**：`papirus-icon-theme` 的 `postinst` 在 proot 下会跑两轮图标缓存（`gtk-update-icon-cache`），耗时 20～40 分钟属正常，设 5～10 分钟长间隔等待，勿误判卡死而强杀（见坑 #15）。

验收：`dpkg -l | grep plasma` 命中 6.3.x；`kwinrc` 含 `Enabled=false` / `OpenGLIsUnsafe=true`；`kscreenlockerrc` 含 `Autolock=false`、`Timeout=0`；fcitx5 拼音可输入；rofi 任务视图可用。

### 步 5：一键启动桌面与验收

Termux 侧 `bash scripts/termux/start-linux.sh`（后台脱离启动：VirGL + PulseAudio :4713 + X11 :0 + startplasma-x11）。

验收：Termux-X11 出现完整 Plasma 6 桌面；容器内 `pgrep kwin_x11`、`pgrep plasmashell`、`pgrep fcitx5` 均存活；**无 `drkonqi` 崩溃弹窗**；`eglinfo -B` 见 `virgl`；无黑屏/左上角小块壁纸。

### 步 6：Windows 30 字体 + `/sdcard` 存储互通

- Windows 侧：`python scripts/windows/push_winfonts.py --host termux-adb`（30 字体推送）；
- 容器内：`bash scripts/debian/setup-sdcard-links.sh`（`/sdcard` 软链 + Dolphin 书签）。

验收：`fc-list | grep -iE 'simsun|simhei'` 命中宋体/黑体；Dolphin 左栏书签、`~/共享工作区` 与 `/sdcard` 双向读写零复制。

### 步 7：生产力与开发套件（Office 只装 WPS 365，无 ONLYOFFICE）

- **Chromium** 设默认浏览器三处联动（系统默认 + KDE 默认应用 + `.desktop`），Gemini 用 `--app=` 独立窗口；
- **WPS 365 必做**：`mv addons/cef/libm.so.6{,.bak}`（旧 libm 冲突致 `-1002` 与新建转圈，见坑 #10）+ `prome_independ` 独立启动；
- **Obsidian** 用 `arm64.tar.gz`（官方无 `arm64.deb`），全加 `--no-sandbox`；
- **Antigravity 2.0 App**：下官网 Linux ARM64 `.tar.gz`，勿装 1.x IDE；实际解压路径为 `/opt/Antigravity-arm64/antigravity-app`；桌面图标从 `resources/app.asar` 提取 `icon.png`（`npx asar extract` 或 `asar` CLI）写入 `.desktop` 的 `Icon=`；新建项目后需重启一次刷新（proot 无 `inotify`）；
- 系统级按需选装：`apt install -y git python3-venv python3-pip`；
- 其余：VLC、`htop`（**替代 `btop`**，Android 禁读 `/sys/devices`）、Flameshot。

### 步 8：RDP 远程桌面 + 自动中文剪贴板

- 容器内先 `mkdir -p /home/paduser/.vnc && chmod 700 /home/paduser/.vnc`（`x11vnc -storepasswd` 不自动建目录），再执行 **`x11vnc -storepasswd /home/paduser/.vnc/passwd`** 设访问口令——**严禁在外层 Termux Shell 直接 `~`，路径会提前展开到 Termux 家目录致容器内读不到报 `VNC password failed`**；VNC 密码最多 8 位（超长仅取前 8 位）；
- Termux 侧 `bash scripts/termux/start-rdp.sh`（已含 `-noshm -xrandr resize`，防旋转崩溃；自动保活 `sshd`）；
- Windows 侧 `adb forward tcp:13389 tcp:3389`，`mstsc` 连 `127.0.0.1:13389`（USB 闪断/重启会清空转发，用 `watch_clipboard.py` 自动自愈）；
- 部署 `scripts/debian/set-kde-clipboard` + Windows 侧窗口化运行 `watch_clipboard.py` 实现自动中文剪贴板同步（VNC RFB 3.8 天然过滤中文，见坑 #11）；多设备用 `--serial` 指定，纯 Wi-Fi 直连可加 `--no-adb-forward` 跳过 ADB 转发自愈。

验收：PowerShell `Test-NetConnection 127.0.0.1 -Port 13389` = **True**；`mstsc` 看到同一 :0 GPU 桌面；Windows 复制中文 → Klipper 可粘贴。

补充验收：容器内 `date` 正确；`pulseaudio` TCP 模块含 `auth-anonymous=1` 且 `--exit-idle-time=-1`（浏览器有声根因，坑 #8/#10）。

---

## 5. 高危避坑速查（Top 20 硬约束）

1. **Debian 13 先装证书**：`trixie` 最小镜像无 `ca-certificates`，HTTPS 源直接 `Unable to locate package`。先用 `http://` 源装 `ca-certificates` 再切 HTTPS。
2. **Termux 无 `/tmp`**：日志/套接字一律 `$TMPDIR`，`virgl_test_server_android > /tmp/...` 必挂。
3. **`.sh` 单行、零 `\` 续行符、LF 换行**：跨端复制在 `\` 后引入尾随空格/CRLF 会报 `command not found` 直接退 shell。
4. **KWin 稳定性三件套不可省**：`kwinrc` 禁 GLX 合成（`Enabled=false` + `OpenGLIsUnsafe=true`）+ `KWIN_COMPOSE=N` + `QT_QUICK_BACKEND=software`。GPU 验证只用 `eglinfo -B`，禁用 `glxinfo -B`。
5. **禁用 KDE 锁屏**：`kscreenlockerrc` 设 `Autolock=false`、`Timeout=0`（`powerdevilrc` 同步禁自动休眠）。proot 下 `unix_chkpwd` 无 setuid，锁屏后永远「解锁失败」死循环。
6. **Electron/CEF 全加 `--no-sandbox --disable-dev-shm-usage`**；系统级与用户级 `.desktop` 都要改。Obsidian 只发 `arm64.tar.gz`。Office 只装 WPS 365 一款（无 ONLYOFFICE）。
7. **`x11vnc`/`xrdp` 必须由 Termux 宿主侧拉起**：容器内启动受 `proot-distro login --kill-on-exit` 清理，SSH 断开即消失。用 `start-rdp.sh`（`setsid nohup` 独立拉起 + `--bind` X11 套接字 + 自动保活 `sshd`），勿在容器内手起。
8. **PulseAudio 永不空闲退出**：TCP 模块必须 `auth-anonymous=1` + `--exit-idle-time=-1`，否则浏览器 10 分钟后无声。RDP 端口用 `adb forward tcp:13389 tcp:3389`（Windows 本机 3389 被 mstsc 服务占用）。
9. **Termux 首次装 `openssh` 必先 `pkg upgrade`**（防 `libcrypto.so.4` 缺失），缺主机密钥补 `ssh-keygen -A`；**Debian 13 换源必先删 `/etc/apt/sources.list.d/debian.sources`** 再写清华源。
10. **WPS 365 在 Debian 13（glibc 2.41）报 `-1002` 与新建转圈**，根因是 `addons/cef/libm.so.6` 旧库冲突，一行 `mv addons/cef/libm.so.6{,.bak}` 彻底解决。
11. **RDP（`x11vnc`）必带 `-noshm -xrandr resize`** 防旋转崩溃；VNC RFB 3.8 天然过滤中文且 `proot --kill-on-exit` 会杀 `xclip`，用 `set-kde-clipboard` + `watch_clipboard.py` 写入 Klipper 解决。
12. **容器网络共享 Android 物理机栈**：优先直接开手机本机 Clash/FlClash TUN VPN（Termux 不绕过、关 Wi-Fi 手动代理），**严禁在 `.sh` 中写死代理 IP/端口**；资源监控用 `htop` 不用 `btop`（Android 禁读 `/sys/devices`）；Antigravity 2.0 必须下官网 Linux ARM64 `.tar.gz`，新建项目后重启一次刷新（proot 无 `inotify`）。
13. **`x11vnc -storepasswd` 必须传容器绝对路径 `/home/paduser/.vnc/passwd`**：在外层 Termux Shell 用 `~` 会提前展开致 `VNC password failed`；且 VNC 密码仅识别前 8 位。
14. **`rofi 1.7.5` 的 `@theme "Arc-Dark"` 必须写在 `configuration { ... }` 块外**（块内不生效）；Plasma 6 `createDesktop` DBus 需传 2 参数 `(position, name)`（旧 1 参数调用报错），且新建 `.desktop` 需加 `StartupNotify=false` 防点击空转圈。
15. **`papirus-icon-theme.postinst` 在 proot 下会执行两轮 `gtk-update-icon-cache`（耗时 20～40 分钟），属正常构建勿强杀**；Termux 三件套需用 ADB 放开 `SYSTEM_ALERT_WINDOW` 与 `deviceidle whitelist`（见第 3.3 节一键命令），否则 Widget 报悬浮窗权限错误 / 后台被杀。
16. **Widget 重启后 Termux-X11 黑屏只剩 `❌` 光标**（根因实锤：Termux 冷启动会**异步清空 `$PREFIX/tmp`**，删掉正在使用的 `.X11-unix/X0`、`.virgl_test`、`dbus-*` 套接字，`/proc/<pid>/fd/1` 显示 `(deleted)`）：彻底根治方案是**独立运行时目录 `$HOME/.kde-tmp`**——`start-linux.sh` / `start-rdp.sh` / `watch_clipboard.py` 统一 `export TMPDIR="$HOME/.kde-tmp"` + `virgl_test_server_android --socket-path "$TMPDIR/.virgl_test"` + 容器 `--bind "$TMPDIR:/tmp"` 替代 `--shared-tmp`，物理脱离 `$PREFIX/tmp` 清空范围（实机压测 `rm -rf $PREFIX/tmp/*` 后桌面/X11/VirGL/RDP/剪贴板 100% 不受影响）。原有防御继续保留：`export PREFIX`/`mkdir -p "$TMPDIR"`、清理旧 `.X0-lock`/`.X11-unix/X0`、循环等待 X0 套接字就绪 + `sleep 1` 兜底再拉 `startplasma-x11`。
17. **重启后 RDP 卡死在 `xrdp` 登录框进不去**：旧 `x11vnc` 在 proot 下失去 `:0` 后僵死且忽略 `SIGTERM`，霸占 `5900` 端口（`x11vnc.log` 报 `ListenOnTCPPort: Address already in use`），`xrdp` 连上的是僵死旧实例。修复：`start-rdp.sh`/`stop-rdp.sh` 先 `pkill -f`（SIGTERM）等 `0.5s` 再补 `pkill -9 -f`（SIGKILL）兜底，确保 `5900`/`3389` 端口彻底释放。
18. **`x11vnc -storepasswd` 不会自动创建目录**：容器内若不存在 `/home/paduser/.vnc`，密码文件写入静默失败并报 `VNC password failed`。先 `mkdir -p /home/paduser/.vnc && chmod 700 /home/paduser/.vnc`，再以容器绝对路径写入 6～8 位密码并重启 `bash ~/start-rdp.sh`。
19. **USB 闪断/拔插/设备重启会清空 `adb forward`**：ADB `transport_id` 变更后 Windows 侧 `13389→3389` / `8022→8022` 转发全部失效，`mstsc` 突然连不上 `127.0.0.1:13389`。用 `watch_clipboard.py` 自动自愈：拉起 `mstsc` 前检测在线设备并补齐转发，运行期间检测到 `transport_id` 变更或 SSH 失败自动重建转发并重试同步（支持 `--serial` / `--ssh-port` / `--adb-check-interval` / `--no-adb-forward`）。
20. **`proot-distro remove debian` 报 `is busy` 删不掉**：KDE 会话残留的 `startplasma-x11` 进程仍挂在容器内。先 `pgrep -f startplasma-x11` 找到并 `kill`（必要时 `pkill -9 -f startplasma-x11`），再执行 `proot-distro remove` 即可正常删除。

---

## 6. 协作、可观测性、双仓同步与安全红线

- **可观测三件套分工**：
  - `adb-observable-session`：所有 ADB 操作（探测、push/install、forward、幽灵进程放宽、电源/悬浮窗授权）走此 Skill，Background Tasks 面板实时可见，用完即 `kill`；
  - `ssh-observable-session`：所有 Termux SSH 操作（容器内命令、脚本部署）走此 Skill，会话结束立即 `kill`，不留后台连接；
  - `cospan-spark-delegation`：常规文档/脚本任务分流（`-Model sonnet` → `glm-5.3-flash`，2000 万 tokens 配额），高信息密度批量探测/安装下沉给子 Agent，主会话只做决策与验收。
- **长耗时任务**：`proot-distro install`、`apt install kde-plasma-desktop`、`papirus-icon-theme` 双轮建缓存动辄数十分钟，**严禁短间隔轮询**——用长间隔等待/完成通知式确认，不空转烧配额。
- **双仓同步**：GitHub 主仓为唯一提交目标（Single Source of Truth），Gitee 由 GitHub Actions `.github/workflows/mirror-gitee.yml` 自动镜像，**本地不做双推**。
- **跨电脑 MCP 配置**：Antigravity GitHub/Gitee MCP 配置与自动同步方法见上层目录 `D:\agent-workspace\Antigravity-GitHub-Gitee-MCP-Sync-Guide.md`。
- **严禁提交**（`.gitignore` 已覆盖，勿手滑 `git add -f`）：
  - `macOS 配置 _ UniXNU.html`（本地参考 HTML）；
  - `参考的Readme/`（本地参考资料目录）；
  - `apk/` 目录及任何 `*.deb`、`*.apk`（大体积安装包）；
  - 任何明文密码、临时 `askpass` 脚本、凭据文件。
- **Git 红线**：后台 `cospan-spark-delegation` CLI 严禁执行 `git commit` / `git push` / `git reset` / `git clean`；如新设备复现产生新适配记录，由主控复核无敏感信息（无局域网 IP、设备序列号、私人姓名、明文密码）后再按用户指示提交并推送至 GitHub 主仓。
