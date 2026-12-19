# 5. RDP 远程桌面（xrdp + x11vnc）

> **简体中文** · [English](en/05-remote-desktop.md)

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
# 注意：必须显式使用容器内绝对路径，切勿写 `~`——若从 Termux 宿主侧执行
# `proot-distro login ... -- x11vnc -storepasswd ~/.vnc/passwd`，`~` 会被外层
# Termux Shell 提前展开为 /data/data/com.termux/files/home/.vnc/passwd，容器内依旧为空
mkdir -p /home/paduser/.vnc && chmod 700 /home/paduser/.vnc
x11vnc -storepasswd /home/paduser/.vnc/passwd
chmod 600 /home/paduser/.vnc/passwd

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

### 1.1 `x11vnc` 关键参数：`-noshm -xrandr resize` + 中文 locale

Termux-X11 的 `:0` 显示会随横竖屏切换与分辨率变化而重建，`x11vnc` 默认走 `MIT-SHM` 共享内存抓屏，在 X 服务端重置瞬间必然触发 `BadMatch` 崩溃（RDP 端表现为 `VNC error - problem connecting`）。启动脚本必须满足两点：

```bash
# ① 固定 UTF-8 中文 locale，避免 X 客户端属性编码不一致引发额外 BadMatch
export LANG=zh_CN.UTF-8 LC_ALL=zh_CN.UTF-8

# ② -noshm 改走普通 XGetImage 抓屏（免疫 MIT-SHM BadMatch），-xrandr resize 跟随分辨率变化
x11vnc -display :0 -rfbport 5900 -localhost -noshm -xrandr resize \
  -rfbauth /home/paduser/.vnc/passwd -forever -shared
```

`-noshm` 抓屏路径不依赖共享内存段，横竖屏来回切换也不再崩溃；`-xrandr resize` 使 VNC 分辨率实时跟随 Termux-X11 输出尺寸，避免 RDP 画面拉伸变形。

## 2. 使用 Termux 启停脚本

> [!IMPORTANT]
> `proot-distro login` 默认带有 `--kill-on-exit` 语义：在容器内部使用 `-bg` 或 `&` 拉起的后台进程会随登录会话退出被一并终止。**必须由 Termux 宿主侧通过 `setsid nohup proot-distro login ... -- exec ...` 保持长驻进程存活**，并显式绑定 `--bind "$TMPDIR:/tmp"`（`TMPDIR=$HOME/.kde-tmp` 独立运行时目录，替代 `--shared-tmp`，彻底免疫 Termux 冷启动异步清空 `$PREFIX/tmp`）让 `x11vnc` 访问到 Termux-X11 的 `:0` 套接字。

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

> [!NOTE]
> USB 线闪断、拔插或设备重启会使 ADB `transport_id` 变更并清空上述 `adb forward` 规则，导致 `mstsc` 突然连不上 `127.0.0.1:13389`。用 `watch_clipboard.py` 拉起 RDP 即可自动自愈（检测在线设备并补齐 `8022→8022`、`13389→3389` 转发，详见第 4 节）。

### 方式 B：同一 Wi-Fi 局域网直连（免插线）

查看 `~/start-rdp.sh` 输出的平板 Wi-Fi IP（以脚本实际输出为准），在 `mstsc` 中直接填写该 IP 地址连接即可。

## 4. 解决 RDP 粘贴中文被过滤（Windows → KDE Klipper 自动同步）

### 4.1 根因

1. **RFB 3.8 剪贴板协议只认 Latin-1**：`xrdp (libvnc.so) → x11vnc` 链路走的是老版 VNC 剪贴板协商（RFB 3.8），剪贴板内容按 Latin-1 单字节编码传输，UTF-8 中文在进入 X 侧前就被过滤/截断——这是协议层的先天缺陷，无参数可救。
2. **`xclip` 常驻方案会被 `--kill-on-exit` 杀死**：常规思路是在容器内常驻 `xclip` 做剪贴板桥接，但 `proot-distro login` 的 `--kill-on-exit` 会在登录会话退出时把 `xclip` 一并清理，方案不可靠。

### 4.2 终极解法：Windows 侧轮询 + KDE Klipper DBus 写入

放弃 VNC 剪贴板通道，改为**旁路同步**：Windows 端监听本机剪贴板 → 通过 adb shell 把内容写入容器内常驻的 KDE Klipper（经 DBus），全程绕开 RFB 协议，UTF-8 中文无损。

**① 容器内**：部署 [`scripts/debian/set-kde-clipboard`](../scripts/debian/set-kde-clipboard)，通过 DBus 调用 Klipper 把 stdin 内容写入常驻剪贴板：

```bash
install -m 755 scripts/debian/set-kde-clipboard /usr/local/bin/set-kde-clipboard
# 验证：echo "中文测试" | set-kde-clipboard 后，KDE 内 Ctrl+V 应得到「中文测试」
```

**② Windows 端**：运行纯标准库脚本 [`scripts/windows/watch_clipboard.py`](../scripts/windows/watch_clipboard.py)：

```powershell
python scripts/windows/watch_clipboard.py
```

启动时弹窗提供一键操作：以 `redirectclipboard:i:0` 配置窗口化拉起 `mstsc`（阻止 RDP 自身占用/回写剪贴板，避免双向覆盖），并每 1 秒零开销监听 Windows 剪贴板变化，检测到新内容即自动经 adb 推送到容器 Klipper。全程无临时文件、零磁盘缓存垃圾，中文与 emoji 均无损同步。

脚本同时内置 **ADB 自愈**：低频跟踪设备 `transport_id`，拉起 `mstsc` 前自动检测在线设备并补齐 `adb forward tcp:8022 tcp:8022` 与 `tcp:13389 tcp:3389`；运行期间检测到 `transport_id` 变更（USB 闪断/拔插/设备重启）或 SSH 失败时自动重建转发并重试同步。可选参数：`--serial <序列号>`（多设备时指定）、`--ssh-port`（默认 `8022`）、`--adb-check-interval`（默认 `5` 秒）、`--no-adb-forward`（纯 Wi-Fi 直连可跳过 ADB 转发自愈）。

拉起容器时脚本会**自动优先挂载独立运行时目录 `$HOME/.kde-tmp:/tmp`**（向下兼容 `--shared-tmp`），并注入 `LANG=zh_CN.UTF-8 LC_ALL=zh_CN.UTF-8` 消除 Qt `Detected locale "C"` 警告；同步失败时内置 **10 秒退避**防刷屏。

## 5. 常见问题排查：`mstsc` 弹窗 `VNC password failed`

**现象**：`mstsc` 连接 `127.0.0.1:13389` 后弹出 `Connection Log` 窗口，依次显示：

```
VNC tcp connected
VNC security level is 2
VNC password failed
Error connecting to user session
```

**根因**：查看 `/tmp/x11vnc.log` 可见 `Couldn't read password file: /home/paduser/.vnc/passwd`，即 `x11vnc` 的 `-rfbauth` 密码文件不存在。常见原因有二：

1. 尚未在容器内生成 `/home/paduser/.vnc/passwd`；
2. 在 Termux 宿主侧执行 `proot-distro login debian --user paduser -- x11vnc -storepasswd ~/.vnc/passwd` 时，`~/.vnc/passwd` 被**外层 Termux Shell 提前展开**为 `/data/data/com.termux/files/home/.vnc/passwd`，容器内 `/home/paduser/.vnc/` 依然为空；
3. 容器内根本不存在 `/home/paduser/.vnc` 目录——`x11vnc -storepasswd` **不会自动创建目录**，密码文件写入静默失败。

**修复**：先建目录，再显式指定容器内绝对路径（切勿在外层使用 `~`）：

```bash
mkdir -p /home/paduser/.vnc && chmod 700 /home/paduser/.vnc
proot-distro login debian --user paduser -- x11vnc -storepasswd /home/paduser/.vnc/passwd
```

按提示输入两次访问密码（VNC 标准协议仅识别前 **8 位**，建议设 6~8 位）并确认保存，然后确认文件存在：

```bash
ls -la /home/paduser/.vnc/passwd   # 约占 8 字节
```

重新执行 `bash ~/start-rdp.sh` 后，再用 `mstsc` 连接并输入同一密码即可秒进桌面。

## 6. 为什么 RDP 无声、手机喇叭有声

**VNC（RFB）协议只传画面与输入，不传音频**：`xrdp + x11vnc` 方案下 `mstsc` 端天然无声。容器内应用的音频由 PulseAudio 经 TCP 直达 Termux 宿主的 PulseAudio，最终从**平板/手机物理扬声器**播出——这是架构使然而非故障。

若确需在电脑端听声音，用 scrcpy 旁路取 Android 音频输出：

```powershell
scrcpy --no-video --audio-source=output
```

下一步：[06. 有效方法、可用软件与踩坑复盘](./06-lessons-and-pitfalls.md)
