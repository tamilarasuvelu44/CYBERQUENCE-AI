#!/bin/sh
# Linux/macOS/cloud shell backup. Needs DATABASE_URL in the environment (plain postgresql:// form).
set -e
mkdir -p backups
pg_dump "$DATABASE_URL" -Fc -f "backups/cyberquence-$(date +%Y%m%d-%H%M%S).dump"
echo "Backup done"
