# 4. 生产力软件、Windows 字体与存储互通

本页整理在 Debian 13 ARM64（`aarch64`）+ KDE Plasma 6 容器中**经过实测验证可用**的核心生产力软件部署方法、Windows 办公字体导入流程，以及平板 Android `/sdcard` 零复制双向文件互通方案。

## 已验证可用软件总览

| 类别 | 软件 | 实测版本 / 来源 | 关键适配参数 |
| :--- | :--- | :--- | :--- |
| 桌面浏览器 | **Chromium** | Debian 13 官方源 `chromium` + `chromium-l10n` | `--no-sandbox --disable-dev-shm-usage` |
| 现代开源 Office | **ONLYOFFICE Desktop Editors** | 官方 ARM64 `.deb`（`10.0.0-169`） | `--no-sandbox --disable-dev-shm-usage --disable-gpu-sandbox` |
| 国产 PC 办公套件 | **WPS Office 365** | 官方 ARM64 `.deb`（`12.1.2.30327`） | 需导入 Windows 字体消除缺字弹窗 |
| Markdown 知识库 | **Obsidian** | 官方 GitHub `arm64.tar.gz`（`1.15.1`） | `--no-sandbox --disable-dev-shm-usage` |

> [!NOTE]
> Google Chrome 官方未发布 Linux ARM64 `.deb`，故使用同源开源的 **Chromium**。Obsidian 官方从未发布 `arm64.deb`，请直接下载官方 `obsidian-*-arm64.tar.gz` 解压运行，避免 AppImage 在 `proot` 下的 FUSE 限制。

---

## 1. 安装 Chromium 浏览器

```bash
sudo apt-get update
sudo apt-get install -y chromium chromium-l10n

# 为 proot 覆写桌面启动参数
mkdir -p ~/.local/share/applications
cp /usr/share/applications/chromium.desktop ~/.local/share/applications/chromium.desktop
sed -i 's|Exec=/usr/bin/chromium|Exec=/usr/bin/chromium --no-sandbox --disable-dev-shm-usage|g' ~/.local/share/applications/chromium.desktop
```

## 2. 安装 ONLYOFFICE Desktop Editors（ARM64）

ONLYOFFICE 原生以 OOXML 为内核，界面接近现代 Office 365 且免费无广告：

```bash
wget -O /tmp/onlyoffice-desktopeditors_arm64.deb \
  https://download.onlyoffice.com/install/desktop/editors/linux/onlyoffice-desktopeditors_arm64.deb

sudo DEBIAN_FRONTEND=noninteractive apt-get install -y /tmp/onlyoffice-desktopeditors_arm64.deb
rm -f /tmp/onlyoffice-desktopeditors_arm64.deb
```

**修复点击无响应（关键）**：同时更新系统级与用户级 `.desktop` 启动参数，追加 `--no-sandbox --disable-dev-shm-usage --disable-gpu-sandbox`：

```bash
sudo sed -i 's|Exec=/usr/bin/onlyoffice-desktopeditors|Exec=/usr/bin/onlyoffice-desktopeditors --no-sandbox --disable-dev-shm-usage --disable-gpu-sandbox|g' /usr/share/applications/onlyoffice-desktopeditors.desktop
cp /usr/share/applications/onlyoffice-desktopeditors.desktop ~/.local/share/applications/
sudo update-desktop-database /usr/share/applications
```

## 3. 安装 WPS Office 365（ARM64）

金山官方公开直链已收口至带鉴权下载页或信创商店。通过浏览器获取官方 `wps-office_*_arm64.deb` 后放入 `/tmp` 安装：

```bash
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y /tmp/wps-office_*_arm64.deb
rm -f /tmp/wps-office_*_arm64.deb
```

## 4. 安装 Obsidian（ARM64 `tar.gz`）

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

---

## 5. 导入 Windows 办公字体（彻底消除 WPS 缺失字体弹窗）

WPS 与 Office 文档强依赖 Windows 宋体、黑体、楷体、仿宋、微软雅黑以及 Wingdings / Symbol 公式符号字体。

在已连接 USB ADB（`adb forward tcp:8022 tcp:8022`）的 Windows 电脑上，直接运行仓库提供的一键脚本 [`scripts/windows/push-winfonts.ps1`](../scripts/windows/push-winfonts.ps1)：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\windows\push-winfonts.ps1 -HostAddr 127.0.0.1 -Port 8022
```

脚本会自动从 `C:\Windows\Fonts\` 打包 30 个核心办公字体推送至容器 `/usr/local/share/fonts/winfonts/` 并重建 `fc-cache`。验证方式：

```bash
fc-list : family | grep -iE "SimSun|宋体|SimHei|黑体|Wingdings|Symbol|Times New Roman" | sort -u
```

重启 WPS 后，缺失字体弹窗完全消失。

---

## 6. 平板 Android `/sdcard` 零复制双向文件互通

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
