# 5. RDP 远程桌面（xrdp + x11vnc）

本页说明如何在免 Root `proot` 容器中部署 **RDP 远程桌面服务**，让 Windows 电脑使用系统自带的 **「远程桌面连接（`mstsc`）」** 直接接管平板正在运行的 KDE Plasma `:0` 桌面。

## 为什么采用 `xrdp + x11vnc` 组合

| 对比维度 | 传统 `xrdp + xorgxrdp` | `xrdp (libvnc.so) + x11vnc`（本指南方案） |
| :--- | :--- | :--- |
| `proot` PAM 密码校验 | 失败（无 `setuid root` 读取 `/etc/shadow`） | **完美绕开**（仅校验 `x11vnc` 独立密码文件） |
| 桌面会话 | 另起独立会话，与平板屏幕割裂 | **直接共享 `:0` 桌面**，平板与电脑画面同步 |
| GPU 硬件加速 | 丢失（纯 2D 软渲染） | **保留平板 Adreno VirGL GPU 渲染**（RDP 仅负责抓屏编码回传） |

## 1. 容器内安装与配置

在 Debian 13 容器中安装 `x11vnc` 与 `xrdp` 并设置独立连接密码：

```bash
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y x11vnc xrdp

# 为 x11vnc 设置独立连接密码（按提示交互输入，不要明文写入脚本）
mkdir -p ~/.vnc
x11vnc -storepasswd ~/.vnc/passwd
chmod 600 ~/.vnc/passwd

# 确保 xrdp 运行目录存在
sudo mkdir -p /var/run/xrdp && sudo chmod 777 /var/run/xrdp
```

备份并编辑 `/etc/xrdp/xrdp.ini`，将第一个会话节配置为直连本地 `127.0.0.1:5900`（`x11vnc` 仅监听本机回环，不对外暴露 5900 端口）：

```ini
[PadKDE]
name=Pad KDE Desktop (:0)
lib=libvnc.so
ip=127.0.0.1
port=5900
username=na
password=ask
```

确认 `[Globals]` 中 `security_layer=negotiate` 与 `crypt_level=high` 以兼容 Windows 11 `mstsc`。

## 2. 使用 Termux 启停脚本

> [!IMPORTANT]
> `proot-distro login` 默认带有 `--kill-on-exit` 语义：在容器内部使用 `-bg` 或 `&` 拉起的后台进程会随登录会话退出被一并终止。**必须由 Termux 宿主侧通过 `setsid nohup proot-distro login ... -- exec ...` 保持长驻进程存活**，并显式绑定 `--bind "$PREFIX/tmp/.X11-unix:/tmp/.X11-unix"` 让 `x11vnc` 访问到 Termux-X11 的 `:0` 套接字。

将仓库中的 [`scripts/termux/start-rdp.sh`](../scripts/termux/start-rdp.sh) 与 [`scripts/termux/stop-rdp.sh`](../scripts/termux/stop-rdp.sh) 复制到 Termux 家目录：

```bash
chmod +x ~/start-rdp.sh ~/stop-rdp.sh

# 启动远程桌面
~/start-rdp.sh

# 用完随时关闭
~/stop-rdp.sh
```

## 3. 从 Windows `mstsc` 连接

### 方式 A：USB 线直连（延迟最低，推荐）

Windows 系统自身常驻远程桌面服务可能占用本机 `3389` 端口（导致 `adb forward tcp:3389` 报错 `10013`），建议映射到本机高位端口 `13389`：

```powershell
adb forward tcp:13389 tcp:3389
Test-NetConnection 127.0.0.1 -Port 13389
```

确认 `TcpTestSucceeded : True` 后，按 `Win + R` 运行 `mstsc`：
- **计算机**：`127.0.0.1:13389`
- **会话**：默认选中 `Pad KDE Desktop (:0)`
- **密码**：输入步骤 1 中为 `x11vnc` 设置的密码

### 方式 B：同一 Wi-Fi 局域网直连（免插线）

查看 `~/start-rdp.sh` 输出的平板 Wi-Fi IP（例如 `192.168.10.187`），在 `mstsc` 中直接填写该 IP 地址连接即可。

下一步：[06. 有效方法、可用软件与踩坑复盘](./06-lessons-and-pitfalls.md)
