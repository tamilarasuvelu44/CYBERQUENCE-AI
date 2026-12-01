# Backs up the Postgres database from docker compose. Run from the project root:  .\scripts\backup.ps1
$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force -Path backups | Out-Null
$name = "cyberquence-$(Get-Date -Format 'yyyyMMdd-HHmmss').dump"
docker compose exec -T db sh -c "pg_dump -U cq -Fc cyberquence -f /tmp/cq.dump"
docker compose cp db:/tmp/cq.dump "backups/$name"     # copy as a file: piping binary through PowerShell corrupts it
docker compose exec -T db rm -f /tmp/cq.dump
Write-Host "Backup written to backups\$name"
