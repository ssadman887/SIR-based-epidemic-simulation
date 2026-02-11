#!/bin/bash
# Build script for EpiSim

set -e

echo "=== Building EpiSim ==="

# Create build directory
mkdir -p build
cd build

# Run CMake
echo "Running CMake..."
cmake .. -DCMAKE_BUILD_TYPE=Release
#MPI support can be enabled with -DENABLE_MPI=ON
# Build
echo "Building..."
make -j$(nproc)

echo ""
echo "✓ Build complete!"
echo ""
echo "Executables:"
ls -lh episim* 2>/dev/null || echo "  episim"

cd ..
