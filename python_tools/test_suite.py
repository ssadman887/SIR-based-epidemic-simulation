#!/usr/bin/env python3
"""
Performance and correctness testing for EpiSim
"""

import subprocess
import os
import json
import time
import numpy as np

def run_simulation(config_path, threads=None, output_dir='output/'):
    """Run simulation and measure time"""
    cmd = ['./build/episim', config_path, '--output-dir', output_dir]
    
    if threads:
        cmd.extend(['--threads', str(threads)])
    
    start = time.time()
    result = subprocess.run(cmd, capture_output=True, text=True)
    elapsed = time.time() - start
    
    return elapsed, result.returncode == 0, result.stdout, result.stderr

def test_population_conservation(metrics_path, expected_total):
    """Test that S+I+R remains constant"""
    with open(metrics_path, 'r') as f:
        lines = f.readlines()[1:]  # Skip header
    
    errors = []
    for i, line in enumerate(lines):
        parts = line.strip().split(',')
        t, S, I, R = int(parts[0]), int(parts[1]), int(parts[2]), int(parts[3])
        total = S + I + R
        
        if total != expected_total:
            errors.append(f"t={t}: total={total} (expected {expected_total})")
    
    return len(errors) == 0, errors

def test_extreme_parameters():
    """Test with extreme parameter values"""
    tests = {
        'beta_zero': {'beta': 0.0, 'gamma': 0.1, 'expected': 'no_spread'},
        'gamma_one': {'beta': 0.3, 'gamma': 1.0, 'expected': 'immediate_recovery'},
    }
    
    results = {}
    
    for name, params in tests.items():
        print(f"\nTesting {name}...")
        
        # Create test config
        config = {
            'grid_width': 64,
            'grid_height': 64,
            'num_steps': 100,
            'snapshot_interval': 10,
            'beta': params['beta'],
            'gamma': params['gamma'],
            'seed': 42,
            'use_seir': False,
            'use_moore_neighborhood': False
        }
        
        test_dir = f'test_{name}/'
        os.makedirs(test_dir, exist_ok=True)
        
        config_path = os.path.join(test_dir, 'config.json')
        with open(config_path, 'w') as f:
            json.dump(config, f)
        
        # Create simple initial state with 1 infected
        grid = np.zeros((64, 64), dtype=np.uint8)
        grid[32, 32] = 1
        grid.tofile(os.path.join(test_dir, 'initial.bin'))
        
        # Run simulation
        elapsed, success, stdout, stderr = run_simulation(
            config_path, 
            output_dir=test_dir
        )
        
        if success:
            # Check results
            metrics_path = os.path.join(test_dir, 'metrics.csv')
            with open(metrics_path, 'r') as f:
                lines = f.readlines()
            
            # Parse final state
            final = lines[-1].strip().split(',')
            final_S, final_I, final_R = int(final[1]), int(final[2]), int(final[3])
            
            if params['expected'] == 'no_spread':
                # Should have exactly 1 infected (or recovered) throughout
                passed = final_I <= 1 or (final_I == 0 and final_R <= 1)
                results[name] = ('PASS' if passed else 'FAIL', 
                               f"Final I={final_I}, R={final_R}")
            
            elif params['expected'] == 'immediate_recovery':
                # All infected should recover in 1-2 steps
                passed = final_I == 0
                results[name] = ('PASS' if passed else 'FAIL',
                               f"Final I={final_I} (should be 0)")
        else:
            results[name] = ('ERROR', stderr)
    
    return results

def test_openmp_scaling():
    """Test OpenMP thread scaling"""
    thread_counts = [1, 2, 4, 8]
    times = {}
    
    # Create test config
    config = {
        'grid_width': 256,
        'grid_height': 256,
        'num_steps': 200,
        'snapshot_interval': 50,
        'beta': 0.3,
        'gamma': 0.1,
        'seed': 42,
        'use_seir': False,
        'use_moore_neighborhood': False
    }
    
    test_dir = 'test_scaling/'
    os.makedirs(test_dir, exist_ok=True)
    
    config_path = os.path.join(test_dir, 'config.json')
    with open(config_path, 'w') as f:
        json.dump(config, f)
    
    # Create initial state
    grid = np.zeros((256, 256), dtype=np.uint8)
    grid[120:136, 120:136] = 1  # 16x16 infected region
    grid.tofile(os.path.join(test_dir, 'initial.bin'))
    
    print("\n=== OpenMP Scaling Test ===")
    
    for threads in thread_counts:
        print(f"Testing with {threads} threads...")
        
        elapsed, success, stdout, stderr = run_simulation(
            config_path,
            threads=threads,
            output_dir=test_dir
        )
        
        if success:
            times[threads] = elapsed
            print(f"  Time: {elapsed:.3f}s")
        else:
            print(f"  ERROR: {stderr}")
            times[threads] = None
    
    # Calculate speedups
    if 1 in times and times[1]:
        baseline = times[1]
        print("\nSpeedup relative to 1 thread:")
        for threads in thread_counts:
            if times[threads]:
                speedup = baseline / times[threads]
                efficiency = speedup / threads * 100
                print(f"  {threads} threads: {speedup:.2f}x (efficiency: {efficiency:.1f}%)")
    
    return times

def test_determinism():
    """Test that same seed produces same results"""
    print("\n=== Determinism Test ===")
    
    config = {
        'grid_width': 128,
        'grid_height': 128,
        'num_steps': 100,
        'snapshot_interval': 10,
        'beta': 0.3,
        'gamma': 0.1,
        'seed': 12345,
        'use_seir': False,
        'use_moore_neighborhood': False
    }
    
    test_dir = 'test_determinism/'
    os.makedirs(test_dir, exist_ok=True)
    
    config_path = os.path.join(test_dir, 'config.json')
    with open(config_path, 'w') as f:
        json.dump(config, f)
    
    # Create initial state
    np.random.seed(42)
    grid = np.zeros((128, 128), dtype=np.uint8)
    grid[60:68, 60:68] = 1
    grid.tofile(os.path.join(test_dir, 'initial.bin'))
    
    # Run twice
    results = []
    for run in [1, 2]:
        print(f"Run {run}...")
        output_dir = f'{test_dir}run{run}/'
        os.makedirs(output_dir, exist_ok=True)
        
        elapsed, success, stdout, stderr = run_simulation(
            config_path,
            output_dir=output_dir
        )
        
        if success:
            # Load final metrics
            metrics_path = os.path.join(output_dir, 'metrics.csv')
            with open(metrics_path, 'r') as f:
                lines = f.readlines()
            
            final = lines[-1].strip().split(',')
            results.append((int(final[1]), int(final[2]), int(final[3])))
        else:
            print(f"  ERROR: {stderr}")
            return False
    
    # Compare
    if results[0] == results[1]:
        print(f"✓ PASS - Both runs produced identical results: S={results[0][0]}, I={results[0][1]}, R={results[0][2]}")
        return True
    else:
        print(f"✗ FAIL - Results differ:")
        print(f"  Run 1: S={results[0][0]}, I={results[0][1]}, R={results[0][2]}")
        print(f"  Run 2: S={results[1][0]}, I={results[1][1]}, R={results[1][2]}")
        return False

def main():
    print("=== EpiSim Test Suite ===\n")
    
    # Check if binary exists
    if not os.path.exists('./build/episim'):
        print("ERROR: ./build/episim not found. Please build first.")
        return
    
    # Test 1: Extreme parameters
    print("=" * 60)
    print("TEST 1: Extreme Parameters")
    print("=" * 60)
    extreme_results = test_extreme_parameters()
    
    for name, (status, msg) in extreme_results.items():
        print(f"{name}: {status} - {msg}")
    
    # Test 2: Determinism
    print("\n" + "=" * 60)
    print("TEST 2: Determinism")
    print("=" * 60)
    determinism_ok = test_determinism()
    
    # Test 3: OpenMP scaling
    print("\n" + "=" * 60)
    print("TEST 3: OpenMP Scaling")
    print("=" * 60)
    scaling_times = test_openmp_scaling()
    
    # Test 4: Population conservation
    print("\n" + "=" * 60)
    print("TEST 4: Population Conservation")
    print("=" * 60)
    print("Checking test_scaling results...")
    
    conserved, errors = test_population_conservation(
        'test_scaling/metrics.csv',
        expected_total=256*256
    )
    
    if conserved:
        print("✓ PASS - Population conserved throughout simulation")
    else:
        print(f"✗ FAIL - Conservation errors found:")
        for err in errors[:5]:
            print(f"  {err}")
        if len(errors) > 5:
            print(f"  ... and {len(errors)-5} more")
    
    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    all_passed = (
        all(status == 'PASS' for status, _ in extreme_results.values()) and
        determinism_ok and
        conserved
    )
    
    if all_passed:
        print("✓ All tests PASSED")
    else:
        print("✗ Some tests FAILED")
    
    print("\nPerformance:")
    if 1 in scaling_times and scaling_times[1]:
        print(f"  Single-threaded: {scaling_times[1]:.3f}s for 200 steps on 256x256 grid")
        if 8 in scaling_times and scaling_times[8]:
            speedup = scaling_times[1] / scaling_times[8]
            print(f"  8-thread speedup: {speedup:.2f}x")

if __name__ == '__main__':
    main()
