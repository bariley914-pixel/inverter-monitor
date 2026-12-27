# Installs or updates Inverter Monitor on Windows for the current user. No admin needed.
# Usage: powershell -ExecutionPolicy Bypass -File install.ps1 -Name "Shop"
param([string]$Name)
$ErrorActionPreference = 'Stop'
$dest = Join-Path $env:USERPROFILE 'inverter-monitor'
$venv = Join-Path $env:USERPROFILE '.venvs\inverter-monitor'
$task = 'Inverter Monitor'
if (-not (Test-Path "$venv\Scripts\pythonw.exe")) { python -m venv $venv; if ($LASTEXITCODE) { throw 'Could not create the Python environment' } }
& "$venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r "$PSScriptRoot\requirements.txt"
if ($LASTEXITCODE) { throw 'pip failed' }
if (Get-ScheduledTask -TaskName $task -ErrorAction SilentlyContinue) { Stop-ScheduledTask -TaskName $task; Start-Sleep 2 }
New-Item -ItemType Directory -Force "$dest\web" | Out-Null
Copy-Item "$PSScriptRoot\app.py" $dest -Force
Copy-Item "$PSScriptRoot\web\*" "$dest\web" -Force
if ($Name) { & "$venv\Scripts\python.exe" "$dest\app.py" --set-name $Name; if ($LASTEXITCODE) { throw 'Could not save the name' } }
$me = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$action = New-ScheduledTaskAction -Execute "$venv\Scripts\pythonw.exe" -Argument "`"$dest\app.py`"" -WorkingDirectory $dest
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $me
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 99 -RestartInterval (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName $task -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
Start-ScheduledTask -TaskName $task
Start-Sleep 4
(Invoke-RestMethod 'http://127.0.0.1:8790/api/status').units[0] | Format-List name, online, error, vbat, vin
