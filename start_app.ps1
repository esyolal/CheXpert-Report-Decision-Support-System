# Streamlit App Starter for Windows PowerShell
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Starting Chest X-ray Report Analysis App" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if venv exists
if (-not (Test-Path "venv")) {
    Write-Host "ERROR: Virtual environment not found!" -ForegroundColor Red
    Write-Host "Please run: .\setup_venv.ps1" -ForegroundColor Yellow
    exit 1
}

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& "venv\Scripts\Activate.ps1"

# Check if streamlit is installed
Write-Host "Checking dependencies..." -ForegroundColor Yellow
$streamlitCheck = python -c "import streamlit" 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "Installing streamlit..." -ForegroundColor Yellow
    pip install streamlit
}

# Check if torch is installed
$torchCheck = python -c "import torch" 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: PyTorch not found in virtual environment!" -ForegroundColor Red
    Write-Host "Please install dependencies: pip install -r requirements.txt" -ForegroundColor Yellow
    exit 1
}

Write-Host ""
Write-Host "Starting Streamlit app..." -ForegroundColor Green
Write-Host "Open your browser at http://localhost:8501" -ForegroundColor Cyan
Write-Host ""

streamlit run app.py




