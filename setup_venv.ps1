# Virtual Environment Setup Script for Windows PowerShell
# Chest X-ray Report Analysis System

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Virtual Environment Setup" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Check Python version
Write-Host "`nChecking Python version..." -ForegroundColor Yellow
$pythonVersion = python --version 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Python not found! Please install Python 3.8+" -ForegroundColor Red
    exit 1
}
Write-Host "Found: $pythonVersion" -ForegroundColor Green

# Create venv
$venvPath = "venv"
if (Test-Path $venvPath) {
    Write-Host "`nVirtual environment already exists. Removing old one..." -ForegroundColor Yellow
    Remove-Item -Recurse -Force $venvPath
}

Write-Host "`nCreating virtual environment..." -ForegroundColor Yellow
python -m venv $venvPath

if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Failed to create virtual environment" -ForegroundColor Red
    exit 1
}

Write-Host "Virtual environment created successfully!" -ForegroundColor Green

# Activate venv
Write-Host "`nActivating virtual environment..." -ForegroundColor Yellow
& "$venvPath\Scripts\Activate.ps1"

# Upgrade pip
Write-Host "`nUpgrading pip..." -ForegroundColor Yellow
python -m pip install --upgrade pip

# Check for GPU
Write-Host "`nChecking for GPU support..." -ForegroundColor Yellow
$gpuCheck = python -c "import sys; print('CUDA available' if sys.platform != 'win32' else 'Windows - will check after torch install')" 2>&1
Write-Host $gpuCheck -ForegroundColor Cyan

# Install requirements
Write-Host "`nInstalling requirements..." -ForegroundColor Yellow
pip install -r requirements.txt

if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Failed to install requirements" -ForegroundColor Red
    exit 1
}

# Check GPU after torch installation
Write-Host "`nChecking GPU availability..." -ForegroundColor Yellow
python -c "import torch; print(f'PyTorch version: {torch.__version__}'); print(f'CUDA available: {torch.cuda.is_available()}'); print(f'CUDA version: {torch.version.cuda if torch.cuda.is_available() else \"N/A\"}'); print(f'GPU device: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else \"N/A\"}')"

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Setup Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "`nTo activate the virtual environment, run:" -ForegroundColor Yellow
Write-Host "  .\venv\Scripts\Activate.ps1" -ForegroundColor White
Write-Host "`nOr use:" -ForegroundColor Yellow
Write-Host "  venv\Scripts\activate" -ForegroundColor White




