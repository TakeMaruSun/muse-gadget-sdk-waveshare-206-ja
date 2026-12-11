# Read the whole 32MB flash in 1MB chunks, then join them into full_32MB.bin and print its SHA256.
# The lower 16MB is read with --no-stub (stable over USB-Serial/JTAG); the ROM loader cannot address above 16MB,
# so the upper 16MB is read with the stub. A chunk that already exists with the right size is skipped (re-run to resume).
# Usage: backup32.ps1 -Idf <esp-idf v6.0.3 folder> -Tools <IDF_TOOLS_PATH> -Port COM4 -OutDir <folder>
param([string]$Idf = "", [string]$Tools = "", [string]$Port = "", [string]$OutDir = "")
if ($Idf -eq "" -or $Tools -eq "" -or $Port -eq "" -or $OutDir -eq "") {
  Write-Output "usage: backup32.ps1 -Idf <esp-idf folder> -Tools <IDF_TOOLS_PATH> -Port COM4 -OutDir <dir>"; exit 2
}
Remove-Item Env:MSYSTEM -ErrorAction SilentlyContinue   # Git Bash leaves this set; ESP-IDF refuses MSYS
$env:IDF_TOOLS_PATH = $Tools
. "$Idf\export.ps1" | Out-Null
New-Item -ItemType Directory -Force $OutDir | Out-Null
$MB = 0x100000
for ($i = 0; $i -lt 32; $i++) {
  $f = Join-Path $OutDir ("chunk_{0:D2}.bin" -f $i)
  if ((Test-Path $f) -and ((Get-Item $f).Length -eq $MB)) { continue }
  $ok = $false
  for ($t = 0; $t -lt 3 -and -not $ok; $t++) {
    $ns = @(); if ($i -lt 16) { $ns = @("--no-stub") }
    & python -m esptool --chip esp32s3 -p $Port @ns --after no-reset read-flash ($i * $MB) $MB $f *> $null
    $ok = ($LASTEXITCODE -eq 0) -and (Test-Path $f) -and ((Get-Item $f).Length -eq $MB)
  }
  if (-not $ok) { Write-Output "chunk $i FAILED"; exit 1 }
  Write-Output ("chunk {0:D2} ok" -f $i)
}
$full = Join-Path $OutDir "full_32MB.bin"
$out = [System.IO.File]::Create($full)
for ($i = 0; $i -lt 32; $i++) {
  $b = [System.IO.File]::ReadAllBytes((Join-Path $OutDir ("chunk_{0:D2}.bin" -f $i)))
  $out.Write($b, 0, $b.Length)
}
$out.Close()
Write-Output ("joined " + (Get-Item $full).Length + " bytes")
(Get-FileHash $full -Algorithm SHA256).Hash
