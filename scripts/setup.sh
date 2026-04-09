#!/bin/bash
set -e

echo "Setting up environment for water-radar..."

# Create venv
python3 -m venv venv

# Activate venv
source venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

echo "Setup complete. To activate: source venv/bin/activate"
