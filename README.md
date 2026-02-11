# EpiSim - Command Reference

Quick reference for all commands used in the EpiSim project.

---

## Setup Commands

### Create Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate
```

### Install Python Dependencies
```bash
pip install numpy pyqtgraph PyQt5 matplotlib
```

### Build C++ Simulation
```bash
./build.sh
```

Or manually:
```bash
mkdir -p build
cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j$(nproc)
cd ..
```

### Build with MPI Support
```bash
mkdir -p build
cd build
cmake .. -DCMAKE_BUILD_TYPE=Release -DUSE_MPI=ON
make -j$(nproc)
cd ..
```

---

## Dataset Generation

### Generate 1M Tuple Dataset
```bash
python3 python_tools/generate_dataset.py
```

This creates:
- `data/initial.bin` - Initial grid state
- `data/config.json` - Simulation parameters
- `data/events_massive.jsonl` - 1,000,000 event tuples
- `data/events.jsonl` - Aggregated events

---

## Running Simulations

### Basic Simulation (OpenMP) - SIR Mode (Default)
```bash
./build/episim data/config.json data/events.jsonl data/initial.bin output/
```

### Run in SIR Mode (Susceptible-Infected-Recovered)
Create or edit `data/config.json` with:
```json
{
  "grid_width": 256,
  "grid_height": 256,
  "num_steps": 400,
  "snapshot_interval": 10,
  "beta": 0.3,
  "gamma": 0.1,
  "sigma": 0.2,
  "seed": 42,
  "use_seir": false,
  "use_moore_neighborhood": false
}
```
Then run:
```bash
./build/episim data/config.json data/events.jsonl data/initial.bin output/
```

### Run in SEIR Mode (Susceptible-Exposed-Infected-Recovered)
Create or edit `data/config.json` with:
```json
{
  "grid_width": 256,
  "grid_height": 256,
  "num_steps": 400,
  "snapshot_interval": 10,
  "beta": 0.3,
  "gamma": 0.1,
  "sigma": 0.2,
  "seed": 42,
  "use_seir": true,
  "use_moore_neighborhood": false
}
```
Then run:
```bash
./build/episim data/config.json data/events.jsonl data/initial.bin output/
```

**Key differences:**
- **SIR**: S → I → R (2 transitions)
- **SEIR**: S → E → I → R (3 transitions, adds latent/incubation period)
- **beta**: Transmission rate (S → I in SIR, S → E in SEIR)
- **gamma**: Recovery rate (I → R)
- **sigma**: Incubation rate (E → I, SEIR only)

### Run with Specific Thread Count
```bash
OMP_NUM_THREADS=4 ./build/episim data/config.json data/events.jsonl data/initial.bin output/
```

### Run MPI Version
```bash
mpirun -np 4 ./build/episim_mpi data/config.json data/events.jsonl data/initial.bin output/
```

### Quick Start (All-in-One)
```bash
./quickstart.sh
```

---

## Visualization

### Interactive Viewer
```bash
python3 python_tools/viewer.py output/snapshots.bin output/metrics.csv
```

### Generate Static Plots
```bash
python3 python_tools/plot_results.py output/metrics.csv output/sir_plot.png
```

---

## Testing & Validation

### Run All Tests
```bash
python3 python_tools/test_suite.py
```

### System Validation
```bash
./validate.sh
```

### Parameter Sweep Demo
```bash
./demo.sh
```

---

## Performance Benchmarking

### Run Comprehensive Benchmarks
```bash
python3 benchmark.py
```

This benchmarks:
- OpenMP scaling (1, 2, 4, 8 threads)
- MPI scaling (1, 2, 4 ranks)
- Grid size scaling (128×128, 256×256, 512×512)

### View Benchmark Results
```bash
cat benchmarks_*/PERFORMANCE_REPORT.md
```

### Manual OpenMP Benchmark
```bash
for threads in 1 2 4 8; do
  echo "Testing with $threads threads..."
  OMP_NUM_THREADS=$threads ./build/episim data/config.json data/events.jsonl data/initial.bin output/
done
```

### Manual MPI Benchmark
```bash
for ranks in 1 2 4; do
  echo "Testing with $ranks MPI ranks..."
  mpirun -np $ranks ./build/episim_mpi data/config.json data/events.jsonl data/initial.bin output/
done
```

---

## File Operations

### Check Output Files
```bash
ls -lh output/
ls -lh data/
```

### View Metrics CSV
```bash
head -20 output/metrics.csv
```

### Count Events in Dataset
```bash
wc -l data/events_massive.jsonl
```

### Check Binary File Sizes
```bash
ls -lh data/initial.bin
ls -lh output/snapshots.bin
```

---

## Cleanup Commands

### Remove Build Artifacts
```bash
rm -rf build/
```

### Remove Output Files
```bash
rm -rf output/*
```

### Remove Generated Data
```bash
rm -rf data/*
```

### Remove Benchmark Results
```bash
rm -rf benchmarks_*/
```

### Full Clean (Keep Source)
```bash
rm -rf build/ output/* data/* benchmarks_*/
```

---

## Development Commands

### Rebuild After Code Changes
```bash
cd build && make -j$(nproc) && cd ..
```

### Check for Compilation Errors
```bash
cd build && cmake .. && make 2>&1 | grep -i error
```

### View Compiler Warnings
```bash
cd build && make 2>&1 | grep -i warning
```

### List Available CMake Options
```bash
cd build && cmake -L ..
```

---

## Debugging Commands

### Run with Verbose Output
```bash
./build/episim data/config.json data/events.jsonl data/initial.bin output/ --verbose
```

### Check Thread Usage
```bash
OMP_DISPLAY_ENV=TRUE OMP_NUM_THREADS=4 ./build/episim data/config.json data/events.jsonl data/initial.bin output/
```

### Profile with time
```bash
time ./build/episim data/config.json data/events.jsonl data/initial.bin output/
```

### Check Memory Usage
```bash
/usr/bin/time -v ./build/episim data/config.json data/events.jsonl data/initial.bin output/
```

---

## Git Commands (Optional)

### Initialize Repository
```bash
git init
```

### Add All Files
```bash
git add .
```

### Commit
```bash
git commit -m "Initial EpiSim implementation"
```

### Check Status
```bash
git status
```

---

## Useful One-Liners

### Complete Setup & Run
```bash
./build.sh && python3 python_tools/generate_dataset.py && ./build/episim data/config.json data/events.jsonl data/initial.bin output/
```

### Quick Test Run
```bash
OMP_NUM_THREADS=4 ./build/episim data/config.json data/events.jsonl data/initial.bin output/ && python3 python_tools/plot_results.py output/metrics.csv output/sir_plot.png
```

### Benchmark OpenMP Sweet Spot
```bash
OMP_NUM_THREADS=4 time ./build/episim data/config.json data/events.jsonl data/initial.bin output/
```

### Generate Data & Run Tests
```bash
python3 python_tools/generate_dataset.py && python3 python_tools/test_suite.py
```

---

## System Requirements Check

### Check CMake Version
```bash
cmake --version
```

### Check GCC Version
```bash
g++ --version
```

### Check Python Version
```bash
python3 --version
```

### Check OpenMP Support
```bash
echo | gcc -fopenmp -E -dM - | grep -i openmp
```

### Check MPI Installation
```bash
mpirun --version
mpic++ --version
```

### Check Available CPU Cores
```bash
nproc
```

---

## Performance Notes

- **Recommended**: Use 4 OpenMP threads for best performance (3.10× speedup, 77.6% efficiency)
- **Baseline**: Single thread runs in ~91ms for 256×256 grid, 400 steps
- **Best time**: 29.3ms with 4 threads
- **Avoid**: MPI on single machine (363× slower than baseline)
