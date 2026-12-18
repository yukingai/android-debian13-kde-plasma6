#!/bin/bash
set -euo pipefail

# Debian 13 container (root) setup for a KDE task view (rofi window switcher)
# and a new-virtual-desktop launcher. Usage: bash setup-taskview.sh [TARGET_USER]

TARGET_USER="${1:-paduser}"
TARGET_HOME="/home/${TARGET_USER}"

apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends rofi qdbus-qt6
apt-get clean

# 1. rofi config (Arc-Dark theme, Papirus-Dark icons, Chinese task view)
mkdir -p "${TARGET_HOME}/.config/rofi"
cat > "${TARGET_HOME}/.config/rofi/config.rasi" <<'EOF'
configuration {
    icon-theme: "Papirus-Dark";
    show-icons: true;
    display-window: "任务视图";
    window-format: "[桌面 {w}]  {c}  —  {t}";
}
@theme "Arc-Dark"
EOF

# 2. command-line helpers
cat > /usr/local/bin/task-view <<'EOF'
#!/bin/bash
exec rofi -show window -show-icons
EOF
chmod +x /usr/local/bin/task-view

cat > /usr/local/bin/new-desktop <<'EOF'
#!/bin/bash
NEW_DESKTOP=$(qdbus6 org.kde.KWin /VirtualDesktopManager org.kde.KWin.VirtualDesktopManager.createDesktop 0)
if [ -n "${NEW_DESKTOP:-}" ]; then
    qdbus6 org.kde.KWin /VirtualDesktopManager org.kde.KWin.VirtualDesktopManager.currentDesktop "$NEW_DESKTOP"
fi
EOF
chmod +x /usr/local/bin/new-desktop

# 3. application menu entries
mkdir -p "${TARGET_HOME}/.local/share/applications"
cat > "${TARGET_HOME}/.local/share/applications/task-view.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=任务视图
Exec=/usr/local/bin/task-view
Icon=window-duplicate
Terminal=false
Categories=System;
EOF

cat > "${TARGET_HOME}/.local/share/applications/new-desktop.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=新建虚拟桌面
Exec=/usr/local/bin/new-desktop
Icon=add-workspace
Terminal=false
Categories=System;
EOF

chown -R "${TARGET_USER}:${TARGET_USER}" "${TARGET_HOME}/.config/rofi" "${TARGET_HOME}/.local/share/applications"
echo "完成：任务视图（rofi）与新建虚拟桌面入口已配置。"
