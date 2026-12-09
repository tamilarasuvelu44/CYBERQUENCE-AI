$ErrorActionPreference = "Stop"
$port = 5173

Write-Output "Checking frontend port $port."
$listener = Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue |
    Select-Object -First 1

if ($listener) {
    try {
        $response = Invoke-WebRequest -Uri "http://127.0.0.1:$port/" -UseBasicParsing -TimeoutSec 3
        if ($response.StatusCode -eq 200) {
            Write-Output "Frontend is already responding on port $port."
            exit 0
        }
    }
    catch {
        $listenerPid = $listener.OwningProcess
        Write-Error "Port $port is occupied by process $listenerPid, but the frontend HTTP check failed. Stop that process or free the port."
        exit 1
    }

    $listenerPid = $listener.OwningProcess
    Write-Error "Port $port is occupied by process $listenerPid, but it did not return HTTP 200."
    exit 1
}

Write-Output "Starting frontend on port $port."
Set-Location (Join-Path $PSScriptRoot "..\frontend")
& npm run dev
exit $LASTEXITCODE
