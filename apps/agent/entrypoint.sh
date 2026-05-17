#!/bin/sh
set -e

# Ensure required directories exist
mkdir -p /app/data /app/papers /app/migrations

# Run migrations if database doesn't exist or is empty
if [ ! -f /app/data/keep_reading.db ]; then
    echo "[entrypoint] Creating new database..."
fi

exec python main.py "$@"
