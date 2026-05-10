Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

py -m pip install -r requirements.txt

py -m PyInstaller `
  --noconfirm `
  --onefile `
  --windowed `
  --name MyJapanVPN `
  --add-data "config;config" `
  src\vpn_client.py

Write-Host ""
Write-Host "Build finished. EXE is in .\dist\MyJapanVPN.exe"
