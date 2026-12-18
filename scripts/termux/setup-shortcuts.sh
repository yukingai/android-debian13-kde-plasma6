#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

# Termux:Widget one-tap shortcuts for the Chinese KDE desktop on Termux-X11.
# Run once on the Termux host side; then add a Termux:Widget launcher to the home screen.

mkdir -p ~/.shortcuts
rm -f ~/.shortcuts/启动KDE桌面 ~/.shortcuts/关闭KDE桌面 ~/.shortcuts/开启RDP远程 ~/.shortcuts/关闭RDP远程

# 1. Allow Termux:Widget / external am start calls
PROPS=~/.termux/termux.properties
mkdir -p ~/.termux
touch "$PROPS"
if ! grep -q '^allow-external-apps[[:space:]]*=' "$PROPS"; then
  printf '\nallow-external-apps = true\n' >> "$PROPS"
fi

# 2. 启动KDE桌面
cat > ~/.shortcuts/1-启动KDE桌面 <<'EOF'
#!/data/data/com.termux/files/usr/bin/bash
setsid nohup bash ~/start-linux.sh >/dev/null 2>&1 < /dev/null & sleep 3; am start --user 0 -n com.termux.x11/com.termux.x11.MainActivity >/dev/null 2>&1 || true
EOF

# 3. 开启RDP远程
cat > ~/.shortcuts/2-开启RDP远程 <<'EOF'
#!/data/data/com.termux/files/usr/bin/bash
pgrep -x sshd >/dev/null 2>&1 || sshd 2>/dev/null || true
bash ~/start-rdp.sh >/dev/null 2>&1 || true
sleep 3
EOF

# 4. 关闭KDE桌面
cat > ~/.shortcuts/3-关闭KDE桌面 <<'EOF'
#!/data/data/com.termux/files/usr/bin/bash
bash ~/stop-rdp.sh >/dev/null 2>&1 || true
bash ~/stop-linux.sh >/dev/null 2>&1 || true
EOF

# 5. 关闭RDP远程
cat > ~/.shortcuts/4-关闭RDP远程 <<'EOF'
#!/data/data/com.termux/files/usr/bin/bash
bash ~/stop-rdp.sh >/dev/null 2>&1 || true
sleep 1
EOF

chmod +x ~/.shortcuts/1-启动KDE桌面 ~/.shortcuts/2-开启RDP远程 ~/.shortcuts/3-关闭KDE桌面 ~/.shortcuts/4-关闭RDP远程

termux-reload-settings 2>/dev/null || true
echo "完成：~/.shortcuts 下已创建 4 个带序号的 Termux:Widget 一键启停图标（1-启动KDE桌面 / 2-开启RDP远程 / 3-关闭KDE桌面 / 4-关闭RDP远程），旧的未命名快捷方式已清理，重新添加桌面小部件即可看到按序排列的中文名称。"
