#!/bin/bash
# Demo script - Runs multiple simulations with different parameters

set -e

echo "=== EpiSim Parameter Sweep Demo ==="
echo ""

source venv/bin/activate

# Create demo directory
mkdir -p demo_results
cd demo_results

echo "Running simulations with varying transmission rates..."
echo ""

for beta in 0.2 0.3 0.4 0.5; do
    echo "----------------------------------------"
    echo "Beta = $beta"
    echo "----------------------------------------"
    
    # Create directory for this run
    DIR="beta_${beta}"
    mkdir -p $DIR
    
    # Generate dataset
    echo "  Generating dataset..."
    python3 ../python_tools/generate_dataset.py \
        --grid-size 256 \
        --steps 300 \
        --beta $beta \
        --gamma 0.1 \
        --num-tuples 100000 \
        --num-events 20 \
        --output-dir $DIR/ \
        --seed 42 \
        > /dev/null 2>&1
    
    # Run simulation
    echo "  Running simulation..."
    ../build/episim $DIR/config.json \
        --output-dir $DIR/ \
        --threads 8 \
        > /dev/null 2>&1
    
    # Generate plot
    echo "  Generating plot..."
    python3 ../python_tools/plot_results.py \
        --metrics $DIR/metrics.csv \
        --type sir \
        --output $DIR/sir_plot.png \
        > /dev/null 2>&1
    
    # Extract final stats
    FINAL=$(tail -1 $DIR/metrics.csv)
    S=$(echo $FINAL | cut -d',' -f2)
    I=$(echo $FINAL | cut -d',' -f3)
    R=$(echo $FINAL | cut -d',' -f4)
    TOTAL=$((S + I + R))
    
    echo "  Final state:"
    echo "    Susceptible: $S ($(echo "scale=1; $S*100/$TOTAL" | bc)%)"
    echo "    Infected: $I ($(echo "scale=1; $I*100/$TOTAL" | bc)%)"
    echo "    Recovered: $R ($(echo "scale=1; $R*100/$TOTAL" | bc)%)"
    echo "    Total: $TOTAL"
    echo ""
done

echo "========================================="
echo "Demo complete!"
echo ""
echo "Results saved in demo_results/"
echo ""
echo "To view a specific simulation:"
echo "  python3 python_tools/viewer.py demo_results/beta_0.3/snapshots.bin demo_results/beta_0.3/metrics.csv"
echo ""
echo "Comparison plots:"
ls -1 demo_results/*/sir_plot.png

cd ..
