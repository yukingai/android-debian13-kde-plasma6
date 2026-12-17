"""Push 30 common Windows Chinese/office fonts into the Debian 13 container on the pad.

Pure Python 3 standard library rewrite of push-winfonts.ps1 (no hardcoded passwords).
"""

import argparse
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

# Same 30 fonts as the original PowerShell script (matched case-insensitively).
FONT_NAMES = [
    "simsun.ttc", "simhei.ttf", "simkai.ttf", "simfang.ttf",
    "msyh.ttc", "msyhbd.ttc", "msyhl.ttc", "simli.ttf", "simyou.ttf",
    "STSONG.TTF", "STFANGSO.TTF", "STKAITI.TTF", "STXIHEI.TTF",
    "Deng.ttf", "Dengb.ttf",
    "wingding.ttf", "wingdng2.ttf", "wingdng3.ttf", "symbol.ttf", "webdings.ttf",
    "times.ttf", "timesbd.ttf", "timesi.ttf", "timesbi.ttf",
    "arial.ttf", "arialbd.ttf", "calibri.ttf", "calibrib.ttf",
    "cambria.ttc", "consola.ttf",
]

REMOTE_TMP = "/data/data/com.termux/files/usr/tmp/winfonts.tar"
REMOTE_FONTS_DIR = "/usr/local/share/fonts/winfonts"


def collect_fonts(fonts_dir: Path):
    """Return [(source_path, arcname)] for fonts found in fonts_dir (case-insensitive)."""
    index = {p.name.lower(): p for p in fonts_dir.iterdir() if p.is_file()}
    found = []
    for name in FONT_NAMES:
        src = index.get(name.lower())
        if src is not None:
            found.append((src, name))
    return found


def run(cmd, **kwargs):
    print("+", " ".join(str(c) for c in cmd))
    return subprocess.run(cmd, check=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(
        description="Pack Windows office fonts and push them into the Debian 13 container."
    )
    parser.add_argument("--host", default="127.0.0.1", help="Termux ssh host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8022, help="Termux ssh port (default: 8022)")
    parser.add_argument("--fonts-dir", default=r"C:\Windows\Fonts", help="Windows fonts directory")
    parser.add_argument("--remote-tmp", default=REMOTE_TMP, help="Remote tar path inside Termux $TMPDIR")
    parser.add_argument("--dry-run", action="store_true", help="Only list matched fonts, do not upload")
    args = parser.parse_args()

    fonts_dir = Path(args.fonts_dir)
    fonts = collect_fonts(fonts_dir)

    if not fonts:
        print(f"error: no target fonts found in {fonts_dir}", file=sys.stderr)
        return 1

    print(f"Matched {len(fonts)} fonts in {fonts_dir}:")
    for src, _ in fonts:
        print(f"  {src.name}")

    if args.dry_run:
        print("dry-run: nothing uploaded.")
        return 0

    with tempfile.TemporaryDirectory(prefix="pad-winfonts-stage-") as stage:
        tar_path = Path(tempfile.gettempdir()) / "winfonts.tar"
        try:
            print(f"Packing {len(fonts)} Windows office fonts into {tar_path}...")
            for src, arcname in fonts:
                (Path(stage) / arcname).write_bytes(src.read_bytes())
            with tarfile.open(tar_path, "w") as tar:
                for p in Path(stage).iterdir():
                    tar.add(p, arcname=p.name)

            print(f"Uploading to Termux ({args.host}:{args.port})...")
            run(["scp", "-P", str(args.port), str(tar_path), f"{args.host}:{args.remote_tmp}"])

            print("Installing fonts into Debian 13 container and rebuilding font cache...")
            remote_cmd = (
                f"mkdir -p {REMOTE_FONTS_DIR} && "
                f"tar -xf /tmp/winfonts.tar -C {REMOTE_FONTS_DIR} && "
                f"chmod 644 {REMOTE_FONTS_DIR}/* && "
                f"fc-cache -fv && "
                f"rm -f /tmp/winfonts.tar"
            )
            run([
                "ssh", "-p", str(args.port), args.host,
                f"proot-distro login debian --shared-tmp -- bash -lc '{remote_cmd}'",
            ])
        finally:
            tar_path.unlink(missing_ok=True)

    print(f"Done! Installed {len(fonts)} Windows fonts into Debian 13.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
