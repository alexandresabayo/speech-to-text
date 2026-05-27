#!/bin/bash
# Run API backend and UI frontend for the transcription app

set -euo pipefail

# Activate conda environment
source ~/conda/etc/profile.d/conda.sh
conda activate transcription

cleanup() {
    echo "Shutting down..."
    kill "$API_PID" "$UI_PID" 2>/dev/null
    wait "$API_PID" "$UI_PID" 2>/dev/null
    exit 0
}
trap cleanup SIGINT SIGTERM

echo "Starting API server on http://localhost:8000..."
uvicorn api.main:app --reload &
API_PID=$!

echo "Starting UI dev server on http://localhost:5173..."
npm run dev --prefix "$(dirname "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)")/ui" &
UI_PID=$!

echo "Both servers running. Press Ctrl+C to stop."
wait "$API_PID" "$UI_PID"