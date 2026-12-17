# 02 - 搭建 Debian 容器与 XFCE4 桌面环境

> 上一篇（`01-前置准备与软件安装.md`）我们已经装好了 Termux、Termux-X11，完成了换源，并用 ADB 解除了安卓的"幽灵进程限制"。本篇接着来，**从零开始装出一条完整命令就能点亮的 Linux 桌面**。
>
> 设备背景：红米 Pad Pro（骁龙 7s Gen 2 / Adreno 710，HyperOS），全程**免 Root、免解锁**，采用 Termux + proot-distro + Termux-X11 方案。

---

## 本篇目标与预计耗时

完成本篇后，你将得到：

1. 一个运行在 Termux 容器里的 **Debian 12（ARM64）** 系统；
2. 一套轻量完整的 **XFCE4** 桌面环境；
3. **中文界面 + 中文字体**显示正常（无方块乱码）；
4. **声音转发**到安卓侧（视频、音乐有声音）；
5. 在 Termux 里敲一条 `~/start-linux.sh`，Termux-X11 里出现完整 Linux 桌面。

**预计耗时：40～60 分钟**（其中大部分时间在等 `apt` 下载安装，不需要一直盯着）。请保持平板电量充足或插上电源、Wi-Fi 稳定。

---

## 第一步：在 Termux 侧安装容器与图形支持工具

**【Termux 中执行】** 以下命令全部在 Termux 里敲，**不要**进入 Debian 后再敲。

先打开 Termux App（黑底白字的终端窗口），依次执行：

```bash
pkg install -y x11-repo
```

```bash
pkg install -y termux-x11-nightly pulseaudio proot-distro
```

### 这三个（组）包是干什么的？

| 包名 | 作用 | 一句话理解 |
| --- | --- | --- |
| `x11-repo` | 添加 Termux 的 X11 软件源 | 相当于给应用商店"开通一个新分区"，后面两个包都来自这里 |
| `termux-x11-nightly` | **X11 图形显示桥**：在安卓侧提供一个 X Server | Linux 程序画的窗口，由它"转播"到平板屏幕上 |
| `pulseaudio` | **音频转发**：把 Linux 里的声音送到安卓喇叭 | 在 Debian 里放视频，声音从平板扬声器出来全靠它 |
| `proot-distro` | **Linux 容器管理器**：一键下载/进入 Debian、Ubuntu 等发行版 | 相当于"一键装系统"的安装器 |

安装完成后可以用下面命令确认装好了：

```bash
proot-distro list
```

能看到 `debian` 处于 "Not installed"（未安装）状态即可，说明管理器就绪。

---

## 第二步：安装并初始化 Debian 容器

### 2.1 下载安装 Debian

**【Termux 中执行】**

```bash
proot-distro install debian
```

> **为什么推荐 Debian 而不是 Ubuntu / Kali？**
> - **轻量**：基础镜像小，XFCE4 下占用低，适合骁龙 7s Gen 2 这种中端 SoC；
> - **稳定**：软件包经过充分测试，日常办公不容易踩坑；
> - **ARM64 软件源全**：Debian 官方对 aarch64 支持非常完善，VS Code、LibreOffice 等都有现成 ARM64 包。
>
> 下载约几百 MB，视网速 5～15 分钟，最后会显示 `Installation finished`。

### 2.2 进入容器，认清提示符

**【Termux 中执行】**

```bash
proot-distro login debian
```

进入后提示符会变化，新手务必学会分辨：

| 你在哪里 | 提示符大概长这样 | 该执行的命令 |
| --- | --- | --- |
| **Termux（安卓侧）** | `~ $` | 第一步、第四步的命令 |
| **Debian 容器内** | `root@localhost:~#`（**井号 `#` 结尾**） | 第二步 2.3、第三步的全部命令 |

记忆口诀：**看到 `#` 就是在 Debian 的 root 里；看到 `$` 就是在 Termux 里**。命令敲错地方不会立刻坏，但一定不生效，白折腾。

**【Debian 容器内执行】** 先随手验证一下：

```bash
cat /etc/os-release
uname -m
```

输出 `Debian GNU/Linux 12` 和 `aarch64` 就对了。退出容器回到 Termux 的命令是：

```bash
exit
```

### 2.3 更换国内软件源

Debian 12（bookworm）或更新版本（如 Debian 13 trixie）使用新格式 `/etc/apt/sources.list.d/debian.sources`。下面命令会自动读取你当前容器的版本代号（`VERSION_CODENAME`）并替换成清华源，避免写错代号（**【Debian 容器内执行】**）：

```bash
CODENAME=$(. /etc/os-release && echo "$VERSION_CODENAME")
mv /etc/apt/sources.list.d/debian.sources /etc/apt/sources.list.d/debian.sources.bak 2>/dev/null; \
cat > /etc/apt/sources.list << EOF
deb https://mirrors.tuna.tsinghua.edu.cn/debian/ ${CODENAME} main contrib non-free non-free-firmware
deb https://mirrors.tuna.tsinghua.edu.cn/debian/ ${CODENAME}-updates main contrib non-free non-free-firmware
deb https://mirrors.tuna.tsinghua.edu.cn/debian-security ${CODENAME}-security main contrib non-free non-free-firmware
EOF
```

> 如果你习惯中科大源，把域名换成 `https://mirrors.ustc.edu.cn/debian/` 即可（security 一段换成 `https://mirrors.ustc.edu.cn/debian-security bookworm-security ...`）。

更新并升级系统（**【Debian 容器内执行】**，耗时较长，耐心等）：

```bash
apt update && apt upgrade -y
```

---

## 第三步：安装 XFCE4 桌面与中文环境

以下命令全部 **【Debian 容器内执行】**（先 `proot-distro login debian` 进来，确认提示符是 `#`）。

### 3.1 安装 XFCE4 桌面（精简安装）

```bash
apt install -y xfce4 xfce4-terminal dbus-x11 sudo nano curl wget
```

> **注意：不要装 `xfce4` 的全套重量的 metapackage（如 `xfce4-goodies`、`task-xfce-desktop`）**，它们会拖进几十上百 MB 的多余插件，在这个中端平板上白白增加启动时间和卡顿。上面这套已经够用：桌面本体 + 终端 + D-Bus 会话支持 + 常用编辑/下载工具。
> Adreno 710 对开源 Turnip 驱动适配一般，本教程默认走轻量路线，日常文档办公、写代码足够流畅；遇到 3D 加速异常就用 CPU 软渲染即可。

### 3.2 安装中文字体与语言包

```bash
apt install -y fonts-noto-cjk locales
```

- `fonts-noto-cjk`：思源黑体/宋体，装完中文界面就不会出现"口口口"方块；
- `locales`：系统的语言/编码配置工具。

### 3.3 生成并启用 zh_CN.UTF-8

**方法一（推荐，非交互一条命令搞定）：**

```bash
sed -i 's/^# *zh_CN.UTF-8 UTF-8/zh_CN.UTF-8 UTF-8/' /etc/locale.gen && locale-gen
```

然后设为默认语言：

```bash
cat > /etc/default/locale << 'EOF'
LANG=zh_CN.UTF-8
LC_ALL=zh_CN.UTF-8
EOF
```

**方法二（交互式，如果方法一失败再用）：**

```bash
dpkg-reconfigure locales
```

在列表里用方向键找到 `zh_CN.UTF-8 UTF-8`，按 **空格键** 选中（前面出现 `[*]`），Tab 键跳到 OK 回车，下一屏选择 `zh_CN.UTF-8` 作为默认语言即可。

**验证**（重新登录容器后执行）：

```bash
locale
```

看到 `LANG=zh_CN.UTF-8` 即成功。

### 3.4 创建普通用户（非常重要！）

一直用 `root` 跑桌面会出大问题：**VS Code 直接拒绝以 root 启动，Chrome/Firefox 等浏览器也会报 sandbox 错误**，而且误操作一句话就能删光系统。所以我们要创建一个普通用户 `paduser`，桌面日常用它登录。

```bash
useradd -m -G sudo -s /bin/bash paduser
passwd paduser
```

- `useradd -m`：创建用户并建立家目录 `/home/paduser`；
- `-G sudo`：把用户加入 `sudo` 组，以后可以用 `sudo` 临时提权；
- `-s /bin/bash`：指定 shell；
- `passwd paduser`：会给 `paduser` 设置密码，**输入时屏幕不显示任何字符，正常输完回车即可**（输两遍）。

验证 sudo 可用（会要求输入刚才设的 paduser 密码）：

```bash
su - paduser -c "sudo whoami"
```

输出 `root` 说明配置成功。然后 `exit` 退出容器，回到 Termux（提示符变回 `~ $`）。

---

## 第四步：编写一键启动脚本（在 Termux 侧）

以下操作全部 **【Termux 中执行】**。

把下面**整块内容**复制粘贴进 Termux（一整块一起粘贴，回车），它会自动创建启动脚本：

```bash
cat << 'EOF' > ~/start-linux.sh
#!/data/data/com.termux/files/usr/bin/bash

# ============ 红米 Pad Pro 一键启动 Debian + XFCE4 桌面 ============

# 1) 清理上次可能残留的旧进程（避免重复启动导致黑屏/报错）
pkill -f "termux-x11 :0" 2>/dev/null
pkill -f "pulseaudio" 2>/dev/null
sleep 1

# 2) 启动 PulseAudio：只监听本机 TCP 127.0.0.1:4713，供容器内转发声音
pulseaudio --start \
  --load="module-native-protocol-tcp auth-ip-acl=127.0.0.1 port=4713" \
  --exit-idle-time=600

# 3) 后台启动 X Server（:0 显示器）
termux-x11 :0 >/dev/null 2>&1 &
sleep 2

# 4) 拉起 Termux-X11 App 窗口
am start --user 0 -n com.termux.x11/com.termux.x11.MainActivity >/dev/null 2>&1

# 5) 以普通用户 paduser 登录 Debian，启动 XFCE4 桌面
#    --shared-tmp 让容器与 Termux 共享临时目录（X11 套接字通信的关键）
#    --bind /sdcard:/mnt/sdcard 把平板存储挂载进容器，方便直接读写"下载"目录里的文档
proot-distro login debian --user paduser --shared-tmp --bind /sdcard:/mnt/sdcard -- \
  bash -lc "export DISPLAY=:0 PULSE_SERVER=127.0.0.1; dbus-launch --exit-with-session startxfce4"
EOF
chmod +x ~/start-linux.sh
```

### 启动与关闭

**启动**（**【Termux 中执行】**）：

```bash
~/start-linux.sh
```

几秒后 Termux-X11 窗口里就会出现 XFCE4 桌面。

**安全关闭桌面的两种方式：**

- **方式一（推荐）**：在桌面里点左上角 **应用程序菜单 → Log Out（注销）→ Log Out**，回到 Termux 后脚本自然结束；
- **方式二（命令行清理）**：回到 Termux 后执行：

```bash
pkill -f startxfce4
pkill -f "termux-x11 :0"
pulseaudio --kill
```

> 下次想进桌面，再敲一次 `~/start-linux.sh` 即可，脚本开头会自动清理残留。

---

## 第五步：Termux-X11 平板端显示与键鼠触控调优

红米 Pad Pro 是 **12.1 英寸 2560×1600（2.5K，16:10 比例）高分屏**，默认不调的话界面元素会偏小或字体发虚。打开 Termux-X11 App，右上角 **⋮ 菜单 → Preferences**，按下面推荐设置：

### 显示（Display）

| 设置项 | 推荐值 | 说明 |
| --- | --- | --- |
| Display resolution mode | **Scaled** | 按屏幕比例缩放，界面大小最合适 |
| Display resolution | **1600×1000** 或 **1920×1200** | 保持 16:10 比例不变形；桌面元素大小适中、也更省性能 |
| Keep screen on | 勾选 | 防止息屏导致 X Server 被杀 |

> 如果你更喜欢"一个图标都不能再小"的细腻效果，可以选 **Native**，但 2.5K 下菜单文字会非常小，基本离不开外接显示器/好视力，办公不建议。

### 触控与输入（Touch / Input）

| 设置项 | 推荐值 | 说明 |
| --- | --- | --- |
| Touch mode | **Direct touch（直接触控）+ 鼠标模拟** | 手指直接点到哪是哪；需要悬停/右键时屏幕出现虚拟光标 |
| Fullscreen | 勾选 | 沉浸式全屏桌面 |
| Show additional keyboard | 按需 | 显示 Ctrl/Alt/Tab 等_modifier_按键条，弥补软键盘没有组合键的问题 |

### 外接键鼠（强烈推荐）

红米 Pad Pro 蓝牙 5.x 连接蓝牙键盘鼠标后：

- **鼠标**：即插即用，XFCE4 桌面里左键/右键/滚轮全部正常；
- **键盘**：XFCE4 内（应用程序菜单 → Settings → Keyboard）可把 Caps Lock 改成 Ctrl 等习惯布局；
- 常用桌面快捷键 `Ctrl+Alt+T` 打开终端（XFCE4 默认绑定）。

---

## 本篇完成自检清单

逐项打勾，全部通过就可以进入下一篇了：

- [ ] 在 Termux 敲 `~/start-linux.sh`，Termux-X11 里出现完整 XFCE4 桌面（有顶栏和底部 Dock）；
- [ ] 桌面菜单、窗口标题全部是**中文**，没有"口口口"方块乱码；
- [ ] 桌面里能打开 `xfce4-terminal` 终端，执行 `whoami` 显示 `paduser`；
- [ ] 在容器内 `sudo apt update` 用 paduser 密码可以正常提权；
- [ ] 打开一段有声音的本地视频或网页，平板扬声器出声（PulseAudio 转发正常）；
- [ ] 关闭桌面（注销）后再重新执行 `~/start-linux.sh`，能再次进入桌面。

全部通过后，请进入下一篇：**`03-常用办公开发软件安装与避坑指南.md`** —— 我们将在桌面里装上 VS Code、LibreOffice、浏览器等办公开发软件，并讲解 ARM64 平板上的常见坑。
