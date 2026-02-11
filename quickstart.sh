#!/bin/bash
# Quick start script for EpiSim

set -e

echo "=== EpiSim Quick Start ==="
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install Python dependencies
echo "Installing Python dependencies..."
pip install -q --upgrade pip
pip install -q -r requirements.txt

# Build C++ code
echo ""
echo "Building C++ simulator..."
bash build.sh

# Generate dataset
echo ""
echo "Generating synthetic dataset..."
python3 python_tools/generate_dataset.py \
    --grid-size 256 \
    --steps 400 \
    --snapshot-interval 10 \
    --num-tuples 1000000 \
    --num-events 30

# Run simulation
echo ""
echo "Running simulation..."
./build/episim data/config.json

# Generate plots
echo ""
echo "Generating plots..."
python3 python_tools/plot_results.py --type sir --output output/sir_plot.png

echo ""
echo "=== Complete! ==="
echo ""
echo "Output files:"
echo "  output/metrics.csv     - Time series data"
echo "  output/snapshots.bin   - Grid snapshots"
echo "  output/sir_plot.png    - SIR dynamics plot"
echo ""
echo "To view animation:"
echo "  python3 python_tools/viewer.py output/snapshots.bin output/metrics.csv"
echo ""
echo "To run tests:"
echo "  python3 python_tools/test_suite.py"
