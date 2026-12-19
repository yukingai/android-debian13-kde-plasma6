#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
export PREFIX="${PREFIX:-/data/data/com.termux/files/usr}"
# Use $HOME/.kde-tmp instead of $PREFIX/tmp, which Termux cold-start wipes asynchronously.
export TMPDIR="$HOME/.kde-tmp"
mkdir -p "$TMPDIR"
pgrep -x sshd >/dev/null 2>&1 || sshd 2>/dev/null || true

# Stop any previous x11vnc/xrdp instances safely (SIGTERM then SIGKILL for stuck proot processes)
pkill -f "[x]11vnc" 2>/dev/null || true
pkill -f "[x]rdp" 2>/dev/null || true
sleep 0.5
pkill -9 -f "[x]11vnc" 2>/dev/null || true
pkill -9 -f "[x]rdp" 2>/dev/null || true
sleep 0.5

# Launch x11vnc bound to existing Termux-X11 :0 desktop (localhost:5900 only)
setsid nohup proot-distro login debian --bind "$TMPDIR:/tmp" -- exec env LANG=zh_CN.UTF-8 LC_ALL=zh_CN.UTF-8 /usr/bin/x11vnc -display :0 -localhost -rfbport 5900 -rfbauth /home/paduser/.vnc/passwd -forever -shared -noxdamage -noshm -xrandr resize -o /tmp/x11vnc.log > /dev/null 2>&1 < /dev/null &

# Launch xrdp forwarding RDP :3389 to localhost:5900 (bypasses proot PAM limits)
setsid nohup proot-distro login debian --bind "$TMPDIR:/tmp" -- exec env LANG=zh_CN.UTF-8 LC_ALL=zh_CN.UTF-8 /usr/sbin/xrdp --nodaemon > "$TMPDIR/xrdp-start.log" 2>&1 < /dev/null &

sleep 2
WLAN_IP=$(ip -4 addr show wlan0 2>/dev/null | awk '/inet / {print $2}' | cut -d/ -f1 | head -n1 || true)
echo "RDP server started on port 3389 (forwarding to x11vnc localhost:5900)."
if [ -n "${WLAN_IP:-}" ]; then
  echo "Wi-Fi mstsc address: ${WLAN_IP}:3389"
fi
echo "USB ADB forward example: adb forward tcp:13389 tcp:3389 -> mstsc 127.0.0.1:13389"
