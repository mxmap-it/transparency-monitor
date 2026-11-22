# One-time setup of the residential tunnel on a Windows PC (no repo clone needed).
# Run in PowerShell as the user who stays logged in:
#   powershell -ExecutionPolicy Bypass -File install-tunnel.ps1
# 1) creates an SSH key if missing and prints the public key (to authorize on the server);
# 2) copies tunnel.ps1 to %LOCALAPPDATA%\visibilita-pa\ and schedules it at logon, restart on failure;
# 3) disables sleep/hibernation on AC power.
$ErrorActionPreference = "Stop"
$dir = Join-Path $env:LOCALAPPDATA "visibilita-pa"
New-Item -ItemType Directory -Force $dir | Out-Null
$key = Join-Path $env:USERPROFILE ".ssh\id_ed25519"
if (-not (Test-Path $key)) {
    New-Item -ItemType Directory -Force (Split-Path $key) | Out-Null
    ssh-keygen -t ed25519 -N '""' -f $key -C "visibilita-pa-tunnel@$env:COMPUTERNAME" | Out-Null
}
Copy-Item (Join-Path $PSScriptRoot "tunnel.ps1") (Join-Path $dir "tunnel.ps1") -Force
$action = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$dir\tunnel.ps1`""
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1)
Register-ScheduledTask -TaskName "visibilita-pa tunnel" -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
powercfg /change standby-timeout-ac 0
powercfg /change hibernate-timeout-ac 0
Write-Host "`nChiave pubblica da mandare a Claude (una riga):`n"
Get-Content "$key.pub"
Write-Host "`nPoi: ssh mxmap.it@51.158.36.151 (accetta l'host una volta) e riavvia o lancia l'attivita 'visibilita-pa tunnel'."
