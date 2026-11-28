# Registers a Windows scheduled task that runs scripts\daily_update.cmd every evening.
# Run this yourself from a normal PowerShell window (not from inside the Claude app):
#   powershell -ExecutionPolicy Bypass -File scripts\install_daily_task.ps1
# Remove it later with:  Unregister-ScheduledTask -TaskName "GitHub profile daily update"
# It runs as you, only while you are logged on, so Git can use your saved GitHub sign-in.
# If the PC was off at the scheduled time, it runs at the next chance (StartWhenAvailable).

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$python = (Get-Command python -ErrorAction Stop).Source
$script = Join-Path $repo "scripts\daily_update.cmd"

$action = New-ScheduledTaskAction -Execute "cmd.exe" -Argument "/c `"`"$script`" `"$python`"`"" -WorkingDirectory $repo
$trigger = New-ScheduledTaskTrigger -Daily -At 9:00PM
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 15)
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive

Register-ScheduledTask -TaskName "GitHub profile daily update" -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Description "Refresh the camp ledger and rebuild the GitHub profile artwork, then push if anything changed." -Force | Out-Null

Write-Host "Registered 'GitHub profile daily update' (daily at 9:00 PM)."
Write-Host "Python: $python"
Write-Host "Run it now to test:  Start-ScheduledTask -TaskName 'GitHub profile daily update'"
Write-Host "Log: $repo\output\daily.log"
