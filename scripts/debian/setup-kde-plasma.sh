#!/usr/bin/env bash
set -euo pipefail

# Run inside Debian 13 (trixie) ARM64 proot container as root
TARGET_USER="${1:-paduser}"
TARGET_HOME="/home/${TARGET_USER}"

echo "[1/5] Configure Asia/Shanghai timezone and zh_CN.UTF-8 locale..."
DEBIAN_FRONTEND=noninteractive apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y ca-certificates tzdata locales sudo curl wget nano dbus-x11 x11-xserver-utils
ln -sf /usr/share/zoneinfo/Asia/Shanghai /etc/localtime
echo "Asia/Shanghai" > /etc/timezone
sed -i 's/^# *zh_CN.UTF-8/zh_CN.UTF-8/' /etc/locale.gen
locale-gen zh_CN.UTF-8

echo "[2/5] Install KDE Plasma 6 (X11), VirGL Mesa tools, and Chinese fonts..."
DEBIAN_FRONTEND=noninteractive apt-get install -y kde-plasma-desktop kwin-x11 konsole dolphin fonts-noto-cjk fonts-noto-color-emoji papirus-icon-theme libgl1-mesa-dri mesa-utils

echo "[3/5] Ensure non-root user '${TARGET_USER}' with passwordless sudo..."
if ! id "${TARGET_USER}" >/dev/null 2>&1; then
  useradd -m -s /bin/bash -G sudo "${TARGET_USER}"
fi
usermod -aG sudo "${TARGET_USER}"
echo "${TARGET_USER} ALL=(ALL) NOPASSWD:ALL" > "/etc/sudoers.d/${TARGET_USER}"
chmod 440 "/etc/sudoers.d/${TARGET_USER}"

echo "[4/5] Configure Breeze Dark theme, disable KWin GLX compositor and proot-broken lockscreen..."
mkdir -p "${TARGET_HOME}/.config"

cat > "${TARGET_HOME}/.config/kdeglobals" << 'EOF'
[General]
ColorScheme=BreezeDark

[Icons]
Theme=Papirus-Dark
EOF

cat > "${TARGET_HOME}/.config/kwinrc" << 'EOF'
[Compositing]
Enabled=false
OpenGLIsUnsafe=true
EOF

cat > "${TARGET_HOME}/.config/kscreenlockerrc" << 'EOF'
[Daemon]
Autolock=false
LockOnResume=false
LockOnStart=false
Timeout=0
EOF

cat > "${TARGET_HOME}/.config/powerdevilrc" << 'EOF'
[AC][SuspendAndShutdown]
AutoSuspendAction=0

[Battery][SuspendAndShutdown]
AutoSuspendAction=0
EOF

echo "[5/5] Fix ownership..."
chown -R "${TARGET_USER}:${TARGET_USER}" "${TARGET_HOME}"
echo "KDE Plasma 6 base setup complete for user '${TARGET_USER}'."
