# Local development launcher for OpsTwin AI (Lab Services + Backend + Worker + Frontend)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Py = Join-Path $Root "backend\.venv\Scripts\python.exe"

Write-Host "Starting OpsTwin Isolated Lab Services (9101, 9102, 9103)..."
$LabProc = Start-Process -FilePath $Py -ArgumentList "-m", "lab_services.run_all" -WorkingDirectory $Root -PassThru

Write-Host "Starting OpsTwin FastAPI Backend (8000)..."
$ApiProc = Start-Process -FilePath $Py -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000" -WorkingDirectory (Join-Path $Root "backend") -PassThru

Write-Host "Starting OpsTwin Background Worker..."
$WorkerProc = Start-Process -FilePath $Py -ArgumentList "-m", "app.worker" -WorkingDirectory (Join-Path $Root "backend") -PassThru

Write-Host "Starting OpsTwin Next.js Frontend (3000)..."
$UiProc = Start-Process -FilePath "npm.cmd" -ArgumentList "run", "dev" -WorkingDirectory (Join-Path $Root "frontend") -PassThru

Write-Host "All services started. Press Enter to stop all processes."
Read-Host | Out-Null

foreach ($p in @($UiProc, $WorkerProc, $ApiProc, $LabProc)) {
    if ($p -and !$p.HasExited) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }
}
