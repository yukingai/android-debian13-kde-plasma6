#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

pkill -f "[x]11vnc" 2>/dev/null || true
pkill -f "[x]rdp" 2>/dev/null || true
sleep 1

echo "RDP (xrdp + x11vnc) services stopped."
