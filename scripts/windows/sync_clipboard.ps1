# Push Windows clipboard (full UTF-8 Chinese + newlines) directly into KDE Plasma 6 Klipper on the Android device.
# Usage: powershell -ExecutionPolicy Bypass -File .\scripts\windows\sync_clipboard.ps1
$ErrorActionPreference = "Stop"
$text = Get-Clipboard -Raw
if (-not $text) {
    Write-Host "Windows clipboard is empty."
    exit 0
}
$b64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($text))
$b64 | ssh termux-adb "proot-distro login debian --user paduser --shared-tmp -- bash -c 'base64 -d | /usr/local/bin/set-kde-clipboard'"
Write-Host "Synced $($text.Length) chars (UTF-8) to KDE Klipper! Press Ctrl+V in mstsc."
