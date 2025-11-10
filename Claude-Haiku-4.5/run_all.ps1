# Master orchestration script for upload progress enhancement evaluation (Windows PowerShell)
# Runs Project A (baseline), Project B (enhanced), and generates comparison report

$ErrorActionPreference = "Continue"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Upload Progress Enhancement Evaluation" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Step 1: Setup Project A
Write-Host "[1/5] Setting up Project A (Pre-Enhancement)..." -ForegroundColor Yellow
Push-Location Project_A_PreEnhancement_Upload
if (-not (Test-Path "venv")) {
    Write-Host "Creating virtual environment..."
    python -m venv venv
}
& ".\venv\Scripts\Activate.ps1"
pip install --upgrade pip 2>&1 | Out-Null
pip install -r requirements.txt 2>&1 | Out-Null
New-Item -ItemType Directory -Force -Path logs, results, "data/uploads" | Out-Null
Pop-Location
Write-Host "✓ Project A setup complete" -ForegroundColor Green
Write-Host ""

# Step 2: Setup Project B
Write-Host "[2/5] Setting up Project B (Post-Enhancement)..." -ForegroundColor Yellow
Push-Location Project_B_PostEnhancement_Upload
if (-not (Test-Path "venv")) {
    Write-Host "Creating virtual environment..."
    python -m venv venv
}
& ".\venv\Scripts\Activate.ps1"
pip install --upgrade pip 2>&1 | Out-Null
pip install -r requirements.txt 2>&1 | Out-Null
New-Item -ItemType Directory -Force -Path logs, results, "data/uploads" | Out-Null
Pop-Location
Write-Host "✓ Project B setup complete" -ForegroundColor Green
Write-Host ""

# Step 3: Run Project A tests
Write-Host "[3/5] Running Project A (Pre-Enhancement) tests..." -ForegroundColor Yellow
Push-Location Project_A_PreEnhancement_Upload
& ".\venv\Scripts\Activate.ps1"

# Start server in background
$serverProcess = Start-Process python -ArgumentList "src\app_pre.py" -RedirectStandardOutput "logs\server_pre.log" -RedirectStandardError "logs\server_pre_error.log" -NoNewWindow -PassThru
Start-Sleep -Seconds 2

# Run tests
Set-Location tests
python test_pre_upload.py 2>&1 | Tee-Object -FilePath ..\logs\test_pre.log
Set-Location ..

# Stop server
if ($null -ne $serverProcess) { Stop-Process -Id $serverProcess.Id -Force -ErrorAction SilentlyContinue }
Start-Sleep -Seconds 1

Pop-Location
Write-Host "✓ Project A tests complete" -ForegroundColor Green
Write-Host ""

# Step 4: Run Project B tests
Write-Host "[4/5] Running Project B (Post-Enhancement) tests..." -ForegroundColor Yellow
Push-Location Project_B_PostEnhancement_Upload
& ".\venv\Scripts\Activate.ps1"

# Start server in background
$serverProcess = Start-Process python -ArgumentList "src\app_post.py" -RedirectStandardOutput "logs\server_post.log" -RedirectStandardError "logs\server_post_error.log" -NoNewWindow -PassThru
Start-Sleep -Seconds 2

# Run tests
Set-Location tests
python test_post_upload.py 2>&1 | Tee-Object -FilePath ..\logs\test_post.log
Set-Location ..

# Stop server
if ($null -ne $serverProcess) { Stop-Process -Id $serverProcess.Id -Force -ErrorAction SilentlyContinue }
Start-Sleep -Seconds 1

Pop-Location
Write-Host "✓ Project B tests complete" -ForegroundColor Green
Write-Host ""

# Step 5: Generate comparison report
Write-Host "[5/5] Generating comparison report..." -ForegroundColor Yellow
python generate_report.py
Write-Host "✓ Comparison report generated" -ForegroundColor Green
Write-Host ""

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Evaluation Complete!" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Results:" -ForegroundColor White
Write-Host "  - Pre-Enhancement tests: Project_A_PreEnhancement_Upload\results\results_pre.json"
Write-Host "  - Post-Enhancement tests: Project_B_PostEnhancement_Upload\results\results_post.json"
Write-Host "  - Comparison report: compare_report.md"
Write-Host "  - Pre-Enhancement logs: Project_A_PreEnhancement_Upload\logs\"
Write-Host "  - Post-Enhancement logs: Project_B_PostEnhancement_Upload\logs\"
Write-Host ""
Write-Host "To view the comparison report:"
Write-Host "  cat compare_report.md"
Write-Host ""
