#ifndef SIM_STATE_HPP
#define SIM_STATE_HPP

#include <cstdint>
#include <vector>
#include <random>

// Cell states for SIR model
enum CellState : uint8_t {
    SUSCEPTIBLE = 0,
    INFECTED = 1,
    RECOVERED = 2,
    EXPOSED = 3  // For SEIR model (optional)
};

struct SimConfig {
    int grid_width;
    int grid_height;
    int num_steps;
    int snapshot_interval;
    double beta;  // Transmission rate
    double gamma; // Recovery rate
    double sigma; // Incubation rate (SEIR only)
    int seed;
    bool use_seir;
    bool use_moore_neighborhood; // false = von Neumann (4-neighbor)
};

class SimState {
public:
    SimState(const SimConfig& config);
    ~SimState();
    
    // Initialize from binary file
    bool load_initial_state(const char* filename);
    
    // Run one timestep
    void step(int current_time);
    
    // Apply intervention at timestep
    void apply_beta_scale(double scale);
    void apply_vaccinate_region(int x1, int y1, int x2, int y2, double prob);
    void apply_seed_infection(int x, int y, int radius, double prob);
    
    // Get current counts
    void get_counts(int& S, int& I, int& R, int& E) const;
    int get_new_infections() const { return new_infections_; }
    
    // Export current state for snapshot
    const uint8_t* get_state() const { return grid_curr_; }
    
    int width() const { return config_.grid_width; }
    int height() const { return config_.grid_height; }

private:
    SimConfig config_;
    uint8_t* grid_curr_;
    uint8_t* grid_next_;
    int new_infections_;
    
    // Thread-local RNG (for OpenMP)
    std::vector<std::mt19937> rngs_;
    
    void init_rng();
    int count_infected_neighbors(int x, int y) const;
    double uniform_random(int thread_id);
};

#endif // SIM_STATE_HPP
