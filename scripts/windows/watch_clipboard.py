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
    remote = (
        f"proot-distro login debian --user {user} --shared-tmp -- "
        "bash -c 'base64 -d | /usr/local/bin/set-kde-clipboard'"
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
    args = parser.parse_args()

    rdp_file: Path | None = None
    launch = args.launch_rdp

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
        if launch:
            rdp_file = build_rdp_file(args.rdp_addr)
            launch_mstsc(rdp_file)
            print(f"[{time.strftime('%H:%M:%S')}] Launched mstsc with clipboard "
                  f"redirection disabled ({rdp_file.name})", flush=True)

        last_hash: str | None = None
        print(f"[{time.strftime('%H:%M:%S')}] Watching clipboard every "
              f"{args.interval:g}s -> {args.user}@{args.host} (Ctrl+C to quit)", flush=True)
        while True:
            text = read_clipboard_text()
            if text:
                digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
                if digest != last_hash:
                    last_hash = digest
                    if not sync_text(text, args.host, args.user):
                        # Reset so the same content is retried on the next poll.
                        last_hash = None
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
