#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

# Gracefully stop container, X11, VirGL GPU server, and PulseAudio
pkill -f "proot|termux-x11|virgl_test_server|pulseaudio" 2>/dev/null || true
sleep 1

echo "Linux desktop container and background services stopped."
