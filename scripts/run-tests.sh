#!/usr/bin/env bash
# ==============================================================================
# SmartQMS — Unix/Linux/macOS Automated Test & Build Suite Runner
# ==============================================================================
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

PYTEST_BIN="$ROOT_DIR/venv/bin/pytest"
if [ ! -f "$PYTEST_BIN" ]; then
    PYTEST_BIN="pytest"
fi

echo "=========================================================="
echo "  Running SmartQMS Full Test & Build Suite"
echo "=========================================================="

echo ""
echo "[1/2] Running Backend Automated Tests..."
cd "$BACKEND_DIR"
"$PYTEST_BIN" -v --disable-warnings tests/
echo "[PASS] All Backend Tests Passed!"

echo ""
echo "[2/2] Running Frontend TypeScript Check & Build..."
cd "$FRONTEND_DIR"
npm run build
echo "[PASS] Frontend Production Build Succeeded!"

echo ""
echo "=========================================================="
echo "  All SmartQMS Quality Checks Passed Successfully!"
echo "=========================================================="

