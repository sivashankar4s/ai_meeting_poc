# Stops what start.ps1 started. Only this project's PostgreSQL instance is stopped.
$root = Split-Path $PSScriptRoot -Parent
foreach ($port in 5173, 8081, 8000, 7880) {
    Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty OwningProcess -Unique |
        ForEach-Object { taskkill /F /T /PID $_ | Out-Null; Write-Host "stopped port $port" }
}
& "C:\Program Files\PostgreSQL\16\bin\pg_ctl.exe" -D "$root\.local\pgdata" stop
