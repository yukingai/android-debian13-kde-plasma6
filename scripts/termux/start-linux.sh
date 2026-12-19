#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

# 0. Guarantee PREFIX & TMPDIR exist (Termux:Widget may launch without TMPDIR exported) and keep sshd alive
export PREFIX="${PREFIX:-/data/data/com.termux/files/usr}"
export TMPDIR="${TMPDIR:-$PREFIX/tmp}"
mkdir -p "$TMPDIR"
pgrep -x sshd >/dev/null 2>&1 || sshd 2>/dev/null || true

# 1. Clean up stale desktop processes and leftover X11/VirGL sockets
pkill -f "proot|termux-x11|virgl_test_server" 2>/dev/null || true
sleep 1
pkill -9 -f "termux-x11|virgl_test_server" 2>/dev/null || true
rm -rf "$TMPDIR/.X0-lock" "$TMPDIR/.X11-unix/X0" "$TMPDIR/.virgl_test" 2>/dev/null || true

# 2. Start VirGL hardware GPU acceleration server (Adreno & Mali Android Vulkan-GLES bridge)
virgl_test_server_android > "$TMPDIR/virgl.log" 2>&1 &
sleep 1
chmod 777 "$TMPDIR/.virgl_test" 2>/dev/null || true

# 3. Start PulseAudio TCP server (anonymous local loopback, never idle-exit)
pulseaudio --start --load="module-native-protocol-tcp auth-ip-acl=127.0.0.1 auth-anonymous=1" --exit-idle-time=-1 2>/dev/null || true

# 4. Start Termux-X11 display :0 and wait until X0 Unix socket is genuinely ready
termux-x11 :0 > "$TMPDIR/termux-x11.log" 2>&1 &
for _ in $(seq 1 30); do [ -S "$TMPDIR/.X11-unix/X0" ] && break; sleep 0.5; done
sleep 1

# 5. Launch Debian 13 KDE Plasma 6 with VirGL GPU + stable KWin/QtQuick settings (single line, no backslash continuations)
exec proot-distro login debian --user paduser --shared-tmp -- env DISPLAY=:0 PULSE_SERVER=127.0.0.1 TZ=Asia/Shanghai LANG=zh_CN.UTF-8 LC_ALL=zh_CN.UTF-8 GALLIUM_DRIVER=virpipe MESA_GL_VERSION_OVERRIDE=4.3COMPAT MESA_GLSL_VERSION_OVERRIDE=430 XDG_CURRENT_DESKTOP=KDE KDE_FULL_SESSION=true QT_X11_NO_MITSHM=1 KWIN_COMPOSE=N QT_QUICK_BACKEND=software GTK_IM_MODULE=fcitx QT_IM_MODULE=fcitx XMODIFIERS=@im=fcitx SDL_IM_MODULE=fcitx SAL_USE_VCLPLUGIN=gtk3 sh -c 'xset s off -dpms 2>/dev/null || true; exec dbus-launch --exit-with-session startplasma-x11' > "$TMPDIR/kde-session.log" 2>&1
