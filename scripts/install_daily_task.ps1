# Registers a Windows scheduled task that runs scripts\daily_update.cmd every evening.
# Run this yourself from a normal PowerShell window (not from inside the Claude app):
#   powershell -ExecutionPolicy Bypass -File scripts\install_daily_task.ps1
# Remove it later with:  Unregister-ScheduledTask -TaskName "GitHub profile daily update"
# It runs as you, only while you are logged on, so Git can use your saved GitHub sign-in.
# If the PC was off at the scheduled time, it runs at the next chance (StartWhenAvailable).

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
# build_profile.py needs fontTools, and the first "python" on PATH may not have it.
$candidates = @(Get-Command python -All -ErrorAction SilentlyContinue | ForEach-Object { $_.Source })
$candidates += Join-Path $env:USERPROFILE "anaconda3\python.exe"
$python = $null
foreach ($candidate in $candidates) {
    if (-not (Test-Path $candidate)) { continue }
    # A failed import writes to stderr, which PowerShell 5.1 turns into an error; treat that as "not this one".
    try { & $candidate -c "import fontTools" 2>$null; if ($LASTEXITCODE -eq 0) { $python = $candidate; break } } catch {}
}
if (-not $python) { throw "No Python with fontTools found. Install it with:  python -m pip install fonttools" }
$script = Join-Path $repo "scripts\daily_update.cmd"

# conhost --headless runs it with no window. "call" is needed: without it the script did not run under conhost.
# Task Scheduler then reports success even if the script fails, so check output\daily.log for FAILED.
$sys = Join-Path $env:SystemRoot "System32"
$action = New-ScheduledTaskAction -Execute "$sys\conhost.exe" -Argument "--headless $sys\cmd.exe /d /c call `"$script`" `"$python`"" -WorkingDirectory $repo
$trigger = New-ScheduledTaskTrigger -Daily -At 9:00PM
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 15)
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive

Register-ScheduledTask -TaskName "GitHub profile daily update" -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Description "Refresh the camp ledger and rebuild the GitHub profile artwork, then push if anything changed." -Force | Out-Null

Write-Host "Registered 'GitHub profile daily update' (daily at 9:00 PM)."
Write-Host "Python: $python"
Write-Host "Run it now to test:  Start-ScheduledTask -TaskName 'GitHub profile daily update'"
Write-Host "Log: $repo\output\daily.log"
