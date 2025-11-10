#!/bin/bash
# Setup script for Project B Post-Enhancement

set -e

echo "Setting up Project B (Post-Enhancement Upload)..."

# Create Python virtual environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
source venv/bin/activate || . venv/Scripts/activate

# Install dependencies
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Create necessary directories
mkdir -p logs results data/uploads

echo "Setup complete! To run tests, execute: ./run_tests.sh"
