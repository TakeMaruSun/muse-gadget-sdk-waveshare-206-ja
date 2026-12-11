# Build Muse Gadget SDK firmware for Waveshare ESP32-S3-Touch-AMOLED-2.06 on Windows
# (same sdkconfig defaults as tools/muse/board.sh build s3-206, plus the local overlay sdkconfig.muse-cjk).
# No SDK token is embedded: it is entered later over serial and stored in NVS.
# Usage: muse_build206.ps1 -Idf <esp-idf v6.0.3 folder> -Tools <IDF_TOOLS_PATH> -Sdk <muse-gadget-sdk\esp32> -Overlay <sdkconfig.muse-cjk>
param(
    [Parameter(Mandatory = $true)][string]$Idf,
    [Parameter(Mandatory = $true)][string]$Tools,
    [Parameter(Mandatory = $true)][string]$Sdk,
    [Parameter(Mandatory = $true)][string]$Overlay
)
$ErrorActionPreference = "Continue"
Remove-Item Env:MSYSTEM -ErrorAction SilentlyContinue   # Git Bash leaves this set; ESP-IDF refuses MSYS
$env:IDF_TOOLS_PATH = $Tools
. "$Idf\export.ps1" | Out-Null
Set-Location $Sdk -ErrorAction Stop   # never clean managed_components in another folder
$B = "build-muse-waveshare-s3-206-cjk"
$ov = $Overlay -replace '\\', '/'
$defaults = "sdkconfig.defaults;devices/sdkconfig.muse;devices/sdkconfig.muse-waveshare-s3-206;$ov"
# board.sh starts from a clean managed_components each time
Remove-Item -Recurse -Force managed_components, dependencies.lock -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force $B | Out-Null
$log = "$Sdk\$B\muse_build.log"
& idf.py -B $B "-DIDF_TARGET=esp32s3" "-DSDKCONFIG=$B/sdkconfig" "-DSDKCONFIG_DEFAULTS=$defaults" build *> $log
$rc = $LASTEXITCODE
Select-String -Path $log -Pattern "error:|undefined reference" | Select-Object -First 20
Get-Content $log -Tail 5
Write-Output "build rc=$rc"
# Note: when $B/sdkconfig already exists, a changed default (e.g. "# CONFIG_X is not set") is not applied.
# Delete $B/sdkconfig (or edit it) after changing the overlay.
exit $rc
