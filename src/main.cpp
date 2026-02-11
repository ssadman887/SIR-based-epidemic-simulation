#include "sim_state.hpp"
#include "io.hpp"
#include "timing.hpp"
#include <iostream>
#include <string>
#include <algorithm>
#include <omp.h>

void print_usage(const char* prog) {
    std::cout << "Usage: " << prog << " <config.json> [options]\n";
    std::cout << "Options:\n";
    std::cout << "  --initial <file>     Initial state binary file (default: data/initial.bin)\n";
    std::cout << "  --events <file>      Events JSONL file (default: data/events.jsonl)\n";
    std::cout << "  --output-dir <dir>   Output directory (default: output/)\n";
    std::cout << "  --threads <n>        Number of OpenMP threads (default: auto)\n";
}

int main(int argc, char** argv) {
    if (argc < 2) {
        print_usage(argv[0]);
        return 1;
    }
    
    // Parse arguments
    const char* config_file = argv[1];
    std::string initial_file = "data/initial.bin";
    std::string events_file = "data/events.jsonl";
    std::string output_dir = "output/";
    int num_threads = 0; // 0 = auto
    
    for (int i = 2; i < argc; i++) {
        std::string arg = argv[i];
        
        if (arg == "--initial" && i + 1 < argc) {
            initial_file = argv[++i];
        } else if (arg == "--events" && i + 1 < argc) {
            events_file = argv[++i];
        } else if (arg == "--output-dir" && i + 1 < argc) {
            output_dir = argv[++i];
            if (output_dir.back() != '/') output_dir += '/';
        } else if (arg == "--threads" && i + 1 < argc) {
            num_threads = std::stoi(argv[++i]);
        }
    }
    
    // Set OpenMP threads
    if (num_threads > 0) {
        omp_set_num_threads(num_threads);
    }
    
    std::cout << "=== EpiSim - Epidemic Spread Simulator ===" << std::endl;
    std::cout << "OpenMP threads: " << omp_get_max_threads() << std::endl;
    
    // Load configuration
    SimConfig config;
    if (!load_config(config_file, config)) {
        std::cerr << "Failed to load config file: " << config_file << std::endl;
        return 1;
    }
    
    std::cout << "Grid: " << config.grid_width << "x" << config.grid_height << std::endl;
    std::cout << "Steps: " << config.num_steps << std::endl;
    std::cout << "Beta: " << config.beta << ", Gamma: " << config.gamma << std::endl;
    std::cout << "Snapshot interval: " << config.snapshot_interval << std::endl;
    
    // Initialize simulation state
    Timer init_timer("Initialization");
    SimState sim(config);
    // otherwise error chek 
    if (!sim.load_initial_state(initial_file.c_str())) {
        std::cerr << "Failed to load initial state: " << initial_file << std::endl;
        return 1;
    }
    
    // Load events
    std::vector<Event> events = load_events(events_file.c_str());
    std::cout << "Loaded " << events.size() << " events" << std::endl;
    
    // Sort events by timestep
    std::sort(events.begin(), events.end(), 
              [](const Event& a, const Event& b) { return a.timestep < b.timestep; });
    
    size_t next_event_idx = 0;
    
    // Prepare output files
    MetricsWriter metrics((output_dir + "metrics.csv").c_str());
    metrics.write_header();
    
    SnapshotWriter snapshots((output_dir + "snapshots.bin").c_str(), 
                            config.grid_width, config.grid_height);
    
    // Write initial snapshot
    snapshots.write_snapshot(sim.get_state());
    
    init_timer.~Timer();
    
    // Main simulation loop
    std::cout << "\nStarting simulation..." << std::endl;
    Timer sim_timer("Total simulation");
    
    for (int t = 0; t <= config.num_steps; t++) {
        // Amader system hocche timestep nirbhor simulation, ei loop ekbar gele ekta simulation timestep count hbe
        while (next_event_idx < events.size() && events[next_event_idx].timestep == t) {
            const Event& evt = events[next_event_idx];
            
            if (evt.type == "beta_scale") { // beta komao
                std::cout << "  [t=" << t << "] Beta scale: " << evt.k << std::endl;
                sim.apply_beta_scale(evt.k);
            } else if (evt.type == "vaccinate") { // vaccinate koro
                std::cout << "  [t=" << t << "] Vaccinate region: (" 
                         << evt.x1 << "," << evt.y1 << ") to (" 
                         << evt.x2 << "," << evt.y2 << "), p=" << evt.p << std::endl;
                sim.apply_vaccinate_region(evt.x1, evt.y1, evt.x2, evt.y2, evt.p);
            } else if (evt.type == "seed_infection") { // infection seed koro
                std::cout << "  [t=" << t << "] Seed infection at (" 
                         << evt.x << "," << evt.y << "), r=" << evt.radius 
                         << ", p=" << evt.p << std::endl;
                sim.apply_seed_infection(evt.x, evt.y, evt.radius, evt.p);
            }
            
            next_event_idx++;
        }
        
        // Get current counts
        int S, I, R, E; // E for exposed (SEIR), not used in SIR
        sim.get_counts(S, I, R, E);
        
        // Write metrics
        metrics.write_row(t, S, I, R, E, sim.get_new_infections());
        
        // Write snapshot if needed
        if (t % config.snapshot_interval == 0) {
            snapshots.write_snapshot(sim.get_state());
        }
        
        // Progress output
        if (t % 50 == 0 || t == config.num_steps) {
            std::cout << "Step " << t << "/" << config.num_steps 
                     << " - S: " << S << ", I: " << I << ", R: " << R;
            if (E > 0) std::cout << ", E: " << E;
            std::cout << ", New: " << sim.get_new_infections() << std::endl;
        }
        
        // Run one step (skip on last iteration)
        if (t < config.num_steps) {
            sim.step(t);
        }
    }
    
    double elapsed = sim_timer.elapsed_ms();
    
    std::cout << "\n=== Simulation Complete ===" << std::endl;
    std::cout << "Total time: " << elapsed << " ms" << std::endl;
    std::cout << "Time per step: " << (elapsed / config.num_steps) << " ms" << std::endl;
    std::cout << "Output written to " << output_dir << std::endl;
    
    // Final validation
    int S, I, R, E;
    sim.get_counts(S, I, R, E);
    int total = S + I + R + E;
    int expected = config.grid_width * config.grid_height;
    
    std::cout << "\n=== Validation ===" << std::endl;
    std::cout << "Population conservation: " << total << "/" << expected;
    if (total == expected) {
        std::cout << "thik ase" << std::endl;
    } else {
        std::cout << "ERROR" << std::endl;
    }
    
    return 0;
}
