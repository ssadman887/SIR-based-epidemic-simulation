#!/usr/bin/env python3
"""
Plotting utilities for EpiSim results
"""

import matplotlib.pyplot as plt
import numpy as np
import argparse
import os

def load_metrics(filename):
    """Load metrics CSV file"""
    data = {
        't': [],
        'S': [],
        'I': [],
        'R': [],
        'new_infections': []
    }
    
    with open(filename, 'r') as f:
        header = f.readline().strip().split(',')
        
        for line in f:
            values = line.strip().split(',')
            for col, val in zip(header, values):
                data[col].append(int(val))
    
    return data

def plot_sir_dynamics(metrics, output_file=None):
    """Plot SIR dynamics over time"""
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8))
    
    # SIR curves
    ax1.plot(metrics['t'], metrics['S'], 'b-', label='Susceptible', linewidth=2)
    ax1.plot(metrics['t'], metrics['I'], 'r-', label='Infected', linewidth=2)
    ax1.plot(metrics['t'], metrics['R'], 'g-', label='Recovered', linewidth=2)
    ax1.set_xlabel('Time')
    ax1.set_ylabel('Count')
    ax1.set_title('SIR Dynamics')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # New infections
    ax2.plot(metrics['t'], metrics['new_infections'], 'r-', linewidth=2)
    ax2.set_xlabel('Time')
    ax2.set_ylabel('New Infections')
    ax2.set_title('Daily New Infections')
    ax2.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    if output_file:
        plt.savefig(output_file, dpi=150)
        print(f"Saved plot to {output_file}")
    else:
        plt.show()

def plot_performance(times_dict, output_file=None):
    """Plot performance scaling"""
    threads = sorted(times_dict.keys())
    times = [times_dict[t] for t in threads]
    
    # Calculate speedups
    baseline = times[0]
    speedups = [baseline / t for t in times]
    ideal = threads
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    
    # Execution time
    ax1.plot(threads, times, 'bo-', linewidth=2, markersize=8)
    ax1.set_xlabel('Number of Threads')
    ax1.set_ylabel('Execution Time (s)')
    ax1.set_title('Execution Time vs Threads')
    ax1.grid(True, alpha=0.3)
    
    # Speedup
    ax2.plot(threads, speedups, 'ro-', label='Actual', linewidth=2, markersize=8)
    ax2.plot(threads, ideal, 'k--', label='Ideal', linewidth=2)
    ax2.set_xlabel('Number of Threads')
    ax2.set_ylabel('Speedup')
    ax2.set_title('Speedup vs Threads')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    if output_file:
        plt.savefig(output_file, dpi=150)
        print(f"Saved plot to {output_file}")
    else:
        plt.show()

def plot_snapshot_heatmap(snapshot_file, frame_idx, grid_size, output_file=None):
    """Plot a single snapshot as heatmap"""
    data = np.fromfile(snapshot_file, dtype=np.uint8)
    
    cells_per_frame = grid_size * grid_size
    num_frames = len(data) // cells_per_frame
    
    if frame_idx >= num_frames:
        print(f"Error: Frame {frame_idx} out of range (0-{num_frames-1})")
        return
    
    # Extract frame
    start = frame_idx * cells_per_frame
    end = start + cells_per_frame
    frame = data[start:end].reshape((grid_size, grid_size))
    
    # Create RGB image
    rgb = np.zeros((grid_size, grid_size, 3), dtype=np.uint8)
    rgb[frame == 0] = [100, 100, 255]  # S - blue
    rgb[frame == 1] = [255, 50, 50]    # I - red
    rgb[frame == 2] = [50, 255, 50]    # R - green
    
    plt.figure(figsize=(8, 8))
    plt.imshow(rgb)
    plt.title(f'Snapshot Frame {frame_idx}')
    plt.axis('off')
    
    if output_file:
        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        print(f"Saved plot to {output_file}")
    else:
        plt.show()

def main():
    parser = argparse.ArgumentParser(description='Plot EpiSim results')
    parser.add_argument('--metrics', type=str, default='output/metrics.csv',
                       help='Metrics CSV file')
    parser.add_argument('--snapshot', type=str, default='output/snapshots.bin',
                       help='Snapshots binary file')
    parser.add_argument('--frame', type=int, default=0,
                       help='Frame index to plot (for snapshot heatmap)')
    parser.add_argument('--grid-size', type=int, default=256,
                       help='Grid size')
    parser.add_argument('--output', type=str,
                       help='Output file for plot')
    parser.add_argument('--type', type=str, default='sir',
                       choices=['sir', 'snapshot'],
                       help='Plot type')
    
    args = parser.parse_args()
    
    if args.type == 'sir':
        if not os.path.exists(args.metrics):
            print(f"Error: Metrics file not found: {args.metrics}")
            return
        
        metrics = load_metrics(args.metrics)
        plot_sir_dynamics(metrics, args.output)
    
    elif args.type == 'snapshot':
        if not os.path.exists(args.snapshot):
            print(f"Error: Snapshot file not found: {args.snapshot}")
            return
        
        plot_snapshot_heatmap(args.snapshot, args.frame, args.grid_size, args.output)

if __name__ == '__main__':
    main()
