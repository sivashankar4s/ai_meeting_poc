# Starts the POC natively (no Docker). Services already listening are left alone.
$root = Split-Path $PSScriptRoot -Parent
$logs = Join-Path $root ".local\logs"
New-Item -ItemType Directory -Force $logs | Out-Null

# Some terminals pass a variable twice with different casing (e.g. WINDIR and windir), which makes
# Start-Process fail in Windows PowerShell 5.1. Keep one of each; this affects only this script.
cmd /c set | Where-Object { $_ -match '^[^=]+=' } | ForEach-Object { $_.Split('=', 2)[0] } |
    Group-Object { $_.ToUpperInvariant() } | Where-Object Count -gt 1 | ForEach-Object {
        $name = $_.Group[0]
        $value = [Environment]::GetEnvironmentVariable($name)
        foreach ($copy in $_.Group) { [Environment]::SetEnvironmentVariable($copy, $null) }
        [Environment]::SetEnvironmentVariable($name, $value)
    }

function Test-Port($port) { [bool](Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue) }

function Start-Service-Hidden($name, $port, $exe, $arguments, $dir) {
    if (Test-Port $port) { Write-Host "$name already running on port $port"; return }
    Start-Process $exe -ArgumentList $arguments -WorkingDirectory $dir -WindowStyle Hidden `
        -RedirectStandardOutput "$logs\$name.log" -RedirectStandardError "$logs\$name.err.log"
    for ($i = 0; $i -lt 60 -and -not (Test-Port $port); $i++) { Start-Sleep -Milliseconds 500 }
    if (Test-Port $port) { Write-Host "$name started on port $port" }
    else { Write-Host "$name FAILED to start; see $logs\$name.err.log" }
}

if (Test-Port 5433) { Write-Host "postgres already running on port 5433" }
else {
    & "C:\Program Files\PostgreSQL\16\bin\pg_ctl.exe" -D "$root\.local\pgdata" -o "-p 5433 -c listen_addresses=127.0.0.1" -l "$root\.local\pg.log" start
}

$python = "$root\backend\.venv\Scripts\python.exe"
Start-Service-Hidden "livekit" 7880 "$root\.local\livekit\livekit-server.exe" "--dev --bind 127.0.0.1" $root
Start-Service-Hidden "api" 8000 $python "-m uvicorn app.asgi:app --host 127.0.0.1 --port 8000" "$root\backend"
Start-Service-Hidden "agent" 8081 $python "-m app.agents.worker start" "$root\backend"
Start-Service-Hidden "frontend" 5173 "node.exe" "node_modules\vite\bin\vite.js" "$root\frontend"
Write-Host "Open http://127.0.0.1:5173"
