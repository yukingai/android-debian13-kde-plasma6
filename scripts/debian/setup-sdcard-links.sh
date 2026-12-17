#!/usr/bin/env bash
set -euo pipefail

# Run inside Debian 13 container (as root or target user) to expose Android /sdcard cleanly in KDE Dolphin
TARGET_USER="${1:-paduser}"
TARGET_HOME="/home/${TARGET_USER}"

mkdir -p /sdcard/LinuxWorkspace

ln -sfn /sdcard "${TARGET_HOME}/平板内部存储"
ln -sfn /sdcard/Download "${TARGET_HOME}/平板下载"
ln -sfn /sdcard/LinuxWorkspace "${TARGET_HOME}/共享工作区"
chown -h "${TARGET_USER}:${TARGET_USER}" "${TARGET_HOME}/平板内部存储" "${TARGET_HOME}/平板下载" "${TARGET_HOME}/共享工作区" 2>/dev/null || true

python3 - "${TARGET_HOME}" << 'PY'
import os, shutil, sys

home = sys.argv[1]
path = os.path.join(home, ".local", "share", "user-places.xbel")
os.makedirs(os.path.dirname(path), exist_ok=True)

if os.path.exists(path):
    shutil.copy2(path, path + ".bak")
    with open(path, "r", encoding="utf-8") as f:
        txt = f.read()
else:
    txt = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE xbel>
<xbel xmlns:bookmark="http://www.freedesktop.org/standards/desktop-bookmarks" xmlns:kdepriv="http://www.kde.org/kdepriv" xmlns:mime="http://www.freedesktop.org/standards/shared-mime-info">
</xbel>
"""

entries = [
    ("file:///sdcard", "平板内部存储", "drive-removable-media", "pad-sdcard"),
    ("file:///sdcard/LinuxWorkspace", "共享工作区", "folder-sync", "pad-workspace"),
]

block = ""
for href, title, icon, bid in entries:
    if f'href="{href}"' not in txt:
        block += f""" <bookmark href="{href}">
  <title>{title}</title>
  <info>
   <metadata owner="http://freedesktop.org">
    <bookmark:icon name="{icon}"/>
   </metadata>
   <metadata owner="http://www.kde.org">
    <ID>{bid}</ID>
    <isSystemItem>false</isSystemItem>
   </metadata>
  </info>
 </bookmark>
"""

if block and "</xbel>" in txt:
    txt = txt.replace("</xbel>", block + "</xbel>", 1)
    with open(path, "w", encoding="utf-8") as f:
        f.write(txt)
PY

chown -R "${TARGET_USER}:${TARGET_USER}" "${TARGET_HOME}/.local" 2>/dev/null || true
echo "Android /sdcard symlinks and KDE Dolphin bookmarks configured."
