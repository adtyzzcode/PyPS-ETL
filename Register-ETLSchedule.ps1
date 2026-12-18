param(
    [string]$TaskName = "PyPS-ETL-DailyIngestion",
    [string]$TriggerTime = "08:00"
)

$scriptPath = (Resolve-Path ".\Invoke-ETLPipeline.ps1").Path
$workDir = (Get-Location).Path

$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$scriptPath`"" -WorkingDirectory $workDir
$trigger = New-ScheduledTaskTrigger -Daily -At $TriggerTime
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries

Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings -Force
Write-Host "[SUCCESS] Task '$TaskName' terjadwal setiap hari pukul $TriggerTime." -ForegroundColor Green
