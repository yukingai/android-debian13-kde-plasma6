#!/bin/bash
set -euo pipefail

# Debian 13 container (root) setup for Fcitx5 Chinese input under KDE Plasma 6.
# Usage: bash setup-fcitx5.sh [TARGET_USER]   (default: paduser)

TARGET_USER="${1:-paduser}"
TARGET_HOME="/home/${TARGET_USER}"

apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends fcitx5 fcitx5-chinese-addons fcitx5-frontend-gtk3 fcitx5-frontend-gtk4 fcitx5-frontend-qt5 fcitx5-frontend-qt6 kde-config-fcitx5
apt-get clean

# Pre-seed profile: keyboard-us + pinyin enabled by default
mkdir -p "${TARGET_HOME}/.config/fcitx5"
cat > "${TARGET_HOME}/.config/fcitx5/profile" <<'EOF'
[Groups/0]
Name=Default
Default Layout=us
DefaultIM=pinyin

[Groups/0/Items/0]
Name=keyboard-us
Layout=

[Groups/0/Items/1]
Name=pinyin
Layout=

[GroupOrder]
0=Default
EOF

# Autostart with KDE session
mkdir -p "${TARGET_HOME}/.config/autostart"
if [ -f /usr/share/applications/org.fcitx.Fcitx5.desktop ]; then
  cp /usr/share/applications/org.fcitx.Fcitx5.desktop "${TARGET_HOME}/.config/autostart/fcitx5.desktop"
else
  cat > "${TARGET_HOME}/.config/autostart/fcitx5.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Fcitx5 中文输入法
Exec=/usr/bin/fcitx5
Terminal=false
X-KDE-autostart-after=panel
EOF
fi

chown -R "${TARGET_USER}:${TARGET_USER}" "${TARGET_HOME}/.config/fcitx5" "${TARGET_HOME}/.config/autostart"
echo "完成：Fcitx5 已安装并配置为 KDE 自启（默认 keyboard-us + 拼音）。"
