Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = $PSScriptRoot
Set-Location $RepoRoot

Write-Host ""
Write-Host "============================================="
Write-Host "  NEERNETRA - Maritime Oil Spill Intelligence"
Write-Host "============================================="
Write-Host ""

# --------------------------------------------------------------------- #
# 1. Locate a usable Python interpreter
# --------------------------------------------------------------------- #
$Python = $null
foreach ($cand in @("python3.11", "python3", "python", "py")) {
    if (Get-Command $cand -ErrorAction SilentlyContinue) {
        $Python = (Get-Command $cand).Source
        break
    }
}
if (-not $Python) {
    $storePath = "$env:LOCALAPPDATA\Microsoft\WindowsApps\python3.11.exe"
    if (Test-Path $storePath) { $Python = $storePath }
}
if (-not $Python) {
    Write-Host "[ERROR] Python 3.11 not found. Install it or edit run.ps1." -ForegroundColor Red
    exit 1
}

# --------------------------------------------------------------------- #
# 2. Install dependencies once (if missing)
# --------------------------------------------------------------------- #
& $Python -c "import fastapi, uvicorn, sqlalchemy, shapely, pydantic_settings" 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host "[1/3] Installing backend dependencies..."
    & $Python -m pip install -r "$RepoRoot\backend\requirements.txt"
}

if (-not (Test-Path "$RepoRoot\frontend\node_modules")) {
    Write-Host "[1/3] Installing frontend dependencies..."
    Push-Location "$RepoRoot\frontend"
    try { & npm install } finally { Pop-Location }
}

# --------------------------------------------------------------------- #
# 3. Start the backend (uvicorn) in the background
# --------------------------------------------------------------------- #
$env:PYTHONPATH = $RepoRoot

$backendLog  = Join-Path $env:TEMP "neernetra-backend.log"
$backendErr  = Join-Path $env:TEMP "neernetra-backend-err.log"
$StartedBackend = $false

try {
    Write-Host "[2/3] Starting backend on http://127.0.0.1:8000 ..."
    $Backend = Start-Process -FilePath $Python `
        -ArgumentList @("-m", "uvicorn", "backend.app.main:app", "--host", "127.0.0.1", "--port", "8000") `
        -WorkingDirectory $RepoRoot -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput $backendLog -RedirectStandardError $backendErr
    $StartedBackend = $true

    $healthy = $false
    for ($i = 0; $i -lt 60; $i++) {
        Start-Sleep -Seconds 1
        if ($Backend.HasExited) { break }
        try {
            $resp = Invoke-RestMethod "http://127.0.0.1:8000/health" -TimeoutSec 2
            if ($resp.status -eq "ok") { $healthy = $true; break }
        } catch { }
    }

    if (-not $healthy) {
        Write-Host "[WARN] Backend health check failed. A server on :8000 may already be running."
        Write-Host "       Logs: $backendLog and $backendErr"
    } else {
        Write-Host "       Backend OK - API docs at http://127.0.0.1:8000/docs"
    }

    # ----------------------------------------------------------------- #
    # 4. Start the frontend (Vite dev server) - keeps this terminal open
    # ----------------------------------------------------------------- #
    Write-Host "[3/3] Starting frontend on http://localhost:5173 ..."
    Start-Sleep -Seconds 1
    Start-Process "http://localhost:5173"
    Push-Location "$RepoRoot\frontend"
    & npm run dev
}
finally {
    Pop-Location
    if ($StartedBackend -and -not $Backend.HasExited) {
        Stop-Process -Id $Backend.Id -Force
    }
    Write-Host ""
    Write-Host "NEERNETRA stopped. See you next time!"
    Write-Host ""
}