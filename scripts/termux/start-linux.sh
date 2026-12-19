#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

# 0. Guarantee PREFIX & TMPDIR exist. Use $HOME/.kde-tmp instead of $PREFIX/tmp,
#    which Termux cold-start wipes asynchronously (breaking X11/VirGL/D-Bus sockets).
export PREFIX="${PREFIX:-/data/data/com.termux/files/usr}"
export TMPDIR="$HOME/.kde-tmp"
mkdir -p "$TMPDIR" && chmod 1777 "$TMPDIR" 2>/dev/null || true
pgrep -x sshd >/dev/null 2>&1 || sshd 2>/dev/null || true

# 1. Clean up stale desktop processes and leftover X11/VirGL sockets
pkill -f "proot|termux-x11|virgl_test_server" 2>/dev/null || true
sleep 1
pkill -9 -f "termux-x11|virgl_test_server" 2>/dev/null || true
rm -rf "$TMPDIR/.X0-lock" "$TMPDIR/.X11-unix/X0" "$TMPDIR/.virgl_test" 2>/dev/null || true

# 2-4. Start VirGL + PulseAudio + Termux-X11 with retry guard (Termux cold-start may wipe $TMPDIR asynchronously)
pulseaudio --start --load="module-native-protocol-tcp auth-ip-acl=127.0.0.1 auth-anonymous=1" --exit-idle-time=-1 2>/dev/null || true
for _try in 1 2 3; do
  pkill -9 -f "termux-x11|virgl_test_server" 2>/dev/null || true
  rm -rf "$TMPDIR/.X0-lock" "$TMPDIR/.X11-unix/X0" "$TMPDIR/.virgl_test" 2>/dev/null || true
  virgl_test_server_android --socket-path "$TMPDIR/.virgl_test" > "$TMPDIR/virgl.log" 2>&1 &
  sleep 1
  chmod 777 "$TMPDIR/.virgl_test" 2>/dev/null || true
  termux-x11 :0 > "$TMPDIR/termux-x11.log" 2>&1 &
  for _ in $(seq 1 30); do [ -S "$TMPDIR/.X11-unix/X0" ] && break; sleep 0.5; done
  sleep 2
  [ -S "$TMPDIR/.X11-unix/X0" ] && [ -S "$TMPDIR/.virgl_test" ] && break
done

# 5. Launch Debian 13 KDE Plasma 6 with VirGL GPU + stable KWin/QtQuick settings (single line, no backslash continuations)
exec proot-distro login debian --user paduser --bind "$TMPDIR:/tmp" -- env DISPLAY=:0 PULSE_SERVER=127.0.0.1 TZ=Asia/Shanghai LANG=zh_CN.UTF-8 LC_ALL=zh_CN.UTF-8 GALLIUM_DRIVER=virpipe MESA_GL_VERSION_OVERRIDE=4.3COMPAT MESA_GLSL_VERSION_OVERRIDE=430 XDG_CURRENT_DESKTOP=KDE KDE_FULL_SESSION=true QT_X11_NO_MITSHM=1 KWIN_COMPOSE=N QT_QUICK_BACKEND=software GTK_IM_MODULE=fcitx QT_IM_MODULE=fcitx XMODIFIERS=@im=fcitx SDL_IM_MODULE=fcitx SAL_USE_VCLPLUGIN=gtk3 sh -c 'xset s off -dpms 2>/dev/null || true; exec dbus-launch --exit-with-session startplasma-x11' > "$TMPDIR/kde-session.log" 2>&1
