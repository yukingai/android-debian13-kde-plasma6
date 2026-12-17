# 6. 有效方法、可用软件与踩坑复盘

本页完整记录本次在小米平板 5 Pro（Snapdragon 870 / Adreno 650 / HyperOS 1.0）上从零构建 Debian 13 桌面容器全过程中**沉淀下来的有效方法**、**实测可用软件矩阵**，以及**走过的弯路与真实踩坑记录**，供后续复现或移植到其他 Android 设备时直接避雷。

---

## 一、实测有效的方法沉淀

| 领域 | 最终验证有效的方法 | 核心收益 |
| :--- | :--- | :--- |
| **桌面选型** | 跳过 Xfce，直接安装 **KDE Plasma 6（`startplasma-x11`）** | 原生现代暗黑 UI、应用网格启动台、统一配置中心，免去拼凑 Dock/启动器 |
| **高分屏统一缩放** | 在 **Termux-X11 App 设置**开启 `Display resolution mode = Scaled`（`150%`～`175%`） | 从宿主底层统一硬件缩放，彻底终结 GTK / Qt / Electron 缩放割裂 |
| **外接鼠标右键** | 在 Termux-X11 开启 `Capture external pointer when possible` | 鼠标右键恢复为真正的 Linux 右键菜单，不再触发 Android 返回 |
| **GPU 硬件加速** | `virglrenderer-android` + `chmod 777 "$TMPDIR/.virgl_test"` + `GALLIUM_DRIVER=virpipe` | 实测 `virgl (Adreno (TM) 650)` / OpenGL 4.3 / OpenGL ES 3.2，浏览器视频与图形流畅 |
| **KDE 稳定性双保险** | `kwinrc` 禁用 GLX 合成 + `KWIN_COMPOSE=N` + `QT_QUICK_BACKEND=software` | 彻底消灭 KWin 崩溃与黑屏，同时保留应用层 VirGL GPU 加速 |
| **锁屏与时区** | 禁用 `kscreenlockerrc` 与 `powerdevilrc` 自动锁屏 + `TZ=Asia/Shanghai` | 避免 `proot` 下 PAM 锁屏无法解锁死循环，时间与物理机同步 |
| **Office 字体** | 从 Windows `C:\Windows\Fonts\` 批量导入 30 个办公字体并 `fc-cache -fv` | 彻底消除 WPS / ONLYOFFICE 缺失宋体、黑体、Wingdings、Symbol 弹窗 |
| **文件双向互通** | `/sdcard/LinuxWorkspace` + 家目录软链接 + Dolphin `user-places.xbel` 书签 | 平板 Android 与 Debian 零复制读写同一份笔记与文档 |
| **RDP 远程桌面** | Termux 侧 `setsid nohup` 拉起 `x11vnc :5900` + `xrdp :3389`（`libvnc.so`） | 绕开 `proot` PAM 限制，保留 GPU 画面，兼容 Windows `mstsc` |

---

## 二、实测可用的 ARM64 软件清单

| 软件 | 安装方式 | 状态 | 备注 |
| :--- | :--- | :--- | :--- |
| **KDE Plasma 6.3.6** | `apt install kde-plasma-desktop kwin-x11 konsole dolphin` | ✅ 稳定 | 需禁用 KWin GLX 合成与锁屏 |
| **Chromium** | `apt install chromium chromium-l10n` | ✅ 稳定 | 需 `--no-sandbox --disable-dev-shm-usage`，B 站视频正常播放 |
| **ONLYOFFICE 10.0** | 官方 ARM64 `.deb` | ✅ 稳定 | 需 `--no-sandbox --disable-dev-shm-usage --disable-gpu-sandbox` |
| **WPS Office 365 (12.1)** | 官方 ARM64 `.deb`（浏览器下载） | ✅ 稳定 | 导入 Windows 字体后排版体验极佳 |
| **Obsidian 1.15** | 官方 GitHub `arm64.tar.gz` | ✅ 稳定 | 官方无 `arm64.deb`，需 `--no-sandbox --disable-dev-shm-usage` |
| **LibreOffice (GTK3)** | `apt install libreoffice libreoffice-gtk3 libreoffice-l10n-zh-cn` | ✅ 稳定 | 设 `SAL_USE_VCLPLUGIN=gtk3` + `notebookbar.ui` 现代选项卡 |
| **xrdp + x11vnc** | `apt install xrdp x11vnc` | ✅ 稳定 | Windows `mstsc` 通过 USB `13389` 或 Wi-Fi `3389` 直连 |

---

## 三、走过的弯路复盘

1. **先装 Xfce 再魔改 Plank + Rofi + Arc-Dark，最终全部推倒重装 KDE Plasma 6**
   - **教训**：在 5.5 GiB+ 内存且具备 VirGL GPU 加速的现代平板上，Xfce 原生界面像旧版 Win7，即便拼凑 Plank Dock、Rofi 启动台、Whisker Menu，整体触控手感与缩放一致性依然远不如原生 **KDE Plasma 6**。**新设备应直接从 KDE Plasma 6 起步。**
2. **试图为小米平板 5 Pro 用 ADB 安装官方「PC 级 WPS」APK**
   - **教训**：小米官方 PC 级 WPS（`com.xiaomi.wpslauncher`）绑定小米平板 6 系列及更新机型的澎湃 OS 底层 PC 引擎框架与白名单，小米平板 5 Pro 无可用独立 APK；直接在 Debian 13 容器内安装原生 Linux ARM64 版 WPS 365 + ONLYOFFICE 才是正解。
3. **尝试探测 WPS 公开 CDN 历史直链**
   - **教训**：金山公开 CDN 的 ARM64 历史直链（11723 / 11720 / 11664 / 9719）现已全部返回 `403/404`，需通过官方下载页或信创渠道获取 `.deb` 后离线安装。

---

## 四、踩过的 12 个真实大坑与根因修复

| # | 踩坑现象 | 根因分析 | 最终解决方案 |
| :--- | :--- | :--- | :--- |
| 1 | `proot-distro install debian` 报 `Errno 110` 超时 | 默认从 Docker Hub 拉取镜像，直连被阻断 | 通过 `adb reverse` 临时借用电脑代理端口，装完后 `adb reverse --remove` |
| 2 | Debian 13 换清华 HTTPS 源后报 `Unable to locate package` | Debian 13（`trixie`）最小化镜像默认未预装 `ca-certificates` | 先用 `http://` 清华源执行 `apt update && apt install -y ca-certificates`，再切回 HTTPS |
| 3 | 启动脚本报 `--load=...: command not found` 且直接退回 shell | 跨端复制粘贴在 `\` 续行符后引入了尾随空格或 CRLF | 所有 `.sh` 脚本的长命令统一写成**单行、零 `\` 续行符**，使用 LF 换行 |
| 4 | `virgl_test_server_android > /tmp/virgl.log` 报错 | Termux 宿主没有 `/tmp` 目录 | 统一改用 `$TMPDIR`（`/data/data/com.termux/files/usr/tmp`） |
| 5 | `glxinfo -B` 报 `X Error: BadMatch (X_GetImage)` | Termux-X11 + `virpipe` 在 GLX 路径存在 `X_GetImage` 限制 | 使用 `eglinfo -B` 验证 GPU（正确显示 `virgl (Adreno (TM) 650)`） |
| 6 | KDE 启动后黑屏 + 左上角小块壁纸 + 连续弹出 `KWin 意外关闭` | `kwin_x11` 在 VirGL 上开启 GLX 合成触发驱动不稳定检测并崩溃 | `kwinrc` 设 `Enabled=false`、`OpenGLIsUnsafe=true`，启动变量加 `KWIN_COMPOSE=N` 与 `QT_QUICK_BACKEND=software` |
| 7 | KDE 超时锁屏后输入密码永远提示「解锁失败」 | `kscreenlocker_greet` 调用 `unix_chkpwd` 需要真实 `setuid root` 读 `/etc/shadow`，`proot` 下恒失败 | `kscreenlockerrc` 彻底禁用自动锁屏（`Autolock=false`、`Timeout=0`），交由 Android 物理机锁屏 |
| 8 | ONLYOFFICE / Chromium / Obsidian 点击菜单图标无反应 | Electron / CEF 沙箱在无 Root `proot` 下缺少内核 namespace 权限，且 XFCE/KDE 优先读系统级 `.desktop` | 同步给系统级与用户级 `.desktop` 加上 `--no-sandbox --disable-dev-shm-usage`（ONLYOFFICE 额外加 `--disable-gpu-sandbox`） |
| 9 | 容器内系统时间比物理机慢 8 小时 | Debian 最小化镜像默认为 UTC 时区 | 软链 `/usr/share/zoneinfo/Asia/Shanghai` 到 `/etc/localtime` 并在启动脚本加 `TZ=Asia/Shanghai` |
| 10 | 浏览器播放 B 站有画面无声音（标签页小喇叭亮） | `pulseaudio` 的 `--exit-idle-time=600` 导致 10 分钟空闲后自动退出，或 TCP 模块缺 `auth-anonymous=1` | 改为 `--exit-idle-time=-1` 永不超时退出并显式加 `auth-anonymous=1` |
| 11 | 容器内启动的 `x11vnc` / `xrdp` 退出 SSH 后瞬间消失 | `proot-distro login` 的 `--kill-on-exit` 会清理子进程 | 在 Termux 宿主侧通过 `setsid nohup proot-distro login ... -- exec` 独立拉起，并 `--bind` X11 套接字 |
| 12 | Windows `adb forward tcp:3389 tcp:3389` 失败（10013） | Windows 本机远程桌面服务已占用 `3389` 端口 | 改为转发本机高位端口 `adb forward tcp:13389 tcp:3389`，`mstsc` 连接 `127.0.0.1:13389` |
