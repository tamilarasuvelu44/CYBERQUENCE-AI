# Restores a backup into the running compose database (REPLACES current data):  .\scripts\restore.ps1 backups\cyberquence-XXXX.dump
param([Parameter(Mandatory = $true)][string]$File)
$ErrorActionPreference = "Stop"
if (-not (Test-Path $File)) { throw "File not found: $File" }
$confirm = Read-Host "This will REPLACE the current database. Type RESTORE to continue"
if ($confirm -ne "RESTORE") { throw "Cancelled" }
docker compose cp $File db:/tmp/restore.dump
docker compose exec -T db sh -c "pg_restore -U cq -d cyberquence --clean --if-exists /tmp/restore.dump"
docker compose exec -T db rm -f /tmp/restore.dump
Write-Host "Restore complete. Restart the app: docker compose restart app"
