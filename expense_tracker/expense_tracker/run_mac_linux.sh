#!/bin/bash
echo "========================================"
echo "  FamilyFin - Family Expense Tracker"
echo "========================================"
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 not found. Please install Python 3.8+"
    exit 1
fi

# Create venv if not exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate and install
echo "Installing dependencies..."
source venv/bin/activate
pip install -r requirements.txt -q

# Run
echo ""
echo "========================================"
echo "  App running at: http://localhost:5050"
echo "  Press Ctrl+C to stop"
echo "========================================"
echo ""
python app.py
