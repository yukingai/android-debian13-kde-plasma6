param(
    [string]$HostAddr = "127.0.0.1",
    [int]$Port = 8022
)

$ErrorActionPreference = "Stop"

$FontNames = @(
    "simsun.ttc", "simhei.ttf", "simkai.ttf", "simfang.ttf",
    "msyh.ttc", "msyhbd.ttc", "msyhl.ttc", "simli.ttf", "simyou.ttf",
    "STSONG.TTF", "STFANGSO.TTF", "STKAITI.TTF", "STXIHEI.TTF",
    "Deng.ttf", "Dengb.ttf",
    "wingding.ttf", "wingdng2.ttf", "wingdng3.ttf", "symbol.ttf", "webdings.ttf",
    "times.ttf", "timesbd.ttf", "timesi.ttf", "timesbi.ttf",
    "arial.ttf", "arialbd.ttf", "calibri.ttf", "calibrib.ttf",
    "cambria.ttc", "consola.ttf"
)

$FontsDir = "C:\Windows\Fonts"
$TempDir = Join-Path $env:TEMP "pad-winfonts-stage"
$TarPath = Join-Path $env:TEMP "winfonts.tar"

if (Test-Path $TempDir) { Remove-Item -Recurse -Force $TempDir }
if (Test-Path $TarPath) { Remove-Item -Force $TarPath }
New-Item -ItemType Directory -Path $TempDir | Out-Null

$Copied = 0
foreach ($f in $FontNames) {
    $src = Join-Path $FontsDir $f
    if (Test-Path $src) {
        Copy-Item -Path $src -Destination $TempDir
        $Copied++
    }
}

if ($Copied -eq 0) {
    throw "No target fonts found in $FontsDir."
}

Write-Host "Packing $Copied Windows office fonts into $TarPath..."
tar -cf $TarPath -C $TempDir .

Write-Host "Uploading to Termux ($HostAddr`:$Port)..."
scp -P $Port $TarPath "${HostAddr}:/data/data/com.termux/files/usr/tmp/winfonts.tar"

Write-Host "Installing fonts into Debian 13 container and rebuilding font cache..."
ssh -p $Port $HostAddr "proot-distro login debian --shared-tmp -- bash -lc 'mkdir -p /usr/local/share/fonts/winfonts && tar -xf /tmp/winfonts.tar -C /usr/local/share/fonts/winfonts && chmod 644 /usr/local/share/fonts/winfonts/* && fc-cache -fv && rm -f /tmp/winfonts.tar'"

Remove-Item -Recurse -Force $TempDir
Remove-Item -Force $TarPath
Write-Host "Done! Installed $Copied Windows fonts into Debian 13."
