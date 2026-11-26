# ==============================================================================
# SmartQMS — Live Service Verification Probe
# Starts services, probes all new and existing endpoints & frontend, then shuts down.
# ==============================================================================

$root = Split-Path -Parent $PSScriptRoot
$env:NO_PROXY = "127.0.0.1,localhost"

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  Starting SmartQMS for Live Verification" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

# 1. Start services with -NoWait
& (Join-Path $PSScriptRoot "start-all.ps1") -NoWait

Start-Sleep -Seconds 2

# 2. Probe Endpoints
Write-Host "`n--- Probing Live Endpoints ---" -ForegroundColor Yellow

$results = @{}

# A. Ledger Head
try {
    $r = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/ledger/head" -Headers @{"X-User"="admin"; "X-Role"="Administrator"} -TimeoutSec 5
    Write-Host "[PASS] GET /api/ledger/head: Total Entries = $($r.total_entries), Head = $($r.head_hash.Substring(0,16))..." -ForegroundColor Green
    $results["ledger_head"] = $true
} catch {
    Write-Host "[FAIL] GET /api/ledger/head: $_" -ForegroundColor Red
    $results["ledger_head"] = $false
}

# B. Ledger Verify
try {
    $r = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/ledger/verify" -Headers @{"X-User"="admin"; "X-Role"="Administrator"} -TimeoutSec 5
    Write-Host "[PASS] GET /api/ledger/verify: Valid = $($r.valid), Checked = $($r.entries_checked)" -ForegroundColor Green
    $results["ledger_verify"] = $true
} catch {
    Write-Host "[FAIL] GET /api/ledger/verify: $_" -ForegroundColor Red
    $results["ledger_verify"] = $false
}

# C. Tamper Demo
try {
    $r = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/ledger/tamper-demo" -Method Post -Headers @{"X-User"="admin"; "X-Role"="Administrator"} -TimeoutSec 5
    Write-Host "[PASS] POST /api/ledger/tamper-demo: Status = $($r.status), Untouched = $($r.real_database_untouched), Tampered ID = $($r.tampered_entry_id)" -ForegroundColor Green
    $results["tamper_demo"] = $true
} catch {
    Write-Host "[FAIL] POST /api/ledger/tamper-demo: $_" -ForegroundColor Red
    $results["tamper_demo"] = $false
}

# D. Inbox CEO
try {
    $r = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/inbox/actions" -Headers @{"X-User"="ceo_alice"; "X-Role"="CEO"} -TimeoutSec 5
    Write-Host "[PASS] GET /api/inbox/actions (CEO): Actions Count = $($r.total_count), Role = $($r.role), First Action = '$($r.actions[0].title)'" -ForegroundColor Green
    $results["inbox_ceo"] = $true
} catch {
    Write-Host "[FAIL] GET /api/inbox/actions (CEO): $_" -ForegroundColor Red
    $results["inbox_ceo"] = $false
}

# E. Inbox BA Team
try {
    $r = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/inbox/actions" -Headers @{"X-User"="ba_sarah"; "X-Role"="BA Team"} -TimeoutSec 5
    Write-Host "[PASS] GET /api/inbox/actions (BA Team): Actions Count = $($r.total_count), Role = $($r.role), First Action = '$($r.actions[0].title)'" -ForegroundColor Green
    $results["inbox_ba"] = $true
} catch {
    Write-Host "[FAIL] GET /api/inbox/actions (BA Team): $_" -ForegroundColor Red
    $results["inbox_ba"] = $false
}

# F. Release Passport
try {
    $r = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/releases/1/passport" -Headers @{"X-User"="admin"; "X-Role"="Administrator"} -TimeoutSec 5
    Write-Host "[PASS] GET /api/releases/1/passport: Passport ID = $($r.passport_id), Status = $($r.ledger_verification_status), Head Hash = $($r.ledger_head_hash.Substring(0,16))..." -ForegroundColor Green
    $results["passport"] = $true
} catch {
    Write-Host "[FAIL] GET /api/releases/1/passport: $_" -ForegroundColor Red
    $results["passport"] = $false
}

# G. Phase 2 Quality Factors
try {
    $r = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/quality-plans/factors" -Headers @{"X-User"="admin"; "X-Role"="Administrator"} -TimeoutSec 5
    Write-Host "[PASS] GET /api/quality-plans/factors: Total Factors = $($r.factors_count), Sum Weights = $($r.total_weight_percentage), Top Factor = '$($r.factors[0].mccall_factor)' ($($r.factors[0].weight_percentage))" -ForegroundColor Green
    $results["quality_factors"] = $true
} catch {
    Write-Host "[FAIL] GET /api/quality-plans/factors: $_" -ForegroundColor Red
    $results["quality_factors"] = $false
}

# H. Phase 2 Quality Objectives
try {
    $r = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/quality-plans/objectives" -Headers @{"X-User"="admin"; "X-Role"="Administrator"} -TimeoutSec 5
    Write-Host "[PASS] GET /api/quality-plans/objectives: Total Objectives = $($r.Count), First QMS ID = $($r[0].qms_id), Title = '$($r[0].title)'" -ForegroundColor Green
    $results["quality_objectives"] = $true
} catch {
    Write-Host "[FAIL] GET /api/quality-plans/objectives: $_" -ForegroundColor Red
    $results["quality_objectives"] = $false
}

# I. Phase 2 Current Quality Assurance Plan
try {
    $r = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/quality-plans/current" -Headers @{"X-User"="admin"; "X-Role"="Administrator"} -TimeoutSec 5
    Write-Host "[PASS] GET /api/quality-plans/current: Plan QMS ID = $($r.qms_id), Version = $($r.version), Status = $($r.status), Approved By = $($r.approved_by_name)" -ForegroundColor Green
    $results["qa_plan"] = $true
} catch {
    Write-Host "[FAIL] GET /api/quality-plans/current: $_" -ForegroundColor Red
    $results["qa_plan"] = $false
}

# J. Phase 3 RDM Elicitation Guidelines Library
try {
    $r = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/rdm/guidelines" -Headers @{"X-User"="david_pm"; "X-Role"="Project Manager"} -TimeoutSec 5
    Write-Host "[PASS] GET /api/rdm/guidelines: Guidelines Count = $($r.Count), First Technique = '$($r[0].id)' ($($r[0].name))" -ForegroundColor Green
    $results["rdm_guidelines"] = $true
} catch {
    Write-Host "[FAIL] GET /api/rdm/guidelines: $_" -ForegroundColor Red
    $results["rdm_guidelines"] = $false
}

# K. Phase 3 RDM Providers Registry
try {
    $r = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/rdm/1/providers" -Headers @{"X-User"="david_pm"; "X-Role"="Project Manager"} -TimeoutSec 5
    Write-Host "[PASS] GET /api/rdm/1/providers: Providers Count = $($r.Count), First Provider = '$($r[0].name)' ($($r[0].qms_id), $($r[0].location))" -ForegroundColor Green
    $results["rdm_providers"] = $true
} catch {
    Write-Host "[FAIL] GET /api/rdm/1/providers: $_" -ForegroundColor Red
    $results["rdm_providers"] = $false
}

# L. Phase 3 RDM Elicitation Sessions
try {
    $r = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/rdm/1/elicitation-sessions" -Headers @{"X-User"="david_pm"; "X-Role"="Project Manager"} -TimeoutSec 5
    Write-Host "[PASS] GET /api/rdm/1/elicitation-sessions: Sessions Count = $($r.Count), First Session = '$($r[0].session_code)' ($($r[0].qms_id))" -ForegroundColor Green
    $results["rdm_sessions"] = $true
} catch {
    Write-Host "[FAIL] GET /api/rdm/1/elicitation-sessions: $_" -ForegroundColor Red
    $results["rdm_sessions"] = $false
}

# M. Phase 3 Pre-Baseline Coverage Warnings
try {
    $r = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/rdm/1/baseline-coverage-warnings" -Headers @{"X-User"="david_pm"; "X-Role"="Project Manager"} -TimeoutSec 5
    Write-Host "[PASS] GET /api/rdm/1/baseline-coverage-warnings: Has Warnings = $($r.has_warnings), Unconsulted Providers = $($r.unconsulted_mandatory_providers.Count), Total Warnings = $($r.warnings.Count)" -ForegroundColor Green
    $results["rdm_coverage_warnings"] = $true
} catch {
    Write-Host "[FAIL] GET /api/rdm/1/baseline-coverage-warnings: $_" -ForegroundColor Red
    $results["rdm_coverage_warnings"] = $false
}

# N. Phase 3 Interactive Requirement Dependency Map
try {
    $r = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/rdm/1/dependency-map" -Headers @{"X-User"="david_pm"; "X-Role"="Project Manager"} -TimeoutSec 5
    Write-Host "[PASS] GET /api/rdm/1/dependency-map: Total Nodes = $($r.total_nodes), Total Edges = $($r.total_edges)" -ForegroundColor Green
    $results["rdm_dependency_map"] = $true
} catch {
    Write-Host "[FAIL] GET /api/rdm/1/dependency-map: $_" -ForegroundColor Red
    $results["rdm_dependency_map"] = $false
}

# O. Signature Add-on 3 Linter Rules Catalog
try {
    $r = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/rdm/linter/rules" -Headers @{"X-User"="lead_ba_priya"; "X-Role"="BA Team"} -TimeoutSec 5
    Write-Host "[PASS] GET /api/rdm/linter/rules: Total Rules = $($r.Count), First Rule = '$($r[0].name)' ($($r[0].rule_id))" -ForegroundColor Green
    $results["linter_rules"] = $true
} catch {
    Write-Host "[FAIL] GET /api/rdm/linter/rules: $_" -ForegroundColor Red
    $results["linter_rules"] = $false
}

# P. Signature Add-on 3 Conflict Candidates
try {
    $r = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/rdm/1/conflict-candidates" -Headers @{"X-User"="lead_ba_priya"; "X-Role"="BA Team"} -TimeoutSec 5
    Write-Host "[PASS] GET /api/rdm/1/conflict-candidates: Candidate Conflicts Count = $($r.Count)" -ForegroundColor Green
    $results["conflict_candidates"] = $true
} catch {
    Write-Host "[FAIL] GET /api/rdm/1/conflict-candidates: $_" -ForegroundColor Red
    $results["conflict_candidates"] = $false
}

# Q. Signature Add-on 3 Requirements Health Summary
try {
    $r = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/rdm/1/requirements-health" -Headers @{"X-User"="lead_ba_priya"; "X-Role"="BA Team"} -TimeoutSec 5
    Write-Host "[PASS] GET /api/rdm/1/requirements-health: Avg Clarity = $($r.average_clarity_score), Below 70 Threshold = $($r.share_below_threshold_percent)%, Open Candidates = $($r.open_conflict_candidates_count)" -ForegroundColor Green
    $results["requirements_health"] = $true
} catch {
    Write-Host "[FAIL] GET /api/rdm/1/requirements-health: $_" -ForegroundColor Red
    $results["requirements_health"] = $false
}

# S. Phase 4 Review Procedure Metrics
try {
    $r = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/reviews/procedure-metrics?project_id=1" -Headers @{"X-User"="sarah_pm"; "X-Role"="Project Manager"} -TimeoutSec 5
    Write-Host "[PASS] GET /api/reviews/procedure-metrics: Total Reviews = $($r.total_reviews), Total Findings = $($r.total_findings_count), Effectiveness = $($r.review_effectiveness)%" -ForegroundColor Green
    $results["review_procedure_metrics"] = $true
} catch {
    Write-Host "[FAIL] GET /api/reviews/procedure-metrics: $_" -ForegroundColor Red
    $results["review_procedure_metrics"] = $false
}

# T. Phase 4 Stage C Documents
try {
    $r = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/rdm/1/stage-c-documents" -Headers @{"X-User"="sarah_pm"; "X-Role"="Project Manager"} -TimeoutSec 5
    Write-Host "[PASS] GET /api/rdm/1/stage-c-documents: Attached Docs = $($r.Count)" -ForegroundColor Green
    $results["stage_c_documents"] = $true
} catch {
    Write-Host "[FAIL] GET /api/rdm/1/stage-c-documents: $_" -ForegroundColor Red
    $results["stage_c_documents"] = $false
}

# U. Phase 4 CDO Estimations
try {
    $r = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/rdm/1/estimation" -Headers @{"X-User"="sarah_pm"; "X-Role"="Project Manager"} -TimeoutSec 5
    Write-Host "[PASS] GET /api/rdm/1/estimation: Estimations Count = $($r.Count)" -ForegroundColor Green
    $results["rdm_estimations"] = $true
} catch {
    Write-Host "[FAIL] GET /api/rdm/1/estimation: $_" -ForegroundColor Red
    $results["rdm_estimations"] = $false
}

# V. Backend Docs
try {
    $r = Invoke-WebRequest -Uri "http://127.0.0.1:8000/docs" -UseBasicParsing -TimeoutSec 5
    Write-Host "[PASS] GET http://127.0.0.1:8000/docs: Status Code = $($r.StatusCode)" -ForegroundColor Green
    $results["docs"] = $true
} catch {
    Write-Host "[FAIL] GET http://127.0.0.1:8000/docs: $_" -ForegroundColor Red
    $results["docs"] = $false
}

# P. Frontend Index
try {
    $r = Invoke-WebRequest -Uri "http://127.0.0.1:5173/" -UseBasicParsing -TimeoutSec 5
    Write-Host "[PASS] GET http://127.0.0.1:5173/: Status Code = $($r.StatusCode)" -ForegroundColor Green
    $results["frontend"] = $true
} catch {
    Write-Host "[FAIL] GET http://127.0.0.1:5173/: $_" -ForegroundColor Red
    $results["frontend"] = $false
}

# 3. Clean Shutdown of Services
Write-Host "`n--- Shutting Down Services & Verifying Free Ports ---" -ForegroundColor Yellow

function Terminate-Port([int]$port) {
    $conns = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if ($conns) {
        foreach ($conn in $conns) {
            $procId = $conn.OwningProcess
            if ($procId -gt 0) {
                Write-Host "Stopping PID $procId on port $port..." -ForegroundColor Yellow
                Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
            }
        }
    }
}

Terminate-Port 8000
Terminate-Port 5173
Start-Sleep -Seconds 1

$p8000 = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
$p5173 = Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue

if (-not $p8000 -and -not $p5173) {
    Write-Host "[PASS] Both ports 8000 and 5173 are cleanly released and free." -ForegroundColor Green
} else {
    Write-Host "[WARN] One or more ports still occupied: 8000=$([bool]$p8000), 5173=$([bool]$p5173)" -ForegroundColor Red
}

$allPassed = -not ($results.Values -contains $false)
if ($allPassed) {
    Write-Host "`n==========================================================" -ForegroundColor Green
    Write-Host "  ALL LIVE SERVICE CHECKS PASSED SUCCESSFULLY!" -ForegroundColor Green
    Write-Host "==========================================================" -ForegroundColor Green
    exit 0
} else {
    Write-Host "`n==========================================================" -ForegroundColor Red
    Write-Host "  SOME SERVICE CHECKS FAILED!" -ForegroundColor Red
    Write-Host "==========================================================" -ForegroundColor Red
    exit 1
}
