#!/usr/bin/env bash
# ==============================================================================
# SmartQMS — Unix/Linux/macOS Full-Stack Startup Script
# ==============================================================================
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

# Check Python virtual environment
PYTHON_BIN="$ROOT_DIR/venv/bin/python"
if [ ! -f "$PYTHON_BIN" ]; then
    PYTHON_BIN="python3"
fi

echo "=========================================================="
echo "  Starting SmartQMS: E-Commerce Quality Management Suite"
echo "=========================================================="

echo "[1/3] Verifying database..."
(cd "$BACKEND_DIR" && "$PYTHON_BIN" -c "import app.database.init_db; print('[OK] Database initialized and verified.')")

echo "[2/3] Launching FastAPI Backend on http://127.0.0.1:8000..."
(cd "$BACKEND_DIR" && "$PYTHON_BIN" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload) &
BACKEND_PID=$!

sleep 2

echo "[3/3] Launching Vite Frontend on http://127.0.0.1:5173..."
(cd "$FRONTEND_DIR" && npm run dev) &
FRONTEND_PID=$!

echo ""
echo "=========================================================="
echo "  SmartQMS Services Started Successfully!"
echo "  Web Application:   http://127.0.0.1:5173/"
echo "  API Backend:       http://127.0.0.1:8000/"
echo "  API Documentation: http://127.0.0.1:8000/docs"
echo "=========================================================="
echo "Running background processes (Backend: $BACKEND_PID, Frontend: $FRONTEND_PID)."
echo "Press Ctrl+C to terminate both servers..."

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null || true; echo 'Services stopped.'" EXIT
wait

