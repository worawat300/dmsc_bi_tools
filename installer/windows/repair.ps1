# DMSc Tools: (re)import the WSL engine. Used by the installer and by "DMSc Tools - Repair" in the Start menu.
param([switch]$Quiet)
$ErrorActionPreference = 'Continue'
$AppDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Wsl    = Join-Path $env:SystemRoot 'System32\wsl.exe'
$Engine = Join-Path $AppDir 'engine\dmsc-engine.tar.gz'
$Dest   = Join-Path $env:LOCALAPPDATA 'DMScTools\wsl'

function Done($msg, $code) {
    Write-Host $msg
    if (-not $Quiet) { Read-Host 'Press Enter to close' | Out-Null }
    exit $code
}

if (-not (Test-Path $Wsl)) { Done 'WSL is not installed. In an administrator PowerShell run: wsl --install --no-distribution, then restart.' 2 }
& $Wsl --status *> $null
if ($LASTEXITCODE -ne 0) { Done 'WSL is not enabled. In an administrator PowerShell run: wsl --install --no-distribution, then restart.' 2 }
if (-not (Test-Path $Engine)) { Done "Engine file not found: $Engine. Reinstall DMSc Tools." 3 }

Write-Host 'Setting up the DMSc Tools engine (WSL). This takes a few minutes...'
& $Wsl --unregister DMScTools *> $null
New-Item -ItemType Directory -Force $Dest | Out-Null
& $Wsl --import DMScTools $Dest $Engine --version 2
if ($LASTEXITCODE -ne 0) { Done "The engine could not be set up (code $LASTEXITCODE). Run 'wsl --update' in PowerShell, restart, then try Repair again." $LASTEXITCODE }
Done 'DMSc Tools is ready. Open it from the Start menu or desktop.' 0
