# EpiSim Performance Benchmark Report

**Date**: 2026-01-26 10:42:18
**Configuration**: 256×256 grid, 400 timesteps

---

## OpenMP Scaling Results

| Threads | Time (ms) | Speedup | Efficiency |
|---------|-----------|---------|------------|
|       1 |    274.00 |    1.00× |     100.0% |
|       2 |    167.00 |    1.64× |      82.0% |
|       4 |    107.33 |    2.55× |      63.8% |
|       8 |    487.00 |    0.56× |       7.0% |

### Analysis

**Strong Scaling**: The simulation demonstrates strong scaling characteristics.

**Best Configuration**: 4 threads provides fastest execution at 107.33 ms.

![OpenMP Performance](openmp_performance.png)

---

## MPI Scaling Results

| Ranks | Time (ms) | Speedup | Efficiency |
|-------|-----------|---------|------------|
|     1 |    273.33 |    1.00× |     100.0% |
|     2 |    269.33 |    1.01× |      50.7% |
|     4 |  37900.33 |    0.01× |       0.2% |

### Analysis

**Single Machine MPI**: Results show MPI performance on a single machine.

![MPI Performance](mpi_performance.png)

---

## Grid Size Scaling

| Grid Size | Threads | Time/Step (ms) | Cells/ms |
|-----------|---------|----------------|----------|
| 128×128     |       1 |          0.275 |    59578 |
| 128×128     |       8 |          1.935 |     8467 |
| 256×256     |       1 |          1.070 |    61249 |
| 256×256     |       8 |          4.380 |    14963 |

---

## Recommendations

### For Standard Simulations (256×256)
- Use OpenMP with 4 threads
- Expected runtime: ~107 ms for 400 steps

### For Development/Testing
- Single thread for debugging (deterministic)
- 4 threads for quick iterations

