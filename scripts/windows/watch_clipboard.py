#!/usr/bin/env python3
"""Watch the Windows clipboard and sync UTF-8 text into KDE Klipper on Debian.

Pure Python 3 standard library, Windows host only. Every time the clipboard
text changes, it is UTF-8 encoded, Base64 wrapped, and piped over SSH into
`set-kde-clipboard` inside the proot-distro Debian container, preserving
Chinese characters and newlines losslessly.

Usage:
    python watch_clipboard.py                # popup, then watch
    python watch_clipboard.py --no-popup     # watch without popup
    python watch_clipboard.py --launch-rdp   # popup + launch mstsc w/o clipboard
    python watch_clipboard.py --once         # one-shot sync, for testing
    python watch_clipboard.py --no-adb-forward   # disable ADB auto port forwarding

When ADB forwarding is enabled (default for host `termux-adb` or an RDP address
of `127.0.0.1:<port>` / `localhost:<port>`), the script tracks the device's
`transport_id` via low-frequency `adb devices -l` polling and automatically
(re)establishes `adb forward` rules for SSH (8022) and RDP (3389), so a USB
reconnect self-heals without user intervention.
"""

import argparse
import base64
import ctypes
from ctypes import wintypes
import hashlib
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# Win32 constants
CF_UNICODETEXT = 13
GHND = 0x0042
MB_YESNOCANCEL = 0x3
MB_ICONINFORMATION = 0x40
MB_SETFOREGROUND = 0x10000
IDYES = 6
IDNO = 7

POPUP_TITLE = "KDE 中文剪贴板自动同步"
POPUP_TEXT = (
    "将开始监听 Windows 剪贴板，并自动同步到 Debian KDE Klipper。\n\n"
    "重要：请务必在 mstsc（远程桌面）中关闭\n"
    "「本地资源 → 剪贴板」重定向，否则 mstsc 会用\n"
    "GBK 乱码覆盖同步过去的 UTF-8 中文。\n\n"
    "是(Y)：自动以「禁用剪贴板」模式启动 mstsc 并开始监听\n"
    "否(N)：不启动 mstsc，直接开始监听\n"
    "取消：退出脚本"
)

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

# Explicit 64-bit Win32 signatures so HANDLE / LPVOID pointers are never truncated to 32-bit c_int.
user32.OpenClipboard.argtypes = [wintypes.HWND]
user32.OpenClipboard.restype = wintypes.BOOL
user32.CloseClipboard.argtypes = []
user32.CloseClipboard.restype = wintypes.BOOL
user32.GetClipboardData.argtypes = [wintypes.UINT]
user32.GetClipboardData.restype = wintypes.HANDLE
kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalLock.restype = ctypes.c_void_p
kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalUnlock.restype = wintypes.BOOL


def popup_ask() -> int:
    """Show the native MessageBoxW popup; return the button ID."""
    return user32.MessageBoxW(None, POPUP_TEXT, POPUP_TITLE,
                              MB_YESNOCANCEL | MB_ICONINFORMATION | MB_SETFOREGROUND)


def read_clipboard_text() -> str | None:
    """Read CF_UNICODETEXT from the clipboard.

    Returns None when the clipboard is busy, holds no text, or locking fails;
    the caller should silently skip that round. Never raises on failure.
    """
    if not user32.OpenClipboard(None):
        return None
    try:
        handle = user32.GetClipboardData(CF_UNICODETEXT)
        if not handle:
            return None
        ptr = kernel32.GlobalLock(handle)
        if not ptr:
            return None
        try:
            # Read as UTF-16 up to the NUL terminator.
            text = ctypes.wstring_at(ptr)
        finally:
            kernel32.GlobalUnlock(handle)
        return text
    except Exception:
        return None
    finally:
        user32.CloseClipboard()


def build_rdp_file(addr: str) -> Path:
    """Write a temporary .rdp file with clipboard redirection disabled (windowed mode)."""
    content = (
        f"full address:s:{addr}\n"
        "redirectclipboard:i:0\n"
        "redirectcomports:i:0\n"
        "redirectsmartcards:i:0\n"
        "screen mode id:i:1\n"
        "desktopwidth:i:1440\n"
        "desktopheight:i:810\n"
        "smart sizing:i:1\n"
    )
    path = Path(tempfile.gettempdir()) / "Debian13-KDE.rdp"
    path.write_text(content, encoding="ascii")
    return path


def launch_mstsc(rdp_file: Path) -> None:
    """Start mstsc detached with the generated .rdp profile."""
    subprocess.Popen(["mstsc", str(rdp_file)], close_fds=True)


def sync_text(text: str, host: str, user: str) -> bool:
    """Base64 the text and pipe it to set-kde-clipboard over SSH."""
    b64 = base64.b64encode(text.encode("utf-8"))
    # Prefer binding $HOME/.kde-tmp over /tmp (immune to Termux wiping $PREFIX/tmp);
    # fall back to --shared-tmp when the dedicated directory does not exist yet.
    remote = (
        'M="--shared-tmp"; [ -d "$HOME/.kde-tmp" ] && M="--bind $HOME/.kde-tmp:/tmp"; '
        f'proot-distro login debian --user {user} $M -- '
        "env LANG=zh_CN.UTF-8 LC_ALL=zh_CN.UTF-8 bash -c 'base64 -d | /usr/local/bin/set-kde-clipboard'"
    )
    try:
        proc = subprocess.run(
            ["ssh", host, remote],
            input=b64,
            capture_output=True,
            timeout=10,
        )
        if proc.returncode != 0:
            err = proc.stderr.decode("utf-8", "replace").strip()
            print(f"[{time.strftime('%H:%M:%S')}] SSH failed (rc={proc.returncode}): {err[:200]}",
                  file=sys.stderr, flush=True)
            return False
    except subprocess.TimeoutExpired:
        print(f"[{time.strftime('%H:%M:%S')}] SSH timed out after 10s", file=sys.stderr, flush=True)
        return False
    except OSError as exc:
        print(f"[{time.strftime('%H:%M:%S')}] SSH error: {exc}", file=sys.stderr, flush=True)
        return False
    print(f"[{time.strftime('%H:%M:%S')}] Synced {len(text)} chars -> KDE Klipper", flush=True)
    return True


def ts() -> str:
    """Timestamped log prefix helper."""
    return f"[{time.strftime('%H:%M:%S')}]"


def parse_rdp_local_port(rdp_addr: str) -> int:
    """Extract the local RDP port from an address like `127.0.0.1:13389`.

    No port component defaults to the standard RDP port 3389.
    """
    _, _, port_part = rdp_addr.rpartition(":")
    try:
        return int(port_part)
    except ValueError:
        return 3389


def parse_adb_devices(output: str) -> list[tuple[str, str]]:
    """Parse `adb devices -l` output into (serial, transport_id) pairs.

    Only lines whose state column is exactly `device` (online) are returned.
    A missing `transport_id:` field falls back to an empty string.
    """
    result: list[tuple[str, str]] = []
    for line in output.splitlines():
        line = line.strip()
        if not line or line.startswith("List of devices attached"):
            continue
        parts = line.split()
        if len(parts) < 2 or parts[1] != "device":
            continue
        serial = parts[0]
        transport_id = ""
        for part in parts[2:]:
            if part.startswith("transport_id:"):
                transport_id = part.split(":", 1)[1]
                break
        result.append((serial, transport_id))
    return result


_ADB_MISSING_WARNED = False


def _warn_adb_missing() -> None:
    """Print the 'adb not available' hint once, not on every check."""
    global _ADB_MISSING_WARNED
    if not _ADB_MISSING_WARNED:
        _ADB_MISSING_WARNED = True
        print(f"{ts()} adb not found or failed to run; ADB port forwarding "
              f"keep-alive disabled (is adb on PATH and a device connected?)",
              file=sys.stderr, flush=True)


def ensure_adb_forwards(serial: str | None,
                        ssh_local_port: int,
                        rdp_local_port: int,
                        last_transport_id: str | None,
                        force_check: bool = False) -> tuple[str | None, bool]:
    """Track the ADB device transport_id and keep adb forward rules alive.

    Returns (current_transport_id, device_online). Never raises: any adb
    failure degrades to a warning and the main loop keeps running.
    """
    try:
        proc = subprocess.run(["adb", "devices", "-l"],
                              capture_output=True, timeout=5, text=True)
        if proc.returncode != 0:
            _warn_adb_missing()
            return (last_transport_id, False)
        output = proc.stdout
    except (OSError, subprocess.TimeoutExpired):
        _warn_adb_missing()
        return (last_transport_id, False)

    devices = parse_adb_devices(output)
    if not devices:
        return (None, False)

    # Pick the target device: the requested serial, else the first online one.
    if serial is not None:
        target = next(((s, t) for s, t in devices if s == serial), None)
        if target is None:
            print(f"{ts()} Device '{serial}' not online "
                  f"(online: {[s for s, _ in devices]})", file=sys.stderr, flush=True)
            return (None, False)
    else:
        target = devices[0]
        if len(devices) > 1:
            print(f"{ts()} Warning: multiple online devices detected "
                  f"({[s for s, _ in devices]}); using '{target[0]}'. "
                  f"Use --serial to pick one explicitly.", file=sys.stderr, flush=True)

    target_serial, current_tid = target

    if current_tid != last_transport_id:
        print(f"{ts()} transport_id changed: "
              f"{last_transport_id if last_transport_id is not None else '(none)'} -> {current_tid}",
              flush=True)

    # Only touch adb when something actually changed, or when forced.
    if force_check or last_transport_id is None or current_tid != last_transport_id:
        wanted = [(ssh_local_port, 8022), (rdp_local_port, 3389)]
        existing = ""
        try:
            proc = subprocess.run(["adb", "-s", target_serial, "forward", "--list"],
                                  capture_output=True, timeout=5, text=True)
            if proc.returncode == 0:
                existing = proc.stdout
        except (OSError, subprocess.TimeoutExpired):
            pass  # forward --list failure just means we (re)add below
        restored: list[str] = []
        for local, remote in wanted:
            if f"tcp:{local}" not in existing:
                try:
                    proc = subprocess.run(
                        ["adb", "-s", target_serial,
                         "forward", f"tcp:{local}", f"tcp:{remote}"],
                        capture_output=True, timeout=5, text=True)
                    if proc.returncode == 0:
                        restored.append(f"tcp:{local}->tcp:{remote}")
                    else:
                        err = (proc.stderr or "").strip()
                        print(f"{ts()} adb forward tcp:{local} failed: {err[:200]}",
                              file=sys.stderr, flush=True)
                except (OSError, subprocess.TimeoutExpired) as exc:
                    print(f"{ts()} adb forward tcp:{local} error: {exc}",
                          file=sys.stderr, flush=True)
        if restored:
            print(f"{ts()} Device '{target_serial}' (transport_id={current_tid}): "
                  f"ensured/restore adb forwards: {', '.join(restored)}", flush=True)

    return (current_tid, True)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Watch Windows clipboard and sync UTF-8 text to Debian KDE Klipper.")
    parser.add_argument("--host", default="termux-adb", help="SSH host (default: termux-adb)")
    parser.add_argument("--user", default="paduser", help="Debian user (default: paduser)")
    parser.add_argument("--interval", type=float, default=1.0,
                        help="Polling interval in seconds (default: 1.0)")
    parser.add_argument("--rdp-addr", default="127.0.0.1:13389",
                        help="RDP full address for the generated .rdp (default: 127.0.0.1:13389)")
    parser.add_argument("--no-popup", action="store_true",
                        help="Skip the startup MessageBox and start watching immediately")
    parser.add_argument("--launch-rdp", action="store_true",
                        help="Launch mstsc with clipboard redirection disabled")
    parser.add_argument("--once", action="store_true",
                        help="Sync the current clipboard once and exit (for testing)")
    parser.add_argument("--serial", default=None,
                        help="ADB device serial (default: auto-pick the first 'device' state device)")
    parser.add_argument("--ssh-port", type=int, default=8022,
                        help="Local port forwarded to Termux sshd 8022 (default: 8022)")
    parser.add_argument("--adb-check-interval", type=float, default=5.0,
                        help="Seconds between low-frequency transport_id checks (default: 5.0)")
    parser.add_argument("--no-adb-forward", action="store_true",
                        help="Disable automatic ADB port forwarding (e.g. pure Wi-Fi direct mode)")
    args = parser.parse_args()

    rdp_file: Path | None = None
    launch = args.launch_rdp

    # ADB forwarding is enabled when not disabled AND the host/rdp address
    # indicates a loopback (adb-forwarded) setup.
    rdp_local_port = parse_rdp_local_port(args.rdp_addr)
    adb_enabled = (not args.no_adb_forward) and (
        args.host == "termux-adb"
        or args.rdp_addr.startswith("127.0.0.1:")
        or args.rdp_addr.startswith("localhost:")
    )
    last_transport_id: str | None = None
    last_adb_check = 0.0

    if not args.no_popup:
        choice = popup_ask()
        if choice == IDYES:
            launch = True
        elif choice == IDNO:
            launch = False
        else:
            print("Cancelled by user.")
            return 0

    try:
        # Establish ADB forwards BEFORE launching mstsc so 127.0.0.1:<rdp_port>
        # and <ssh_port> are already live when mstsc connects.
        if adb_enabled:
            last_transport_id, online = ensure_adb_forwards(
                args.serial, args.ssh_port, rdp_local_port,
                last_transport_id, force_check=True)
            if online:
                print(f"{ts()} ADB forwards ready (ssh tcp:{args.ssh_port}->8022, "
                      f"rdp tcp:{rdp_local_port}->3389)", flush=True)
            else:
                print(f"{ts()} No online ADB device yet; will keep checking every "
                      f"{args.adb_check_interval:g}s", file=sys.stderr, flush=True)

        if launch:
            rdp_file = build_rdp_file(args.rdp_addr)
            launch_mstsc(rdp_file)
            print(f"[{time.strftime('%H:%M:%S')}] Launched mstsc with clipboard "
                  f"redirection disabled ({rdp_file.name})", flush=True)

        last_hash: str | None = None
        failed_digest: str | None = None
        failed_at = 0.0
        SYNC_RETRY_BACKOFF = 10.0
        print(f"[{time.strftime('%H:%M:%S')}] Watching clipboard every "
              f"{args.interval:g}s -> {args.user}@{args.host} (Ctrl+C to quit)", flush=True)
        while True:
            if adb_enabled and (time.monotonic() - last_adb_check) >= args.adb_check_interval:
                last_adb_check = time.monotonic()
                last_transport_id, _ = ensure_adb_forwards(
                    args.serial, args.ssh_port, rdp_local_port, last_transport_id)
            text = read_clipboard_text()
            if text:
                digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
                if digest != last_hash:
                    if digest == failed_digest and (time.monotonic() - failed_at) < SYNC_RETRY_BACKOFF:
                        # Same content failed recently; back off instead of
                        # spamming SSH every poll while the desktop is down.
                        pass
                    else:
                        if digest != failed_digest:
                            # Clipboard content changed: sync immediately and
                            # clear any pending backoff state.
                            failed_digest = None
                        last_hash = digest
                        if not sync_text(text, args.host, args.user):
                            if adb_enabled:
                                # SSH failure often means forwards died with a USB
                                # reconnect; force a check and retry once.
                                last_transport_id, online = ensure_adb_forwards(
                                    args.serial, args.ssh_port, rdp_local_port,
                                    last_transport_id, force_check=True)
                                if online and sync_text(text, args.host, args.user):
                                    failed_digest = None
                                else:
                                    failed_digest = digest
                                    failed_at = time.monotonic()
                                    last_hash = None
                                    print(f"{ts()} Sync failed; backing off "
                                          f"{SYNC_RETRY_BACKOFF:g}s before retrying "
                                          f"the same content", file=sys.stderr, flush=True)
                            else:
                                failed_digest = digest
                                failed_at = time.monotonic()
                                last_hash = None
                                print(f"{ts()} Sync failed; backing off "
                                      f"{SYNC_RETRY_BACKOFF:g}s before retrying "
                                      f"the same content", file=sys.stderr, flush=True)
                        else:
                            failed_digest = None
            if args.once:
                break
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print(f"\n[{time.strftime('%H:%M:%S')}] Interrupted, exiting.", flush=True)
    finally:
        if rdp_file is not None and rdp_file.exists():
            try:
                rdp_file.unlink()
            except OSError:
                pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
