# 4. 生产力软件、Windows 字体与存储互通

> **简体中文** · [English](en/04-apps-and-fonts.md)

本页整理在 Debian 13 ARM64（`aarch64`）+ KDE Plasma 6 容器中**经过实测验证可用**的核心生产力软件部署方法、Windows 办公字体导入流程，以及平板 Android `/sdcard` 零复制双向文件互通方案。**Office 办公软件统一只使用 WPS Office 365 一款**，不再引入其他 Office 套件。

## 已验证可用软件总览

| 类别 | 软件 | 实测版本 / 来源 | 关键适配参数 |
| :--- | :--- | :--- | :--- |
| 桌面浏览器 | **Chromium**（默认浏览器） | Debian 13 官方源 `chromium` + `chromium-l10n` | `--no-sandbox --disable-dev-shm-usage`；三处联动注册为系统默认浏览器 |
| 国产 PC 办公套件（唯一 Office） | **WPS Office 365** | 官方 ARM64 `.deb`（`12.1.2.30327`） | `libm.so.6` 一行修复 + `prome_independ` 独立组件模式 + Windows 字体 |
| Markdown 知识库 | **Obsidian** | 官方 GitHub `arm64.tar.gz`（`1.15.1`） | `--no-sandbox --disable-dev-shm-usage`；类 Typora Live Preview 体验 |
| AI 编程 IDE | **Antigravity 2.0 App** | 官网 Linux ARM64 `.tar.gz`（实测 `v2.42.0`） | `--no-sandbox --disable-dev-shm-usage`；解压目录 `/opt/Antigravity-arm64/`；勿装旧版 `antigravity-debian` 1.x IDE |
| 影音播放 | **VLC 3.0** | Debian 13 官方源 `vlc` | 直接可用，配合 PulseAudio 出声 |
| 截图标注 | **Flameshot** | Debian 13 官方源 `flameshot` | 直接可用，KDE 环境下正常标注 |
| 系统监控 | **`htop`** | Debian 13 官方源 `htop` | 替代 `btop`（后者在 Android `/sys/devices` 报错） |
| AI 对话 | **Gemini 独立窗口** | `chromium --app=https://gemini.google.com` | PWA 模式，无地址栏，桌面入口直开 |
| 开发基础环境 | **Python 3.13 + Git** | `apt install python3-venv python3-pip git` | `/usr/bin/` 系统级安装，全用户可用 |

> [!NOTE]
> Google Chrome 官方未发布 Linux ARM64 `.deb`，故使用同源开源的 **Chromium**。Obsidian 官方从未发布 `arm64.deb`，请直接下载官方 `obsidian-*-arm64.tar.gz` 解压运行，避免 AppImage 在 `proot` 下的 FUSE 限制。

---

## 1. 安装 Chromium 浏览器

```bash
sudo apt-get update
sudo apt-get install -y chromium chromium-l10n

# 为 proot 覆写桌面启动参数（系统级 + 用户级，包装器 /usr/local/bin/chromium-proot 自带沙箱豁免）
mkdir -p ~/.local/share/applications
cp /usr/share/applications/chromium.desktop ~/.local/share/applications/chromium.desktop
sed -i 's|Exec=/usr/bin/chromium|Exec=/usr/bin/chromium --no-sandbox --disable-dev-shm-usage|g' ~/.local/share/applications/chromium.desktop
```

### 1.1 设为系统默认浏览器（三处联动）

任何应用（Antigravity OAuth、命令行工具）调用系统默认浏览器前，需**三处同时配置**：

```bash
# ① KDE 图形层：kdeglobals 指向 chromium-proot（内部自带 --no-sandbox 与代理注入）
kwriteconfig6 --file kdeglobals --group General --key BrowserApplication /usr/local/bin/chromium-proot

# ② XDG 层
xdg-settings set default-web-browser chromium.desktop
xdg-mime default chromium.desktop x-scheme-handler/http
xdg-mime default chromium.desktop x-scheme-handler/https

# ③ alternatives 层：x-www-browser 指向 chromium-proot
sudo update-alternatives --install /usr/bin/x-www-browser x-www-browser /usr/local/bin/chromium-proot 200
sudo update-alternatives --set x-www-browser /usr/local/bin/chromium-proot
```

### 1.2 Gemini 独立窗口（PWA 模式，无地址栏）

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

`--app=` 模式打开的窗口没有地址栏与标签栏，行为与原生 App 一致；从 KDE 应用网格启动即得独立 Gemini 窗口。

## 2. 安装 WPS Office 365（ARM64）

金山官方公开直链已收口至带鉴权下载页或信创商店。通过浏览器获取官方 `wps-office_*_arm64.deb` 后放入 `/tmp` 安装：

```bash
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y /tmp/wps-office_*_arm64.deb
rm -f /tmp/wps-office_*_arm64.deb
```

**避免「新建文档」一直转圈的正确配置与打开方法（关键）**：

- **`libm.so.6` 一行修复（Debian 13 必做）**：WPS 365 ARM64 自带的旧版 `libm.so.6` 在 `glibc 2.41` 上触发符号冲突，导致 `libcef.so` 加载失败（登录报 `-1002`、新建转圈）。移走即恢复：
  ```bash
  sudo mv /opt/kingsoft/wps-office/office6/addons/cef/libm.so.6 /opt/kingsoft/wps-office/office6/addons/cef/libm.so.6.bak
  ```
- **切换为独立组件模式**：将 `~/.config/Kingsoft/Office.conf` 中 `AppComponentMode=prome_fushion` 改为 `AppComponentMode=prome_independ`（并在启动包装中导出 `QTWEBENGINE_DISABLE_SANDBOX=1`），绕开整合模式拉取云端模板的转圈问题。
- **正确新建文档姿势**：从应用菜单打开 **WPS 文字 / 表格 / 演示** 后，不要点中间蓝色「+ 新建」（在线模板画廊会转圈），用**顶部标签栏右侧 `+`** 或 **`Ctrl+N`** 秒建空白文档。

![WPS 365 正常新建文档与共享工作区互通](../assets/images/wps-office.png)

## 3. 安装 Obsidian（ARM64 `tar.gz`）

从 GitHub Releases 下载最新 `obsidian-*-arm64.tar.gz` 并解压至 `/opt`：

```bash
VER="1.15.1"
wget -O /tmp/obsidian-arm64.tar.gz \
  "https://github.com/obsidianmd/obsidian-releases/releases/download/v${VER}/obsidian-${VER}-arm64.tar.gz"

sudo tar -xzf /tmp/obsidian-arm64.tar.gz -C /opt/
rm -f /tmp/obsidian-arm64.tar.gz

# 创建启动包装脚本与桌面入口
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

Obsidian 1.15 的默认实时编辑模式提供接近 Typora Live Preview 的所见即所得体验，配合 KDE 侧边栏浮窗在平板上手感极佳。

## 4. 安装 Antigravity 2.0 App（Linux ARM64）与系统级 Python/Git

### 4.1 安装 Antigravity 2.0 App

**必须从官网下载 Linux ARM64 的 `Antigravity.tar.gz`（实测 `v2.42.0`）**，解压运行。**不要误装旧版 `antigravity-debian` APT 源的 1.x 包**——那是 IDE 版而非 2.0 App，且其后端进程在 `proot` 中极易崩溃。

```bash
# 官网下载 Antigravity.tar.gz 后：
sudo tar -xzf /tmp/Antigravity.tar.gz -C /opt/
rm -f /tmp/Antigravity.tar.gz
# v2.42+ 解压后实际目录为 /opt/Antigravity-arm64/，主可执行文件为 antigravity-app
sudo ls /opt/Antigravity-arm64/

# 启动包装：proot 下必须带沙箱豁免参数
sudo tee /usr/local/bin/antigravity > /dev/null << 'EOF'
#!/usr/bin/env bash
exec /opt/Antigravity-arm64/antigravity-app --no-sandbox --disable-dev-shm-usage "$@"
EOF
sudo chmod +x /usr/local/bin/antigravity
```

**提取官方图标并创建桌面入口（v2.42+ 必做）**：官方 `icon.png` 打包在 `resources/app.asar` 内部，不提取则 `.desktop` 找不到图标，回退为黑框终端图标。

```bash
# ① 用纯 Python 3 从 app.asar 无损提取官方 48 KB /icon.png
sudo mkdir -p /usr/local/share/icons
sudo python3 -c "d=open('/opt/Antigravity-arm64/resources/app.asar','rb').read(); i=d.find(b'\x89PNG'); j=d.find(b'IEND',i)+8; open('/usr/local/share/icons/antigravity.png','wb').write(d[i:j])"
ls -la /usr/local/share/icons/antigravity.png   # 约 48 KB

# ② 创建桌面入口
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

# ③ 刷新 KDE 菜单缓存
kbuildsycoca6
```

> [!TIP]
> Antigravity 新建项目后文件树可能因 `inotify` 在 `proot` 下不刷新而显示为空，**重启一次 Antigravity 即恢复正常**。

### 4.2 系统级 Python 3.13 + Git（全用户可用）

Debian 13 自带 Python 3.13（位于 `/usr/bin/`），补齐 `venv`/`pip` 与 Git 即可：

```bash
sudo apt-get install -y git python3-venv python3-pip
```

安装后 `/usr/bin/python3`、`/usr/bin/git` 对所有用户（含 `paduser`）直接可用，无需 Termux 侧 Python。

## 5. 影音与效率小件（VLC / `htop` / Flameshot）

```bash
sudo apt-get install -y vlc htop flameshot
```

- **VLC 3.0**：影音播放直接可用，音频走 Termux PulseAudio 出手机扬声器。
- **`htop`**：**不要装 `btop`**——Android SELinux 限制导致 `btop` 无法读取 `/sys/devices`，启动即报错；`htop` 无此问题。
- **Flameshot**：截图 + 箭头/文字标注，KDE 环境下开箱即用。

## 6. 导入 Windows 办公字体（彻底消除 WPS 缺失字体弹窗）

WPS 与 Office 文档强依赖 Windows 宋体、黑体、楷体、仿宋、微软雅黑以及 Wingdings / Symbol 公式符号字体。

在已连接 USB ADB（`adb forward tcp:8022 tcp:8022`）的 Windows 电脑上，直接运行仓库提供的一键脚本 [`scripts/windows/push_winfonts.py`](../scripts/windows/push_winfonts.py)：

```bash
python scripts/windows/push_winfonts.py --host 127.0.0.1 --port 8022
```

脚本会自动从 `C:\Windows\Fonts\` 打包 30 个核心办公字体推送至容器 `/usr/local/share/fonts/winfonts/` 并重建 `fc-cache`。验证方式：

```bash
fc-list : family | grep -iE "SimSun|宋体|SimHei|黑体|Wingdings|Symbol|Times New Roman" | sort -u
```

重启 WPS 后，缺失字体弹窗完全消失。

## 7. 平板 Android `/sdcard` 零复制双向文件互通

`proot-distro` 默认已将平板内部存储挂载至容器的 `/sdcard`。运行仓库脚本 [`scripts/debian/setup-sdcard-links.sh`](../scripts/debian/setup-sdcard-links.sh)：

```bash
bash scripts/debian/setup-sdcard-links.sh paduser
```

该脚本会完成三件事：
1. 创建共享工作目录 `/sdcard/LinuxWorkspace`（Android 端文件管理器可见为 `内部存储/LinuxWorkspace`）；
2. 在 `/home/paduser/` 创建 **`平板内部存储`**、**`平板下载`**、**`共享工作区`** 三个直观的中文软链接；
3. 将 **`平板内部存储`** 与 **`共享工作区`** 写入 KDE Dolphin 左侧「常用位置」书签（`~/.local/share/user-places.xbel`）。

> [!TIP]
> 将 Obsidian 笔记库和 WPS 常用文档直接保存在 **`共享工作区`**（`/sdcard/LinuxWorkspace`），Android App 与 Linux 桌面即可零复制读写同一份文件。

下一步：[05. RDP 远程桌面（xrdp + x11vnc）](./05-remote-desktop.md)
