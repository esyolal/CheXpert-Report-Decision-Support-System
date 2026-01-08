#!/bin/bash
# Virtual Environment Setup Script for Linux/Mac
# Chest X-ray Report Analysis System

echo "========================================"
echo "Virtual Environment Setup"
echo "========================================"

# Check Python version
echo ""
echo "Checking Python version..."
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 not found! Please install Python 3.8+"
    exit 1
fi

PYTHON_VERSION=$(python3 --version)
echo "Found: $PYTHON_VERSION"

# Create venv
VENV_PATH="venv"
if [ -d "$VENV_PATH" ]; then
    echo ""
    echo "Virtual environment already exists. Removing old one..."
    rm -rf $VENV_PATH
fi

echo ""
echo "Creating virtual environment..."
python3 -m venv $VENV_PATH

if [ $? -ne 0 ]; then
    echo "ERROR: Failed to create virtual environment"
    exit 1
fi

echo "Virtual environment created successfully!"

# Activate venv
echo ""
echo "Activating virtual environment..."
source $VENV_PATH/bin/activate

# Upgrade pip
echo ""
echo "Upgrading pip..."
pip install --upgrade pip

# Install requirements
echo ""
echo "Installing requirements..."
pip install -r requirements.txt

if [ $? -ne 0 ]; then
    echo "ERROR: Failed to install requirements"
    exit 1
fi

# Check GPU
echo ""
echo "Checking GPU availability..."
python3 -c "import torch; print(f'PyTorch version: {torch.__version__}'); print(f'CUDA available: {torch.cuda.is_available()}'); print(f'CUDA version: {torch.version.cuda if torch.cuda.is_available() else \"N/A\"}'); print(f'GPU device: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else \"N/A\"}')"

echo ""
echo "========================================"
echo "Setup Complete!"
echo "========================================"
echo ""
echo "To activate the virtual environment, run:"
echo "  source venv/bin/activate"




