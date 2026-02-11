#ifndef IO_HPP
#define IO_HPP

#include "sim_state.hpp"
#include <string>
#include <vector>

// Event types for interventions
struct Event {
    int timestep;
    std::string type;
    
    // Parameters (usage depends on type)
    double k;           // For beta_scale
    int x1, y1, x2, y2; // For vaccinate_region
    double p;           // Probability
    int x, y, radius;   // For seed_infection
};

// Load configuration from JSON
bool load_config(const char* filename, SimConfig& config);

// Load events from JSONL
std::vector<Event> load_events(const char* filename);

// Write metrics CSV
class MetricsWriter {
public:
    MetricsWriter(const char* filename);
    ~MetricsWriter();
    
    void write_header();
    void write_row(int t, int S, int I, int R, int E, int new_infections);
    
private:
    FILE* file_;
};

// Write binary snapshots
class SnapshotWriter {
public:
    SnapshotWriter(const char* filename, int width, int height);
    ~SnapshotWriter();
    
    void write_snapshot(const uint8_t* state);
    
private:
    FILE* file_;
    int width_;
    int height_;
};

#endif // IO_HPP
