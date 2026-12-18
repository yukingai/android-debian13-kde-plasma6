# 3. 构建 KDE Plasma 6 桌面

> **简体中文** · [English](en/03-kde-plasma.md)

本页默认 Android GPU 可用（免 Root VirGL 直通，先经 02 篇 `eglinfo -B` 验证），直接在 Debian 13（`trixie`）容器中构建 **KDE Plasma 6** 现代桌面环境，并一次性处理 `proot` 下的两项核心稳定性问题（KWin GLX 合成崩溃与锁屏 PAM 死循环）。

## 为什么直接选择 KDE Plasma 6

| 桌面环境 | 在 Debian 13 + proot + X11 下的表现 | 结论 |
| :--- | :--- | :--- |
| **KDE Plasma 6（X11）** | 现代毛玻璃底栏、应用网格/启动台、统一的系统设置与触控友好布局，支持 `startplasma-x11` | **推荐（本指南默认）** |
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

![KDE Plasma 6 中文桌面与开始菜单](../assets/images/kde-menu.png)

![Konsole htop 与 VirGL/xrdp 进程状态](../assets/images/htop-virgl.png)
- **彻底关机释放内存**：在 Termux 中执行 `~/stop-linux.sh`（不要在容器内执行 `shutdown`/`poweroff`，`proot` 下无 `systemd`）。
- **首次打开浏览器弹出「KDE 密码库服务（KWallet）」**：选择 **「传统方式，blowfish 加密文件」** → 下一步 → **密码框全部留空** → 完成，以后不再弹窗。
- **切换全屏启动台**：右键点击左下角应用启动器 → **显示替代部件** → 选择 **应用程序面板（Application Dashboard）**。

## 5. 中文输入法：Fcitx5 + 智能拼音

容器内一键部署仓库脚本 [`scripts/debian/setup-fcitx5.sh`](../scripts/debian/setup-fcitx5.sh)（安装 `fcitx5` + `fcitx5-chinese-addons` 智能拼音，并写入开机自启）。也可手动执行：

```bash
sudo apt install -y fcitx5 fcitx5-chinese-addons fcitx5-config-qt
```

输入法环境变量由 Termux 侧 [`scripts/termux/start-linux.sh`](../scripts/termux/start-linux.sh) 统一注入到容器进程，无需在 KDE 内逐应用配置：

| 环境变量 | 值 | 作用 |
| :--- | :--- | :--- |
| `GTK_IM_MODULE` | `fcitx` | GTK 应用（Chromium 等）走 Fcitx5 输入 |
| `QT_IM_MODULE` | `fcitx` | Qt 应用（KDE 全家桶、Konsole）走 Fcitx5 输入 |
| `XMODIFIERS` | `@im=fcitx` | X11 层通用回退 |

双场景实测：

| 场景 | 输入方式 |
| :--- | :--- |
| RDP 远程（Windows `mstsc` + 物理键盘） | `Ctrl+Space` 中英文切换，候选词键盘数字选词 |
| 手机 Termux-X11 纯触控 | 点击 Fcitx5 托盘图标切换，**候选词可直接触控点选** |

> [!NOTE]
> 若个别应用（如 Electron 系）候选框不跟随光标，属 `XIM` 回退正常现象，不影响输入内容。

## 6. 类 Win11 任务视图与多虚拟桌面

在 `KWIN_COMPOSE=N`（禁 GLX 合成）的稳定性前提下，KWin 自带的桌面特效不可用，改用轻量组件实现类 Win11 任务视图体验。容器内一键部署仓库脚本 [`scripts/debian/setup-taskview.sh`](../scripts/debian/setup-taskview.sh)，包含三件套：

| 组件 | 作用 |
| :--- | :--- |
| **`rofi`**（暗黑主题窗口总览） | 快捷键呼出全窗口缩略图总览（替代 KWin 原生「呈现窗口」特效），选中即跳转 |
| **`qdbus6`** 一键新建虚拟桌面 | 一条命令动态新建/切换虚拟桌面，无需进系统设置逐个添加 |
| **KDE 任务栏分页器（Pager）** | 在底部面板添加 Pager 部件，多虚拟桌面像 Win11 任务视图一样横向分页点击切换 |

核心用法：

```bash
# qdbus6 一键新建虚拟桌面（Plasma 6 必须使用双参数 createDesktop，单行命令）
qdbus6 org.kde.KWin /KWin org.kde.KWin.createDesktop 0 "新桌面"

# rofi 呼出窗口总览（建议绑定到全局快捷键，如 Meta+W）
rofi -show window -theme dark
```

> [!IMPORTANT]
> **Plasma 6 `createDesktop` 双参数签名（vivo Y500（V2506A）实测修复）**：Plasma 6 的 KWin DBus 已移除无参 `slotAddDesktop()`，新建虚拟桌面必须调用 `createDesktop(uint position, QString name)` 双参数签名（如 `createDesktop 0 "新桌面"`），单参或无参调用会静默失败。同时「任务视图」等自定义 `.desktop` 入口必须写 `StartupNotify=false`，否则点击后启动器认为程序尚未就绪，任务栏图标**空转圈无反应**。两项均已修入 [`scripts/debian/setup-taskview.sh`](../scripts/debian/setup-taskview.sh)，根因详见 06 篇坑 #22。

### 1. 「任务视图」入口与固定到任务栏

`scripts/debian/setup-taskview.sh` 注册的 `任务视图` 入口位于 KDE 开始菜单的 **「系统（System）」分类**下，图标已统一为双重叠窗口 `Icon=window-duplicate`（替代原先不直观的 `view-close`）。

固定到任务栏的方式：点击左下角开始菜单 → 搜索 `任务视图`（或进入「系统」分类）→ 右键选择 **「固定到任务管理器（Pin to Task Manager）」**。

### 2. Debian 13 `rofi 1.7.5` 主题语法变更

Debian 13 自带的 `rofi 1.7.5` 已废弃 `configuration { theme: "Arc-Dark"; }` 写法，启动会弹窗报错 `The option: configuration { theme: "Arc-Dark"; } is deprecated`。必须将 `@theme "Arc-Dark"` 移至 `configuration { ... }` 块之外（`scripts/debian/setup-taskview.sh` 已同步修正）。

> [!TIP]
> 多虚拟桌面配合 RDP 远程办公尤其好用：桌面 1 放浏览器查资料、桌面 2 放 WPS 365 写文档，任务栏 Pager 一键横向切换，交互习惯与 Win11 完全一致。

下一步：[04. 生产力软件、Windows 字体与存储互通](./04-apps-and-fonts.md)
