#!/bin/sh
set -e

echo "Waiting for PostgreSQL..."
for i in $(seq 1 30); do
  if python -c "import socket; socket.getaddrinfo('postgres', 5432)" 2>/dev/null; then
    echo "PostgreSQL is reachable."
    break
  fi
  if [ "$i" -eq 30 ]; then
    echo "PostgreSQL DNS not available after 60s"
    exit 1
  fi
  sleep 2
done

echo "Running database migrations..."
for i in $(seq 1 10); do
  if alembic upgrade head; then
    break
  fi
  if [ "$i" -eq 10 ]; then
    echo "Alembic migrations failed after retries"
    exit 1
  fi
  echo "Migration attempt $i failed, retrying in 3s..."
  sleep 3
done

echo "Starting API server..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
