#!/usr/bin/env python3
"""
Comprehensive performance benchmarking for EpiSim
Tests OpenMP and MPI scaling with detailed analysis
"""

import subprocess
import time
import json
import os
import sys
from datetime import datetime
import matplotlib.pyplot as plt
import numpy as np

class PerformanceBenchmark:
    def __init__(self, bench_dir):
        self.bench_dir = bench_dir
        self.results = {
            'openmp': [],
            'mpi': [],
            'grid_sizes': []
        }
        
    def prepare_dataset(self, grid_size=256, steps=400):
        """Generate test dataset"""
        print(f"Preparing {grid_size}×{grid_size} dataset...")
        
        cmd = [
            'python3', 'python_tools/generate_dataset.py',
            '--grid-size', str(grid_size),
            '--steps', str(steps),
            '--num-tuples', '10000',
            '--num-events', '10',
            '--output-dir', f'{self.bench_dir}/',
            '--seed', '42'
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"Error generating dataset: {result.stderr}")
            return False
        
        print("✓ Dataset ready\n")
        return True
    
    def run_simulation(self, config_path, threads=None, ranks=None, output_dir=None):
        """Run a single simulation and extract timing"""
        
        if output_dir is None:
            output_dir = self.bench_dir
        
        if ranks is not None:
            # MPI version
            cmd = ['mpirun', '-n', str(ranks), './build/episim_mpi', config_path]
        else:
            # OpenMP version
            cmd = ['./build/episim', config_path]
        
        cmd.extend(['--output-dir', output_dir])
        
        if threads is not None:
            cmd.extend(['--threads', str(threads)])
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"Error running simulation: {result.stderr}")
            return None
        
        # Extract timing from output
        for line in result.stdout.split('\n'):
            if 'Total simulation took' in line:
                parts = line.split()
                return float(parts[3])  # Time in ms
        
        return None
    
    def benchmark_openmp(self, thread_counts=[1, 2, 4, 8]):
        """Benchmark OpenMP scaling"""
        print("╔════════════════════════════════════════════════════════════╗")
        print("║            OpenMP Scaling Benchmark                        ║")
        print("╚════════════════════════════════════════════════════════════╝\n")
        print("Configuration: 256×256 grid, 400 timesteps\n")
        
        config_path = f'{self.bench_dir}/config.json'
        baseline_time = None
        
        for threads in thread_counts:
            print(f"Testing with {threads} thread(s)...", end=' ', flush=True)
            
            # Run 3 times and average
            times = []
            for _ in range(3):
                elapsed = self.run_simulation(
                    config_path, 
                    threads=threads,
                    output_dir=f'{self.bench_dir}/run_omp_{threads}/'
                )
                if elapsed is not None:
                    times.append(elapsed)
            
            if not times:
                print("FAILED")
                continue
            
            avg_time = np.mean(times)
            std_time = np.std(times)
            
            if baseline_time is None:
                baseline_time = avg_time
            
            speedup = baseline_time / avg_time
            efficiency = (speedup / threads) * 100
            
            self.results['openmp'].append({
                'threads': threads,
                'time_ms': avg_time,
                'std_ms': std_time,
                'speedup': speedup,
                'efficiency': efficiency
            })
            
            print(f"{avg_time:6.2f} ms | Speedup: {speedup:5.2f}× | Efficiency: {efficiency:5.1f}%")
        
        print()
    
    def benchmark_mpi(self, rank_counts=[1, 2, 4]):
        """Benchmark MPI scaling"""
        
        if not os.path.exists('./build/episim_mpi'):
            print("╔════════════════════════════════════════════════════════════╗")
            print("║             MPI Benchmark - SKIPPED                        ║")
            print("╚════════════════════════════════════════════════════════════╝\n")
            print("MPI binary not found. Skipping MPI benchmarks.\n")
            return
        
        print("╔════════════════════════════════════════════════════════════╗")
        print("║             MPI Scaling Benchmark                          ║")
        print("╚════════════════════════════════════════════════════════════╝\n")
        print("Configuration: 256×256 grid, 400 timesteps (single machine)\n")
        
        config_path = f'{self.bench_dir}/config.json'
        baseline_time = None
        
        for ranks in rank_counts:
            print(f"Testing with {ranks} rank(s)...", end=' ', flush=True)
            
            # Run 3 times and average
            times = []
            for _ in range(3):
                elapsed = self.run_simulation(
                    config_path,
                    ranks=ranks,
                    output_dir=f'{self.bench_dir}/run_mpi_{ranks}/'
                )
                if elapsed is not None:
                    times.append(elapsed)
            
            if not times:
                print("FAILED")
                continue
            
            avg_time = np.mean(times)
            std_time = np.std(times)
            
            if baseline_time is None:
                baseline_time = avg_time
            
            speedup = baseline_time / avg_time
            efficiency = (speedup / ranks) * 100
            
            self.results['mpi'].append({
                'ranks': ranks,
                'time_ms': avg_time,
                'std_ms': std_time,
                'speedup': speedup,
                'efficiency': efficiency
            })
            
            print(f"{avg_time:6.2f} ms | Speedup: {speedup:5.2f}× | Efficiency: {efficiency:5.1f}%")
        
        print()
    
    def benchmark_grid_sizes(self, sizes=[128, 256, 512], steps=200):
        """Benchmark different grid sizes"""
        print("╔════════════════════════════════════════════════════════════╗")
        print("║            Grid Size Scaling Analysis                     ║")
        print("╚════════════════════════════════════════════════════════════╝\n")
        
        print(f"{'Grid Size':<12} | {'Threads':<8} | {'Total Time':<12} | {'Time/Step':<12}")
        print("─" * 60)
        
        for size in sizes:
            # Generate dataset for this size
            subprocess.run([
                'python3', 'python_tools/generate_dataset.py',
                '--grid-size', str(size),
                '--steps', str(steps),
                '--num-tuples', '1000',
                '--num-events', '5',
                '--output-dir', f'{self.bench_dir}/grid_{size}/',
                '--seed', '42'
            ], capture_output=True)
            
            for threads in [1, 8]:
                elapsed = self.run_simulation(
                    f'{self.bench_dir}/grid_{size}/config.json',
                    threads=threads,
                    output_dir=f'{self.bench_dir}/grid_{size}/out/'
                )
                
                if elapsed is not None:
                    time_per_step = elapsed / steps
                    cells_per_ms = (size * size) / time_per_step
                    
                    self.results['grid_sizes'].append({
                        'size': size,
                        'threads': threads,
                        'time_ms': elapsed,
                        'time_per_step_ms': time_per_step,
                        'cells_per_ms': cells_per_ms
                    })
                    
                    print(f"{size}×{size:<8} | {threads:<8} | {elapsed:9.2f} ms | {time_per_step:9.3f} ms")
        
        print()
    
    def plot_results(self):
        """Generate performance plots"""
        print("Generating performance plots...")
        
        # OpenMP plots
        if self.results['openmp']:
            self._plot_openmp()
        
        # MPI plots
        if self.results['mpi']:
            self._plot_mpi()
        
        print("✓ Plots generated\n")
    
    def _plot_openmp(self):
        """Plot OpenMP results"""
        data = self.results['openmp']
        threads = [d['threads'] for d in data]
        times = [d['time_ms'] for d in data]
        speedups = [d['speedup'] for d in data]
        efficiencies = [d['efficiency'] for d in data]
        
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(14, 10))
        
        # Execution time
        ax1.plot(threads, times, 'bo-', linewidth=2, markersize=8)
        ax1.set_xlabel('Number of Threads', fontsize=12)
        ax1.set_ylabel('Execution Time (ms)', fontsize=12)
        ax1.set_title('OpenMP: Execution Time vs Threads', fontsize=14, fontweight='bold')
        ax1.grid(True, alpha=0.3)
        ax1.set_xticks(threads)
        
        # Speedup
        ideal = threads
        ax2.plot(threads, speedups, 'ro-', label='Actual', linewidth=2, markersize=8)
        ax2.plot(threads, ideal, 'k--', label='Ideal', linewidth=2)
        ax2.set_xlabel('Number of Threads', fontsize=12)
        ax2.set_ylabel('Speedup', fontsize=12)
        ax2.set_title('OpenMP: Speedup vs Threads', fontsize=14, fontweight='bold')
        ax2.legend(fontsize=10)
        ax2.grid(True, alpha=0.3)
        ax2.set_xticks(threads)
        
        # Efficiency
        ax3.plot(threads, efficiencies, 'go-', linewidth=2, markersize=8)
        ax3.axhline(y=100, color='k', linestyle='--', label='Ideal (100%)')
        ax3.set_xlabel('Number of Threads', fontsize=12)
        ax3.set_ylabel('Efficiency (%)', fontsize=12)
        ax3.set_title('OpenMP: Parallel Efficiency', fontsize=14, fontweight='bold')
        ax3.legend(fontsize=10)
        ax3.grid(True, alpha=0.3)
        ax3.set_xticks(threads)
        ax3.set_ylim([0, 110])
        
        # Summary table
        ax4.axis('off')
        table_data = [['Threads', 'Time (ms)', 'Speedup', 'Efficiency']]
        for d in data:
            table_data.append([
                f"{d['threads']}",
                f"{d['time_ms']:.2f}",
                f"{d['speedup']:.2f}×",
                f"{d['efficiency']:.1f}%"
            ])
        
        table = ax4.table(cellText=table_data, cellLoc='center', loc='center',
                         colWidths=[0.2, 0.25, 0.25, 0.3])
        table.auto_set_font_size(False)
        table.set_fontsize(10)
        table.scale(1, 2)
        
        for i in range(4):
            table[(0, i)].set_facecolor('#4CAF50')
            table[(0, i)].set_text_props(weight='bold', color='white')
        
        ax4.set_title('OpenMP Performance Summary', fontsize=14, fontweight='bold', pad=20)
        
        plt.tight_layout()
        plt.savefig(f'{self.bench_dir}/openmp_performance.png', dpi=150, bbox_inches='tight')
    
    def _plot_mpi(self):
        """Plot MPI results"""
        data = self.results['mpi']
        ranks = [d['ranks'] for d in data]
        times = [d['time_ms'] for d in data]
        speedups = [d['speedup'] for d in data]
        efficiencies = [d['efficiency'] for d in data]
        
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(14, 10))
        
        # Execution time
        ax1.plot(ranks, times, 'bo-', linewidth=2, markersize=8)
        ax1.set_xlabel('Number of Ranks', fontsize=12)
        ax1.set_ylabel('Execution Time (ms)', fontsize=12)
        ax1.set_title('MPI: Execution Time vs Ranks', fontsize=14, fontweight='bold')
        ax1.grid(True, alpha=0.3)
        ax1.set_xticks(ranks)
        
        # Speedup
        ideal = ranks
        ax2.plot(ranks, speedups, 'ro-', label='Actual', linewidth=2, markersize=8)
        ax2.plot(ranks, ideal, 'k--', label='Ideal', linewidth=2)
        ax2.set_xlabel('Number of Ranks', fontsize=12)
        ax2.set_ylabel('Speedup', fontsize=12)
        ax2.set_title('MPI: Speedup vs Ranks', fontsize=14, fontweight='bold')
        ax2.legend(fontsize=10)
        ax2.grid(True, alpha=0.3)
        ax2.set_xticks(ranks)
        
        # Efficiency
        ax3.plot(ranks, efficiencies, 'go-', linewidth=2, markersize=8)
        ax3.axhline(y=100, color='k', linestyle='--', label='Ideal (100%)')
        ax3.set_xlabel('Number of Ranks', fontsize=12)
        ax3.set_ylabel('Efficiency (%)', fontsize=12)
        ax3.set_title('MPI: Parallel Efficiency', fontsize=14, fontweight='bold')
        ax3.legend(fontsize=10)
        ax3.grid(True, alpha=0.3)
        ax3.set_xticks(ranks)
        ax3.set_ylim([0, 110])
        
        # Summary table
        ax4.axis('off')
        table_data = [['Ranks', 'Time (ms)', 'Speedup', 'Efficiency']]
        for d in data:
            table_data.append([
                f"{d['ranks']}",
                f"{d['time_ms']:.2f}",
                f"{d['speedup']:.2f}×",
                f"{d['efficiency']:.1f}%"
            ])
        
        table = ax4.table(cellText=table_data, cellLoc='center', loc='center',
                         colWidths=[0.2, 0.25, 0.25, 0.3])
        table.auto_set_font_size(False)
        table.set_fontsize(10)
        table.scale(1, 2)
        
        for i in range(4):
            table[(0, i)].set_facecolor('#2196F3')
            table[(0, i)].set_text_props(weight='bold', color='white')
        
        ax4.set_title('MPI Performance Summary', fontsize=14, fontweight='bold', pad=20)
        
        plt.tight_layout()
        plt.savefig(f'{self.bench_dir}/mpi_performance.png', dpi=150, bbox_inches='tight')
    
    def save_report(self):
        """Generate markdown report"""
        print("Generating performance report...")
        
        report_path = f'{self.bench_dir}/PERFORMANCE_REPORT.md'
        
        with open(report_path, 'w') as f:
            f.write(f"# EpiSim Performance Benchmark Report\n\n")
            f.write(f"**Date**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"**Configuration**: 256×256 grid, 400 timesteps\n\n")
            f.write("---\n\n")
            
            # OpenMP section
            if self.results['openmp']:
                f.write("## OpenMP Scaling Results\n\n")
                f.write("| Threads | Time (ms) | Speedup | Efficiency |\n")
                f.write("|---------|-----------|---------|------------|\n")
                
                for d in self.results['openmp']:
                    f.write(f"| {d['threads']:7} | {d['time_ms']:9.2f} | {d['speedup']:7.2f}× | {d['efficiency']:9.1f}% |\n")
                
                f.write("\n### Analysis\n\n")
                f.write("**Strong Scaling**: The simulation demonstrates strong scaling characteristics.\n\n")
                f.write("**Best Configuration**: ")
                best = min(self.results['openmp'], key=lambda x: x['time_ms'])
                f.write(f"{best['threads']} threads provides fastest execution at {best['time_ms']:.2f} ms.\n\n")
                f.write("![OpenMP Performance](openmp_performance.png)\n\n")
                f.write("---\n\n")
            
            # MPI section
            if self.results['mpi']:
                f.write("## MPI Scaling Results\n\n")
                f.write("| Ranks | Time (ms) | Speedup | Efficiency |\n")
                f.write("|-------|-----------|---------|------------|\n")
                
                for d in self.results['mpi']:
                    f.write(f"| {d['ranks']:5} | {d['time_ms']:9.2f} | {d['speedup']:7.2f}× | {d['efficiency']:9.1f}% |\n")
                
                f.write("\n### Analysis\n\n")
                f.write("**Single Machine MPI**: Results show MPI performance on a single machine.\n\n")
                f.write("![MPI Performance](mpi_performance.png)\n\n")
                f.write("---\n\n")
            
            # Grid size analysis
            if self.results['grid_sizes']:
                f.write("## Grid Size Scaling\n\n")
                f.write("| Grid Size | Threads | Time/Step (ms) | Cells/ms |\n")
                f.write("|-----------|---------|----------------|----------|\n")
                
                for d in self.results['grid_sizes']:
                    f.write(f"| {d['size']}×{d['size']:<7} | {d['threads']:7} | {d['time_per_step_ms']:14.3f} | {d['cells_per_ms']:8.0f} |\n")
                
                f.write("\n---\n\n")
            
            f.write("## Recommendations\n\n")
            f.write("### For Standard Simulations (256×256)\n")
            if self.results['openmp']:
                best = min(self.results['openmp'], key=lambda x: x['time_ms'])
                f.write(f"- Use OpenMP with {best['threads']} threads\n")
                f.write(f"- Expected runtime: ~{best['time_ms']:.0f} ms for 400 steps\n\n")
            
            f.write("### For Development/Testing\n")
            f.write("- Single thread for debugging (deterministic)\n")
            f.write("- 4 threads for quick iterations\n\n")
        
        print(f"✓ Report saved to: {report_path}\n")
        
        # Save JSON for programmatic access
        json_path = f'{self.bench_dir}/results.json'
        with open(json_path, 'w') as f:
            json.dump(self.results, f, indent=2)

def main():
    print("╔════════════════════════════════════════════════════════════╗")
    print("║         EpiSim Performance Benchmarks                      ║")
    print("╚════════════════════════════════════════════════════════════╝\n")
    
    # Create benchmark directory
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    bench_dir = f'benchmarks_{timestamp}'
    os.makedirs(bench_dir, exist_ok=True)
    
    print(f"Results directory: {bench_dir}\n")
    
    bench = PerformanceBenchmark(bench_dir)
    
    # Prepare dataset
    if not bench.prepare_dataset():
        sys.exit(1)
    
    # Run benchmarks
    bench.benchmark_openmp(thread_counts=[1, 2, 4, 8])
    bench.benchmark_mpi(rank_counts=[1, 2, 4])
    bench.benchmark_grid_sizes(sizes=[128, 256, 512], steps=200)
    
    # Generate outputs
    bench.plot_results()
    bench.save_report()
    
    print("╔════════════════════════════════════════════════════════════╗")
    print("║              Benchmark Complete                            ║")
    print("╚════════════════════════════════════════════════════════════╝\n")
    print(f"Results directory: {bench_dir}/\n")
    print("Files generated:")
    print(f"  • results.json              - Raw data")
    print(f"  • openmp_performance.png    - OpenMP visualization")
    if os.path.exists(f'{bench_dir}/mpi_performance.png'):
        print(f"  • mpi_performance.png       - MPI visualization")
    print(f"  • PERFORMANCE_REPORT.md     - Complete analysis\n")

if __name__ == '__main__':
    main()
