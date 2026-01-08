# CUDA-enabled PyTorch Installation Script for Windows
# This script installs the correct PyTorch version with CUDA support

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "CUDA-enabled PyTorch Installation" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Check if nvidia-smi is available
Write-Host "`nChecking NVIDIA GPU..." -ForegroundColor Yellow
$nvidiaCheck = nvidia-smi 2>&1

if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ NVIDIA GPU detected" -ForegroundColor Green
    Write-Host $nvidiaCheck -ForegroundColor Cyan
    
    # Try to extract CUDA version from nvidia-smi
    $cudaVersion = ($nvidiaCheck | Select-String "CUDA Version: (\d+\.\d+)").Matches.Groups[1].Value
    if ($cudaVersion) {
        Write-Host "`nDetected CUDA Version: $cudaVersion" -ForegroundColor Green
    }
} else {
    Write-Host "⚠ NVIDIA GPU not detected or nvidia-smi not available" -ForegroundColor Yellow
    Write-Host "  Continuing with CUDA 11.8 installation (most common)" -ForegroundColor Yellow
}

# Check if virtual environment is active
Write-Host "`nChecking virtual environment..." -ForegroundColor Yellow
if ($env:VIRTUAL_ENV) {
    Write-Host "✓ Virtual environment active: $env:VIRTUAL_ENV" -ForegroundColor Green
} else {
    Write-Host "⚠ Virtual environment not active!" -ForegroundColor Yellow
    Write-Host "  Please activate venv first: .\venv\Scripts\Activate.ps1" -ForegroundColor Yellow
    $continue = Read-Host "Continue anyway? (y/n)"
    if ($continue -ne "y") {
        exit 1
    }
}

# Uninstall CPU-only PyTorch
Write-Host "`nUninstalling CPU-only PyTorch..." -ForegroundColor Yellow
pip uninstall torch torchvision torchaudio -y

# Install CUDA-enabled PyTorch
Write-Host "`nInstalling CUDA-enabled PyTorch..." -ForegroundColor Yellow
Write-Host "  This may take a few minutes..." -ForegroundColor Yellow

# Try CUDA 12.1 first (for CUDA 13.1 driver compatibility)
Write-Host "`nInstalling PyTorch with CUDA 12.1 (recommended for CUDA 13.1 driver)..." -ForegroundColor Cyan
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121

if ($LASTEXITCODE -ne 0) {
    Write-Host "`n⚠ CUDA 12.1 installation failed. Trying CUDA 11.8..." -ForegroundColor Yellow
    pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
}

# Verify installation
Write-Host "`nVerifying installation..." -ForegroundColor Yellow
python -c "import torch; print(f'PyTorch version: {torch.__version__}'); print(f'CUDA available: {torch.cuda.is_available()}'); print(f'CUDA version: {torch.version.cuda if torch.cuda.is_available() else \"N/A\"}'); print(f'GPU device: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else \"N/A\"}')"

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Installation Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "`nRun 'python scripts/check_gpu.py' to verify GPU support." -ForegroundColor Yellow

