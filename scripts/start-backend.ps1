$ErrorActionPreference = "Stop"
$port = 8000

Write-Output "Checking backend port $port."
$listener = Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue |
    Select-Object -First 1

if ($listener) {
    try {
        $health = Invoke-RestMethod -Uri "http://127.0.0.1:$port/api/health" -TimeoutSec 3
        if ($health.status -eq "ok") {
            Write-Output "Backend is already healthy on port $port."
            exit 0
        }
    }
    catch {
        $listenerPid = $listener.OwningProcess
        Write-Error "Port $port is occupied by process $listenerPid, but the backend health check failed. Stop that process or free the port."
        exit 1
    }

    $listenerPid = $listener.OwningProcess
    Write-Error "Port $port is occupied by process $listenerPid, but it is not serving the expected backend."
    exit 1
}

Write-Output "Starting backend on port $port."
Set-Location (Join-Path $PSScriptRoot "..\backend")
& .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port $port
exit $LASTEXITCODE
