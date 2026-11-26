param(
    [switch]$NoWait = $false
)

# ==============================================================================
# SmartQMS — Windows Full-Stack Startup & Process Orchestrator
# ==============================================================================

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  Starting SmartQMS: E-Commerce Quality Management Suite" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

$env:NO_PROXY = "127.0.0.1,localhost"
$env:no_proxy = "127.0.0.1,localhost"

$root = Split-Path -Parent $PSScriptRoot
$backendDir = Join-Path $root "backend"
$frontendDir = Join-Path $root "frontend"
$venvDir = Join-Path $root "venv"
$pythonExe = Join-Path $venvDir "Scripts\python.exe"

# -------------------------------------------------------------
# Function: Free Port (Displays PID before stopping)
# -------------------------------------------------------------
function Free-Port([int]$port) {
    $conns = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if ($conns) {
        foreach ($conn in $conns) {
            $procId = $conn.OwningProcess
            if ($procId -gt 0) {
                try {
                    $proc = Get-Process -Id $procId -ErrorAction SilentlyContinue
                    $procName = if ($proc) { $proc.ProcessName } else { "Unknown" }
                    Write-Host "[!] Port $port is in use by PID $procId ($procName)." -ForegroundColor Yellow
                    Write-Host "    Showing PID before terminating: PID=$procId" -ForegroundColor Yellow
                    Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
                    Write-Host "    [OK] Process PID $procId terminated to free port $port." -ForegroundColor Green
                } catch {
                    Write-Host "    [WARN] Unable to terminate PID $($procId): $_" -ForegroundColor DarkYellow
                }
            }
        }
        Start-Sleep -Milliseconds 600
    } else {
        Write-Host "    Port $port is free." -ForegroundColor DarkGray
    }
}

# -------------------------------------------------------------
# 1. Free ports 8000 and 5173
# -------------------------------------------------------------
Write-Host "`n[1/6] Checking and freeing ports 8000 & 5173..." -ForegroundColor Yellow
Free-Port 8000
Free-Port 5173

# -------------------------------------------------------------
# 2. Check System Runtimes (Python & Node.js)
# -------------------------------------------------------------
Write-Host "`n[2/6] Verifying system runtimes..." -ForegroundColor Yellow
$pyVerOutput = & python --version 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERROR] Python 3.10+ is required but 'python' was not found in PATH." -ForegroundColor Red
    exit 1
}
Write-Host "    Python: $pyVerOutput" -ForegroundColor DarkGray

$nodeVerOutput = & node --version 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERROR] Node.js 18+ is required but 'node' was not found in PATH." -ForegroundColor Red
    exit 1
}
Write-Host "    Node.js: $nodeVerOutput" -ForegroundColor DarkGray

# -------------------------------------------------------------
# 3. Virtual Environment & Dependencies
# -------------------------------------------------------------
Write-Host "`n[3/6] Verifying virtual environment and dependencies..." -ForegroundColor Yellow
if (-not (Test-Path $pythonExe)) {
    Write-Host "    Creating virtual environment at $venvDir..." -ForegroundColor DarkYellow
    & python -m venv $venvDir
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[ERROR] Failed to create virtual environment." -ForegroundColor Red
        exit 1
    }
    Write-Host "    Installing backend dependencies from requirements.txt..." -ForegroundColor DarkYellow
    & $pythonExe -m pip install --upgrade pip
    & $pythonExe -m pip install -r (Join-Path $root "requirements.txt")
}

$feNodeModules = Join-Path $frontendDir "node_modules"
if (-not (Test-Path $feNodeModules)) {
    Write-Host "    Installing frontend npm dependencies..." -ForegroundColor DarkYellow
    Push-Location $frontendDir
    try {
        npm install
    } finally {
        Pop-Location
    }
}

# -------------------------------------------------------------
# 4. Database Verification & Auto-Creation / Seeding
# -------------------------------------------------------------
Write-Host "`n[4/6] Verifying database schema & baseline seed..." -ForegroundColor Yellow
Push-Location $backendDir
try {
    & $pythonExe -c "from app.database.init_db import init_db; init_db(drop_all=False); print('[OK] Database schema verified and seeded.')"
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[ERROR] Failed to initialize database." -ForegroundColor Red
        exit 1
    }
} finally {
    Pop-Location
}

# -------------------------------------------------------------
# 5. Launch Backend and Frontend
# -------------------------------------------------------------
Write-Host "`n[5/6] Launching FastAPI Backend & Vite Frontend..." -ForegroundColor Yellow
$backendProc = Start-Process -FilePath $pythonExe -ArgumentList "-m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload" -WorkingDirectory $backendDir -PassThru
$frontendProc = Start-Process -FilePath "cmd.exe" -ArgumentList "/c npm run dev" -WorkingDirectory $frontendDir -PassThru

# -------------------------------------------------------------
# 6. Wait Until Both Servers Answer
# -------------------------------------------------------------
Write-Host "`n[6/6] Waiting for services to become responsive..." -ForegroundColor Yellow

$backendReady = $false
$frontendReady = $false
$maxRetries = 40

for ($i = 1; $i -le $maxRetries; $i++) {
    if (-not $backendReady) {
        try {
            $resp = Invoke-WebRequest -Uri "http://127.0.0.1:8000/docs" -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
            if ($resp.StatusCode -eq 200) {
                $backendReady = $true
                Write-Host "    [OK] FastAPI Backend is live on http://127.0.0.1:8000/docs (Attempt $i)" -ForegroundColor Green
            }
        } catch {
            # Still booting
        }
    }

    if (-not $frontendReady) {
        try {
            $resp = Invoke-WebRequest -Uri "http://127.0.0.1:5173/" -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
            if ($resp.StatusCode -eq 200) {
                $frontendReady = $true
                Write-Host "    [OK] Vite Frontend is live on http://127.0.0.1:5173/ (Attempt $i)" -ForegroundColor Green
            }
        } catch {
            # Still booting
        }
    }

    if ($backendReady -and $frontendReady) {
        break
    }
    Start-Sleep -Milliseconds 750
}

if (-not $backendReady -or -not $frontendReady) {
    Write-Host "[WARN] One or more services did not answer within the timeout period." -ForegroundColor Yellow
    if (-not $backendReady) { Write-Host "    - Backend (http://127.0.0.1:8000/) not responding" -ForegroundColor Red }
    if (-not $frontendReady) { Write-Host "    - Frontend (http://127.0.0.1:5173/) not responding" -ForegroundColor Red }
} else {
    Write-Host "`n==========================================================" -ForegroundColor Green
    Write-Host "  SmartQMS Services Started Successfully!" -ForegroundColor Green
    Write-Host "  Web Application:   http://127.0.0.1:5173/" -ForegroundColor White
    Write-Host "  API Backend:       http://127.0.0.1:8000/" -ForegroundColor White
    Write-Host "  API Documentation: http://127.0.0.1:8000/docs" -ForegroundColor White
    Write-Host "==========================================================" -ForegroundColor Green
}

if (-not $NoWait -and -not $env:SMART_QMS_NO_WAIT) {
    Write-Host "Services running in background (Backend PID: $($backendProc.Id), Frontend PID: $($frontendProc.Id))." -ForegroundColor Gray
    Write-Host "Press Ctrl+C to terminate both servers..." -ForegroundColor Cyan
    try {
        Wait-Process -Id $backendProc.Id, $frontendProc.Id
    } finally {
        Write-Host "`nShutting down SmartQMS services..." -ForegroundColor Yellow
        Stop-Process -Id $backendProc.Id -ErrorAction SilentlyContinue
        Stop-Process -Id $frontendProc.Id -ErrorAction SilentlyContinue
    }
} else {
    Write-Host "Services running in background (Backend PID: $($backendProc.Id), Frontend PID: $($frontendProc.Id))." -ForegroundColor Green
}
