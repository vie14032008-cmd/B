param(
    [ValidateSet("embedded", "distributed")]
    [string]$Mode = "embedded"
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"

$env:PYTHONPYCACHEPREFIX = "D:\antigravity\.cache\pycache"
$env:PYTHONPATH = $RepoRoot
$env:SERVICE_MODE = $Mode

if ($Mode -eq "embedded") {
    Write-Host "Starting QT06 API Gateway in EMBEDDED mode on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
    Push-Location (Join-Path $RepoRoot "services\api-gateway")
    try {
        & $VenvPython -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
    } finally {
        Pop-Location
    }
} else {
    Write-Host "Starting all 5 QT06 Microservices in DISTRIBUTED mode ..." -ForegroundColor Cyan
    $procs = @()
    $services = @(
        @{ Name = "ingestion-service"; Dir = "services\ingestion-service"; Port = 8001 },
        @{ Name = "clo-engine-service"; Dir = "services\clo-engine-service"; Port = 8002 },
        @{ Name = "export-service"; Dir = "services\export-service"; Port = 8003 },
        @{ Name = "agent-service"; Dir = "services\agent-service"; Port = 8004 },
        @{ Name = "api-gateway"; Dir = "services\api-gateway"; Port = 8000 }
    )
    try {
        foreach ($svc in $services) {
            $workdir = Join-Path $RepoRoot $svc.Dir
            $p = Start-Process -FilePath $VenvPython -ArgumentList "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "$($svc.Port)" -WorkingDirectory $workdir -PassThru
            $procs += $p
            Write-Host "  Started $($svc.Name) on port $($svc.Port) (PID $($p.Id))" -ForegroundColor Green
        }
        Write-Host "All services running. Press Ctrl+C to stop." -ForegroundColor Yellow
        Wait-Process -Id $procs[0].Id
    } finally {
        foreach ($p in $procs) {
            if (!$p.HasExited) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }
        }
    }
}
