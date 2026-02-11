#include "sim_state.hpp"
#include <fstream>
#include <cstring>
#include <cmath>
#include <omp.h>

SimState::SimState(const SimConfig& config) // eta sim obj banayar somoy call hobe
    : config_(config), new_infections_(0) {
    
    int total_cells = config_.grid_width * config_.grid_height;
    grid_curr_ = new uint8_t[total_cells];
    grid_next_ = new uint8_t[total_cells];
    
    // Initialize to all susceptible
    std::memset(grid_curr_, SUSCEPTIBLE, total_cells);
    std::memset(grid_next_, SUSCEPTIBLE, total_cells);
    
    init_rng();
}

SimState::~SimState() {
    delete[] grid_curr_;
    delete[] grid_next_;
}

void SimState::init_rng() {
    int num_threads = omp_get_max_threads();
    rngs_.resize(num_threads);
    
    for (int i = 0; i < num_threads; i++) {
        rngs_[i].seed(config_.seed + i * 12345);
    }
}

bool SimState::load_initial_state(const char* filename) {
    std::ifstream file(filename, std::ios::binary);
    if (!file) return false;
    
    int total_cells = config_.grid_width * config_.grid_height;
    file.read(reinterpret_cast<char*>(grid_curr_), total_cells);
    std::memcpy(grid_next_, grid_curr_, total_cells);
    
    return file.good();
}

int SimState::count_infected_neighbors(int x, int y) const {
    int count = 0;
    const int W = config_.grid_width;
    const int H = config_.grid_height;
    
    if (config_.use_moore_neighborhood) {
        // Moore neighborhood (8 neighbors)
        for (int dy = -1; dy <= 1; dy++) {
            for (int dx = -1; dx <= 1; dx++) {
                if (dx == 0 && dy == 0) continue;
                
                int nx = x + dx;
                int ny = y + dy;
                
                if (nx >= 0 && nx < W && ny >= 0 && ny < H) {
                    if (grid_curr_[ny * W + nx] == INFECTED) {
                        count++;
                    }
                }
            }
        }
    } else {
        // von Neumann neighborhood (4 neighbors)
        int neighbors[4][2] = {{0, -1}, {0, 1}, {-1, 0}, {1, 0}};
        
        for (int i = 0; i < 4; i++) {
            int nx = x + neighbors[i][0];
            int ny = y + neighbors[i][1];
            
            if (nx >= 0 && nx < W && ny >= 0 && ny < H) {
                if (grid_curr_[ny * W + nx] == INFECTED) {
                    count++;
                }
            }
        }
    }
    
    return count;
}

double SimState::uniform_random(int thread_id) {
    std::uniform_real_distribution<double> dist(0.0, 1.0);
    return dist(rngs_[thread_id]);
}

void SimState::step(int current_time) {
    const int W = config_.grid_width;
    const int H = config_.grid_height;
    
    new_infections_ = 0;
    
    #pragma omp parallel // race condition thakbe na karon amra local variable use korbo
    {
        int thread_id = omp_get_thread_num();
        int local_new_infections = 0;
        
        #pragma omp for collapse(2)
        for (int y = 0; y < H; y++) {
            for (int x = 0; x < W; x++) {
                int idx = y * W + x;
                uint8_t state = grid_curr_[idx];
                
                if (state == SUSCEPTIBLE) {
                    int infected_neighbors = count_infected_neighbors(x, y);
                    
                    if (infected_neighbors > 0) {
                        // Infection probability: 1 - (1 - beta)^k
                        double p_infect = 1.0 - std::pow(1.0 - config_.beta, infected_neighbors);
                        
                        if (uniform_random(thread_id) < p_infect) {
                            grid_next_[idx] = INFECTED;
                            local_new_infections++;
                        } else {
                            grid_next_[idx] = SUSCEPTIBLE;
                        }
                    } else {
                        grid_next_[idx] = SUSCEPTIBLE;
                    }
                    
                } else if (state == INFECTED) {
                    // Recovery with probability gamma
                    if (uniform_random(thread_id) < config_.gamma) {
                        grid_next_[idx] = RECOVERED;
                    } else {
                        grid_next_[idx] = INFECTED;
                    }
                    
                } else if (state == RECOVERED) {
                    grid_next_[idx] = RECOVERED;
                    
                } else if (state == EXPOSED && config_.use_seir) {
                    // SEIR: exposed becomes infected with probability sigma
                    if (uniform_random(thread_id) < config_.sigma) {
                        grid_next_[idx] = INFECTED;
                        local_new_infections++;
                    } else {
                        grid_next_[idx] = EXPOSED;
                    }
                }
            }
        }
        
        #pragma omp atomic // haha
        new_infections_ += local_new_infections;
    }
    
    // Swap buffers
    std::swap(grid_curr_, grid_next_);
}

void SimState::get_counts(int& S, int& I, int& R, int& E) const {
    S = I = R = E = 0;
    
    int total = config_.grid_width * config_.grid_height;
    
    #pragma omp parallel for reduction(+:S,I,R,E)
    for (int i = 0; i < total; i++) {
        switch (grid_curr_[i]) {
            case SUSCEPTIBLE: S++; break;
            case INFECTED: I++; break;
            case RECOVERED: R++; break;
            case EXPOSED: E++; break;
        }
    }
}

void SimState::apply_beta_scale(double scale) {
    config_.beta *= scale;
}

void SimState::apply_vaccinate_region(int x1, int y1, int x2, int y2, double prob) {
    const int W = config_.grid_width;
    
    #pragma omp parallel // parallel region
    {
        int thread_id = omp_get_thread_num();
        
        #pragma omp for collapse(2)
        for (int y = y1; y <= y2; y++) {
            for (int x = x1; x <= x2; x++) {
                if (x >= 0 && x < config_.grid_width && 
                    y >= 0 && y < config_.grid_height) {
                    
                    int idx = y * W + x;
                    if (grid_curr_[idx] == SUSCEPTIBLE) {
                        if (uniform_random(thread_id) < prob) {
                            grid_curr_[idx] = RECOVERED;
                        }
                    }
                }
            }
        }
    }
}

void SimState::apply_seed_infection(int cx, int cy, int radius, double prob) {
    const int W = config_.grid_width;
    const int H = config_.grid_height;
    
    #pragma omp parallel
    {
        int thread_id = omp_get_thread_num();
        
        #pragma omp for collapse(2)
        for (int y = cy - radius; y <= cy + radius; y++) {
            for (int x = cx - radius; x <= cx + radius; x++) {
                if (x >= 0 && x < W && y >= 0 && y < H) {
                    int dx = x - cx;
                    int dy = y - cy;
                    
                    if (dx * dx + dy * dy <= radius * radius) {
                        int idx = y * W + x;
                        if (grid_curr_[idx] == SUSCEPTIBLE) {
                            if (uniform_random(thread_id) < prob) {
                                grid_curr_[idx] = INFECTED;
                            }
                        }
                    }
                }
            }
        }
    }
}
