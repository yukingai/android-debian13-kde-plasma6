# 3. 构建 KDE Plasma 6 桌面

本页跳过 Xfce 等老旧桌面，直接在 Debian 13（`trixie`）容器中构建 **KDE Plasma 6** 现代桌面环境，并一次性处理 `proot` 下的两项核心稳定性问题（KWin GLX 合成崩溃与锁屏 PAM 死循环）。

## 为什么直接选择 KDE Plasma 6

| 桌面环境 | 在 Debian 13 + proot + X11 下的表现 | 结论 |
| :--- | :--- | :--- |
| **KDE Plasma 6（X11）** | 现代毛玻璃底栏、应用网格/启动台、统一的系统设置与触控友好布局，支持 `startplasma-x11` | **推荐（本指南默认）** |
| Xfce 4 | 稳定轻巧，但原生界面偏旧（类 Win7 菜单），魔改 Dock/启动台维护成本高 | 仅作极低内存设备备选 |
| GNOME 48 | 强依赖 `systemd`、`logind` 与 Wayland，无 Root `proot` 下极易黑屏报错 | 不推荐 |

## 1. 一键安装与初始化

仓库已提供经过验证的容器内初始化脚本 [`scripts/debian/setup-kde-plasma.sh`](../scripts/debian/setup-kde-plasma.sh)。也可在 Debian 13 容器中以 `root` 手动执行：

```bash
DEBIAN_FRONTEND=noninteractive apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y \
  kde-plasma-desktop kwin-x11 konsole dolphin \
  fonts-noto-cjk fonts-noto-color-emoji papirus-icon-theme
```

验证 X11 会话入口存在：

```bash
which startplasma-x11
# 期望输出：/usr/bin/startplasma-x11
```

## 2. 必须写入的 4 份 KDE 稳定性配置

在无 Root `proot` + Termux-X11 + VirGL 环境下，以下配置缺一不可（均已包含在 `setup-kde-plasma.sh` 中）：

### ① 禁用 KWin GLX 合成器（防止 `KWin 意外关闭` 黑屏）

`kwin_x11` 默认尝试在 X11 上启用 GLX `texture_from_pixmap` 合成特效，在 Termux-X11 + VirGL 转发层上会触发显卡驱动异常检测并连续崩溃退出。写入 `/home/paduser/.config/kwinrc`：

```ini
[Compositing]
Enabled=false
OpenGLIsUnsafe=true
```

### ② 彻底关闭 KDE 超时锁屏与挂起（防止 `proot` 解锁死循环）

KDE 锁屏进程 `kscreenlocker_greet` 依赖 `unix_chkpwd` 的 `setuid root` 权限校验 `/etc/shadow`。在无 Root `proot` 容器中，**即使输入正确密码也永远提示「解锁失败」**。物理平板自身已有安卓锁屏，直接关闭容器内锁屏即可：

`/home/paduser/.config/kscreenlockerrc`：

```ini
[Daemon]
Autolock=false
LockOnResume=false
LockOnStart=false
Timeout=0
```

`/home/paduser/.config/powerdevilrc`：

```ini
[AC][SuspendAndShutdown]
AutoSuspendAction=0

[Battery][SuspendAndShutdown]
AutoSuspendAction=0
```

### ③ 预设现代暗黑外观

`/home/paduser/.config/kdeglobals`：

```ini
[General]
ColorScheme=BreezeDark

[Icons]
Theme=Papirus-Dark
```

修改完成后修复属主权限：

```bash
chown -R paduser:paduser /home/paduser/.config
```

## 3. 配置 Termux 一键启动与关机脚本

将仓库中的 [`scripts/termux/start-linux.sh`](../scripts/termux/start-linux.sh) 与 [`scripts/termux/stop-linux.sh`](../scripts/termux/stop-linux.sh) 复制到 Termux 家目录并赋予执行权限：

```bash
chmod +x ~/start-linux.sh ~/stop-linux.sh
```

`~/start-linux.sh` 核心环境变量说明：

| 环境变量 | 作用 |
| :--- | :--- |
| `GALLIUM_DRIVER=virpipe` + `MESA_GL_VERSION_OVERRIDE=4.3COMPAT` | 为容器内应用提供 Adreno GPU 硬件加速 |
| `KWIN_COMPOSE=N` | 彻底禁止 KWin 在启动时尝试 GLX 合成 |
| `QT_QUICK_BACKEND=software` | 仅让 Plasma 桌面壳层走稳妥渲染，避免满屏渲染异常，同时保留应用层 VirGL GPU |
| `TZ=Asia/Shanghai` + `LANG=zh_CN.UTF-8` | 统一北京时间与全中文界面 |
| `xset s off -dpms` | 关闭 X11 屏保与 DPMS 息屏 |

> [!WARNING]
> 在 Termux 编写启动脚本时，**长命令请写成单行，不要使用 `\` 反斜杠续行符**，避免手机/电脑跨端复制粘贴带入尾随空格或 CRLF 换行符导致 `command not found`。

## 4. 启动、关闭与首次弹窗处理

- **启动桌面**：在 Termux 中执行 `~/start-linux.sh`，等待 2～3 秒切到 **Termux-X11** App 即可进入满屏 KDE Plasma 6 桌面。
- **彻底关机释放内存**：在 Termux 中执行 `~/stop-linux.sh`（不要在容器内执行 `shutdown`/`poweroff`，`proot` 下无 `systemd`）。
- **首次打开浏览器弹出「KDE 密码库服务（KWallet）」**：选择 **「传统方式，blowfish 加密文件」** → 下一步 → **密码框全部留空** → 完成，以后不再弹窗。
- **切换全屏启动台**：右键点击左下角应用启动器 → **显示替代部件** → 选择 **应用程序面板（Application Dashboard）**。

下一步：[04. 生产力软件、Windows 字体与存储互通](./04-apps-and-fonts.md)
