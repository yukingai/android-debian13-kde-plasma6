# 6. 有效方法、可用软件与踩坑复盘

> **简体中文** · [English](en/06-lessons-and-pitfalls.md)

本页完整记录本次在三设备基线上从零构建 Debian 13 桌面容器全过程中**沉淀下来的有效方法**、**实测可用软件矩阵**，以及**走过的弯路与真实踩坑记录**，供后续复现或移植到其他 Android 设备时直接避雷。

**三设备基线**：
- 小米平板 5 Pro（Snapdragon 870 / Adreno 650 / HyperOS 1.0）
- Redmi K70（Snapdragon 8 Gen 2 / Adreno 740 / Android 14）
- vivo Y500（V2506A）（SoC `mt6878` / Mali-G615 MC2 / OriginOS Android 15，免 Root VirGL 零回退直通，`glmark2-es2` 39～98 FPS / Score 83）

---

## 一、实测有效的方法沉淀

| 领域 | 最终验证有效的方法 | 核心收益 |
| :--- | :--- | :--- |
| **桌面选型** | 默认 Android GPU 可用，直接安装 **KDE Plasma 6（`startplasma-x11`）** | 原生现代暗黑 UI、应用网格启动台、统一配置中心，免去拼凑 Dock/启动器 |
| **高分屏统一缩放** | 在 **Termux-X11 App 设置**开启 `Display resolution mode = Scaled`（`150%`～`175%`） | 从宿主底层统一硬件缩放，彻底终结 GTK / Qt / Electron 缩放割裂 |
| **外接鼠标右键** | 在 Termux-X11 开启 `Capture external pointer when possible` | 鼠标右键恢复为真正的 Linux 右键菜单，不再触发 Android 返回 |
| **GPU 硬件加速** | `virglrenderer-android` + `chmod 777 "$TMPDIR/.virgl_test"` + `GALLIUM_DRIVER=virpipe` | 实测 `virgl (Adreno (TM) 650/740)` / OpenGL 4.3 / OpenGL ES 3.2，浏览器视频与图形流畅；Mali-G615 MC2 亦零回退直通 `virgl` |
| **KDE 稳定性双保险** | `kwinrc` 禁用 GLX 合成 + `KWIN_COMPOSE=N` + `QT_QUICK_BACKEND=software` | 彻底消灭 KWin 崩溃与黑屏，同时保留应用层 VirGL GPU 加速 |
| **锁屏与时区** | 禁用 `kscreenlockerrc` 与 `powerdevilrc` 自动锁屏 + `TZ=Asia/Shanghai` | 避免 `proot` 下 PAM 锁屏无法解锁死循环，时间与物理机同步 |
| **代理策略** | 直接用 Android 物理机本机代理软件（Clash / FlClash / v2rayNG 的 VPN/TUN 模式） | 容器内所有应用零配置真全局透明代理，详见「五、容器网络模型与代理方案」 |
| **Office 字体** | 从 Windows `C:\Windows\Fonts\` 批量导入 30 个办公字体并 `fc-cache -fv` | 彻底消除 WPS 缺失宋体、黑体、Wingdings、Symbol 弹窗 |
| **文件双向互通** | `/sdcard/LinuxWorkspace` + 家目录软链接 + Dolphin `user-places.xbel` 书签 | Android 与 Debian 零复制读写同一份笔记与文档 |
| **RDP 远程桌面** | Termux 侧 `setsid nohup` 拉起 `x11vnc :5900` + `xrdp :3389`（`libvnc.so`） | 绕开 `proot` PAM 限制，保留 GPU 画面，兼容 Windows `mstsc` |
| **RDP 中文剪贴板** | Windows 端 `watch_clipboard.py` 轮询 + 容器内 `set-kde-clipboard` 经 DBus 写 Klipper | 绕开 RFB 3.8 Latin-1 协议限制，UTF-8 中文无损自动同步 |
| **x11vnc 抗旋转** | `-noshm -xrandr resize` + `LANG=zh_CN.UTF-8 LC_ALL=zh_CN.UTF-8` | 免疫横竖屏切换触发的 `MIT-SHM BadMatch` 崩溃 |

---

## 二、实测可用的 ARM64 软件矩阵

| 软件 | 安装方式 | 状态 | 备注 |
| :--- | :--- | :--- | :--- |
| **KDE Plasma 6.3.6** | `apt install kde-plasma-desktop kwin-x11 konsole dolphin` | ✅ 稳定 | 需禁用 KWin GLX 合成与锁屏 |
| **Chromium**（默认浏览器） | `apt install chromium chromium-l10n` | ✅ 稳定 | 需 `--no-sandbox --disable-dev-shm-usage`；B 站视频正常；已注册三处联动默认浏览器 |
| **Gemini 独立窗口** | `chromium --app=https://gemini.google.com` | ✅ 稳定 | PWA 模式无地址栏，桌面入口直开 |
| **WPS Office 365 (12.1)**（唯一 Office） | 官方 ARM64 `.deb`（浏览器下载） | ✅ 稳定 | `libm.so.6` 一行修复 + 导入 Windows 字体后排版体验极佳 |
| **Obsidian 1.15** | 官方 GitHub `arm64.tar.gz` | ✅ 稳定 | 类 Typora Live Preview；需 `--no-sandbox --disable-dev-shm-usage` |
| **Antigravity 2.0 App (`v2.42.0`)** | 官网 Linux ARM64 `.tar.gz` | ✅ 稳定 | 需 `--no-sandbox --disable-dev-shm-usage`；解压至 `/opt/Antigravity-arm64/`；勿装旧版 `antigravity-debian` 1.x IDE |
| **LibreOffice (GTK3)** | `apt install libreoffice libreoffice-gtk3 libreoffice-l10n-zh-cn` | ✅ 稳定 | 设 `SAL_USE_VCLPLUGIN=gtk3` + `notebookbar.ui` 现代选项卡 |
| **VLC 3.0** | `apt install vlc` | ✅ 稳定 | 影音播放，音频走 PulseAudio 出手机扬声器 |
| **Flameshot** | `apt install flameshot` | ✅ 稳定 | 截图标注开箱即用 |
| **`htop`** | `apt install htop` | ✅ 稳定 | 替代 `btop`（后者读不了 Android `/sys/devices`） |
| **Python 3.13 + Git** | `apt install git python3-venv python3-pip` | ✅ 稳定 | `/usr/bin/` 系统级安装，全用户可用 |
| **xrdp + x11vnc** | `apt install xrdp x11vnc` | ✅ 稳定 | Windows `mstsc` 通过 USB `13389` 或 Wi-Fi `3389` 直连 |

---

## 三、走过的弯路复盘

1. **误装旧版 `antigravity-debian` APT 源的 1.x IDE**
   - **教训**：APT 源里的 1.x 包是 IDE 版而非 2.0 App，且其后端进程在 `proot` 中极易崩溃。**必须从官网下载 Linux ARM64 的 `Antigravity.tar.gz`（实测 `v2.42.0`）解压安装**，并在启动包装中加 `--no-sandbox --disable-dev-shm-usage`。
2. **试图在容器启动脚本中写死局域网代理 IP 与端口**
   - **教训**：一旦局域网代理的 IP/端口变动，所有 `.sh` 脚本与配置文件都要逐一修改，维护繁琐且极易遗漏。**正解是直接使用 Android 物理机本机代理软件的 VPN/TUN 模式**（详见「五」），容器内零配置真全局透明代理；脚本级代理仅保留 `adb reverse` 一次性场景。
3. **试图为平板用 ADB 安装官方「PC 级 WPS」APK**
   - **教训**：小米官方 PC 级 WPS（`com.xiaomi.wpslauncher`）绑定小米平板 6 系列及更新机型的澎湃 OS 底层 PC 引擎框架与白名单，小米平板 5 Pro 无可用独立 APK；直接在 Debian 13 容器内安装原生 Linux ARM64 版 WPS 365（唯一使用的 Office 办公软件）才是正解。
4. **尝试探测 WPS 公开 CDN 历史直链**
   - **教训**：金山公开 CDN 的 ARM64 历史直链现已全部返回 `403/404`，需通过官方下载页或信创渠道获取 `.deb` 后离线安装。
5. **安装 `btop` 做系统监控**
   - **教训**：Android SELinux 限制导致 `btop` 无法读取 `/sys/devices`，启动即报错。**直接使用 `htop`**，功能足够且零报错。

---

## 四、真实大坑与根因修复

| # | 踩坑现象 | 根因分析 | 最终解决方案 |
| :--- | :--- | :--- | :--- |
| 1 | Termux 首次 `pkg install openssh` 报 `libcrypto.so.4` 缺失，`ssh-keygen -A` 也失败 | 新装 Termux 未先 `pkg upgrade`，旧仓库索引拉到与当前环境不匹配的包 | 先执行 `pkg upgrade -y` 刷新全部基础包后再 `pkg install openssh`；密钥缺失时用 `ssh-keygen -A` 补齐 |
| 2 | `proot-distro install debian` 报 `Errno 110` 超时 | 默认从 Docker Hub 拉取镜像，直连被阻断 | 通过 `adb reverse` 临时借用电脑代理端口，装完后 `adb reverse --remove` |
| 3 | Debian 13 换清华 HTTPS 源后报 `Unable to locate package` | Debian 13（`trixie`）最小化镜像默认未预装 `ca-certificates`，且可能残留官方 `debian.sources` | 先用 `http://` 清华源执行 `apt update && apt install -y ca-certificates`，再切回 HTTPS；检查并清空 `/etc/apt/sources.list.d/debian.sources` 中的残留官方源 |
| 4 | 启动脚本报 `--load=...: command not found` 且直接退回 shell | 跨端复制粘贴在 `\` 续行符后引入了尾随空格或 CRLF | 所有 `.sh` 脚本的长命令统一写成**单行、零 `\` 续行符**，使用 LF 换行 |
| 5 | `virgl_test_server_android > /tmp/virgl.log` 报错 | Termux 宿主没有 `/tmp` 目录 | 统一改用 `$TMPDIR`（`/data/data/com.termux/files/usr/tmp`） |
| 6 | `glxinfo -B` 报 `X Error: BadMatch (X_GetImage)` | Termux-X11 + `virpipe` 在 GLX 路径存在 `X_GetImage` 限制 | 使用 `eglinfo -B` 验证 GPU（正确显示 `virgl (Adreno (TM) 650/740)`） |
| 7 | KDE 启动后黑屏 + 连续弹出 `KWin 意外关闭` | `kwin_x11` 在 VirGL 上开启 GLX 合成触发驱动不稳定检测并崩溃 | `kwinrc` 设 `Enabled=false`、`OpenGLIsUnsafe=true`，启动变量加 `KWIN_COMPOSE=N` 与 `QT_QUICK_BACKEND=software` |
| 8 | KDE 超时锁屏后输入密码永远提示「解锁失败」 | `kscreenlocker_greet` 调用 `unix_chkpwd` 需要真实 `setuid root` 读 `/etc/shadow`，`proot` 下恒失败 | `kscreenlockerrc` 彻底禁用自动锁屏（`Autolock=false`、`Timeout=0`），交由 Android 物理机锁屏 |
| 9 | Chromium / Obsidian / Antigravity 点击菜单图标无反应 | Electron / CEF 沙箱在无 Root `proot` 下缺少内核 namespace 权限，且 DE 优先读系统级 `.desktop` | 同步给系统级与用户级 `.desktop` 加上 `--no-sandbox --disable-dev-shm-usage` |
| 10 | 容器内系统时间比物理机慢 8 小时 | Debian 最小化镜像默认为 UTC 时区 | 软链 `/usr/share/zoneinfo/Asia/Shanghai` 到 `/etc/localtime` 并在启动脚本加 `TZ=Asia/Shanghai` |
| 11 | 浏览器播放视频有画面无声音（标签页小喇叭亮） | `pulseaudio` 的 `--exit-idle-time=600` 导致 10 分钟空闲后自动退出，或 TCP 模块缺 `auth-anonymous=1` | 改为 `--exit-idle-time=-1` 永不超时退出并显式加 `auth-anonymous=1` |
| 12 | 容器内启动的 `x11vnc` / `xrdp` 退出 SSH 后瞬间消失 | `proot-distro login` 的 `--kill-on-exit` 会清理子进程 | 在 Termux 宿主侧通过 `setsid nohup proot-distro login ... -- exec` 独立拉起，并 `--bind` X11 套接字 |
| 13 | 横竖屏切换后 RDP 报 `VNC error - problem connecting` | 分辨率/屏幕方向变化触发 `x11vnc` `MIT-SHM (X_ShmGetImage) BadMatch` 崩溃 | `x11vnc` 加 `-noshm -xrandr resize`，并以 `LANG=zh_CN.UTF-8 LC_ALL=zh_CN.UTF-8` 启动（详见 05 篇 1.1 节） |
| 14 | Windows `adb forward tcp:3389 tcp:3389` 失败（10013） | Windows 本机远程桌面服务已占用 `3389` 端口 | 改为转发本机高位端口 `adb forward tcp:13389 tcp:3389`，`mstsc` 连接 `127.0.0.1:13389` |
| 15 | Android 14 / HyperOS 下容器进程偶发被系统 `Signal 9` 强杀 | Android 12–14 幽灵进程杀手默认限制 `max_phantom_processes=32` | 通过 ADB 执行 `device_config put activity_manager max_phantom_processes 2147483647` 与 `settings put global settings_enable_monitor_phantom_procs false` |
| 16 | WPS Office 365 登录报「页面加载失败 错误码：-1002」，且点击蓝色「+ 新建」一直转圈 | WPS 365 ARM64 在 `addons/cef/` 中自带旧版 `libm.so.6`，在 Debian 13 (glibc 2.41) 下触发 GLIBC 符号缺失导致 `libcef.so` 无法加载 | 执行 `sudo mv /opt/kingsoft/wps-office/office6/addons/cef/libm.so.6 /opt/kingsoft/wps-office/office6/addons/cef/libm.so.6.bak` 改用系统 glibc；另设 `AppComponentMode=prome_independ` 并用顶部标签栏 `+` / `Ctrl+N` 秒建空白文档 |
| 17 | RDP 连接后从 Windows 复制中文粘贴到 KDE 全部丢失/乱码 | ① `xrdp (libvnc.so) → x11vnc` 走老版 RFB 3.8 Latin-1 剪贴板协议，天然过滤中文；② 容器内常驻 `xclip` 会被 `proot --kill-on-exit` 杀死 | 放弃 VNC 剪贴板通道：Windows 端 `watch_clipboard.py` 每 1 秒监听 + 容器内 `set-kde-clipboard` 经 DBus 写入常驻 KDE Klipper，UTF-8 中文无损（详见 05 篇第 4 节） |
| 18 | Antigravity 2.0 新建项目后文件树一直为空不刷新 | `inotify` 在 `proot` 下不可用，文件变更监听失效 | 重启一次 Antigravity 即恢复正常；养成建库后重启的习惯 |
| 19 | `Termux:Widget` 桌面小部件不显示脚本 | ① `Termux:Widget` 与 Termux 主程序非同一 F-Droid 签名；② 未授予「后台弹窗」与「悬浮窗」权限 | 从同一渠道（F-Droid）安装同签名版本，并在系统设置中开启后台弹窗 + 悬浮窗双权限；HyperOS 上还需 `--uid` + 包级双层 `appops` 授权（见 #26） |
| 20 | `mstsc` 连接后弹窗 `Connection Log`：`VNC tcp connected` → `VNC security level is 2` → `VNC password failed` → `Error connecting to user session` | `/tmp/x11vnc.log` 报 `Couldn't read password file: /home/paduser/.vnc/passwd`：要么密码文件未生成，要么在 Termux 宿主侧执行 `x11vnc -storepasswd ~/.vnc/passwd` 时 `~` 被外层 Termux Shell 提前展开为 `/data/data/com.termux/files/home/.vnc/passwd`，容器内依旧为空 | 用容器内绝对路径重新生成密码：`proot-distro login debian --user paduser -- x11vnc -storepasswd /home/paduser/.vnc/passwd`（密码仅前 8 位有效，建议 6~8 位），`ls -la /home/paduser/.vnc/passwd` 确认约 8 字节后无需重启 `xrdp`，直接 `mstsc` 重连即秒进桌面（详见 05 篇第 5 节） |
| 21 | 启动 `rofi` 弹窗报 `The option: configuration { theme: "Arc-Dark"; } is deprecated` | Debian 13 自带的 `rofi 1.7.5` 已废弃在 `configuration { ... }` 块内写 `theme:` 的旧语法 | 将 `@theme "Arc-Dark"` 移至 `configuration { ... }` 块之外（`scripts/debian/setup-taskview.sh` 已修正） |
| 22 | vivo Y500（V2506A）点击「任务视图」后任务栏图标**空转圈无反应**，虚拟桌面未创建 | ① Plasma 6 的 KWin DBus 已移除无参 `slotAddDesktop()`，新建虚拟桌面必须调用 `createDesktop(uint position, QString name)` 双参数签名；② 自定义 `.desktop` 入口缺 `StartupNotify=false`，启动器一直等 Startup Notification 就绪信号 | `qdbus6 org.kde.KWin /KWin org.kde.KWin.createDesktop <position> "<name>"` 双参数调用，并在「任务视图」`.desktop` 中写入 `StartupNotify=false`（`scripts/debian/setup-taskview.sh` 已修正，03 篇第 6 节同步） |
| 23 | 容器内 `apt install papirus-icon-theme` 卡在安装阶段耗时极长，疑似挂死想中断重装 | `papirus-icon-theme` 的 `postinst` 会对 3 套图标主题（Papirus / Papirus-Dark / Papirus-Light，各含数万文件）各执行两轮 `gtk-update-icon-cache`，在 `proot` I/O 转发下天然慢 | **属正常现象，勿误杀进程**：耐心等待安装完成即可；确需提速可改装轻量主题，但 Plasma 默认 Papirus-Dark 观感最佳 |
| 24 | 通过 `Termux:Widget` 关闭并重启桌面后，`Termux-X11` 长时间黑屏只显示空 X11 的 `❌` 光标；`$TMPDIR/kde-session.log` 报 `$DISPLAY is not set or cannot connect to the X server.` | `Termux:Widget` 启动子进程时不会自动导出 `TMPDIR`，导致 `termux-x11 :0` 未在 `$PREFIX/tmp/.X11-unix/X0` 建套接字，容器内 `--shared-tmp` 找不到 `X0` 套接字 | `scripts/termux/start-linux.sh`（及 `start-rdp.sh`）开头强制 `export PREFIX="${PREFIX:-/data/data/com.termux/files/usr}"`、`export TMPDIR="${TMPDIR:-$PREFIX/tmp}"`、`mkdir -p "$TMPDIR"`，清理旧 `.X0-lock`/`.X11-unix/X0`/`.virgl_test`，并循环等待 `$TMPDIR/.X11-unix/X0` 套接字真实就绪后再拉起 `startplasma-x11` |
| 25 | 重启桌面再点「开启RDP远程」后，`mstsc` 能弹出 `xrdp` 登录框，输入正确密码点 OK 却一直卡死进不去；`$TMPDIR/x11vnc.log` 报 `ListenOnTCPPort: Address already in use` | 旧 `x11vnc` 在 proot 下失去旧 `:0` 后僵死且忽略默认 `SIGTERM`，持续霸占 `5900` 端口；新 `x11vnc` 绑定失败秒退，`xrdp` 连上了已僵死的旧实例 | `scripts/termux/start-rdp.sh` 与 `scripts/termux/stop-rdp.sh` 均改为先 `pkill -f`（`SIGTERM`）等 `0.5s`，再补 `pkill -9 -f`（`SIGKILL`）兜底强清僵死进程，确保 `5900`/`3389` 端口彻底释放 |
| 26 | HyperOS（小米平板 5 Pro 实机复现）上已执行 `appops set <pkg> SYSTEM_ALERT_WINDOW allow`，点击 `Termux:Widget` 仍报 `Display over other apps`，过段时间授权又被重置回 `ignore` | HyperOS 对悬浮窗权限采用「uid 级 + 包级」双层控制，仅写包级 `appops` 会被系统重置为 `ignore` | ADB 一键授权对 `com.termux`、`com.termux.x11`、`com.termux.widget` 同时写入 `--uid` 与包级双层 `allow`：`appops set --uid $p SYSTEM_ALERT_WINDOW allow; appops set $p SYSTEM_ALERT_WINDOW allow`；并补图形入口「设置 → 应用设置 → 应用管理 → Termux → 权限管理 → 开启『显示悬浮窗』与『后台弹出界面』」 |
| 27 | `Termux:Widget` 冷启动桌面后黑屏只剩 `❌` 光标，或运行中途桌面软件全部打不开、`set-kde-clipboard` 报 `dbus socket FileNotFound`；X0 套接字明明存在，`kde-session.log` 仍报 `$DISPLAY is not set or cannot connect to the X server.` | **实锤底层原因：Termux 冷启动（点 `Termux:Widget` 或滑掉 Termux 主 App 后重新拉起）会异步清空 `$PREFIX/tmp`**，把正在运行或刚创建的 `.X11-unix/X0`、`.virgl_test`、`dbus-*` 套接字全部删除（`/proc/<pid>/fd/1` 显示 `(deleted)`），导致 `startplasma-x11` 黑屏只剩 `❌` 光标，或运行中途 DBus 套接字失效；此前发现的「冷启动 `termux-x11`（ART 进程）较慢、X0 刚出现时 `listen()` 未必就绪」只是叠加因素 | **架构级彻底根治**：`scripts/termux/start-linux.sh`、`scripts/termux/start-rdp.sh` 与 `scripts/windows/watch_clipboard.py` 统一改用独立运行时目录 **`$HOME/.kde-tmp`**（`export TMPDIR="$HOME/.kde-tmp"` + `virgl_test_server_android --socket-path "$TMPDIR/.virgl_test"` + 容器 `--bind "$HOME/.kde-tmp:/tmp"` 替代 `--shared-tmp`），物理脱离 `$PREFIX/tmp` 清空范围；实机压测刻意 `rm -rf $PREFIX/tmp/*` 后，桌面、X11、VirGL、RDP、剪贴板 **100% 不受影响**（原有的 X0 轮询等待 + `sleep 1` 兜底继续保留） |
| 28 | 容器内执行 `x11vnc -storepasswd /home/paduser/.vnc/passwd` 后仍报 `VNC password failed`，且密码文件根本不存在 | `x11vnc -storepasswd` **不会自动创建目录**，容器内若不存在 `/home/paduser/.vnc`，密码文件写入静默失败 | 先 `mkdir -p /home/paduser/.vnc && chmod 700 /home/paduser/.vnc`，再以容器绝对路径写入 6～8 位密码并重启 `bash ~/start-rdp.sh` |
| 29 | USB 线闪断、拔插或设备重启后，`mstsc` 突然连不上 `127.0.0.1:13389`，手动重开 RDP 也不行 | USB 闪断/重连使 ADB `transport_id` 变更并清空 Windows 侧 `adb forward tcp:13389 tcp:3389` / `8022`，端口转发不会自动恢复 | `scripts/windows/watch_clipboard.py` 已内置 ADB `transport_id` 低频跟踪与端口转发自动自愈——拉起 `mstsc` 前自动检测在线设备并补齐 `8022→8022`、`13389→3389`；运行期间检测到 `transport_id` 变更或 SSH 失败时自动重建转发并重试同步；新增参数 `--serial`、`--ssh-port`、`--adb-check-interval`、`--no-adb-forward`（纯 Wi-Fi 直连可跳过） |
| 30 | 执行 `proot-distro remove debian` 报 `container 'debian' is busy`，反复重试仍删不掉；Termux `ps -ef` 里却看不到任何明显的 `proot` 进程 | `proot` 运行容器内进程时会伪装 `argv[0]`（在 Termux `ps -ef` 中显示为 `startplasma-x11` 等，而非 `proot`），常规 `pkill proot` 无法命中，残留的孤儿进程让 proot-distro 判定容器 busy | 查 `ps -ef` 找出 `startplasma-x11` 等残留进程并 `kill -9 <pid>` 清理孤儿进程，再执行 `proot-distro remove debian`；最后确认 `proot-distro list` 输出 `No containers are installed` |
| 31 | Antigravity 2.0 ARM64 `.tar.gz`（`v2.42+`）按旧文档解压后找不到二进制，且 `.desktop` 图标回退为黑框终端图标 | ① 新版解压目录为 `/opt/Antigravity-arm64/`、主二进制为 `antigravity-app`（不再是 `/opt/Antigravity/antigravity`）；② 官方 `icon.png` 打包在 `resources/app.asar` 内部，磁盘上无独立图标文件 | 启动包装与 `.desktop` 统一改指向 `/opt/Antigravity-arm64/antigravity-app`；按 04 篇第 4 节用纯 Python 3 从 `app.asar` 提取 `/icon.png` 至 `/usr/local/share/icons/antigravity.png`，写好含 `Icon=` 与 `StartupNotify=false` 的 `.desktop` 后 `kbuildsycoca6` 刷新菜单缓存即恢复原生图标 |

---

## 五、容器网络模型与代理方案

### 1. 网络模型

免 Root `proot` 并非 Docker / 桥接网络，而是**直接共享 Android 物理机网络栈**：没有独立 Network Namespace，也没有 `/dev/net/tun` 权限。因此**不能在容器内部开启 Clash TUN 模式**——TUN 需要内核层创建虚拟网卡，`proot` 容器没有这个能力。容器内一切流量出口本质上就是 Android 物理机的网络栈本身。

### 2. 核心原则：直接使用 Android 物理机本机代理（首选且唯一推荐方案）

在 Android 物理机上直接开启代理软件的 **VPN / TUN 模式**（Clash / FlClash / v2rayNG 均支持），并确认以下两点：

- **Termux 不在分应用绕过（分应用代理/排除列表）中**——否则 Termux 与其内 `proot` 容器流量会绕过 VPN 直连，表现为「手机浏览器能上 Google、容器内全部失败」；
- **关闭 Android Wi-Fi 的手动代理设置**——系统级手动代理只作用于 Android 框架层 App，既不走 TUN，也不向 Termux/`proot` 注入任何代理环境变量，留着只会制造「部分通、部分不通」的排障噪声。

配置到位后，**容器内所有应用（Chromium、Antigravity、终端 curl/apt/git 等）无需任何配置，自动真全局透明走代理**，与 Android 本机 App 的网络行为完全一致。

**强烈不建议在 `.sh` 启动脚本或容器配置文件中写死局域网代理 IP 与端口**：

- 局域网 IP（DHCP 重分配）、代理软件端口（换工具/换端口）一旦变动，所有脚本全部失效，且散落在多处配置中排查繁琐；
- 代理逻辑应收敛在 Android 物理机一层，容器保持零代理配置，才是免维护的正解。

仅在**首次拉取 Docker Hub 镜像**等一次性、物理机代理无法覆盖的场景下，临时用 `adb reverse` 借用电脑代理：

```bash
# 一次性借用电脑代理端口（仅安装期使用）
adb reverse tcp:7897 tcp:7897
# ……执行 proot-distro install debian ……
# 完成后立即移除，不留残留配置
adb reverse --remove
```

### 3. 默认浏览器联动

需要**三处同时配置**，避免 Antigravity / 命令行弹出 OAuth 登录页时崩溃或绕过代理：

- **`kdeglobals`**：设 KDE 图形层默认浏览器；
- **`xdg-settings` / `xdg-mime`**：设 XDG 层默认浏览器；
- **`update-alternatives`**：将 `x-www-browser` 指向 `/usr/local/bin/chromium-proot`（内部自带 `--no-sandbox`）。

三者统一指向同一个带沙箱豁免的启动器后，任何应用调用系统默认浏览器都会自动带上正确的启动参数。
