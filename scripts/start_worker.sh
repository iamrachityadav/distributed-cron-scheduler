#!/bin/bash
# Start Celery worker

echo "Starting Celery worker..."
cd "$(dirname "$0")/.."
celery -A app.tasks.celery_app worker --loglevel=info --concurrency=4