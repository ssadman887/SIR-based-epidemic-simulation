#include "io.hpp"
#include <fstream>
#include <sstream>
#include <iostream>
#include <cstring>

// Simple JSON parser for config (minimal, no external deps)
bool load_config(const char* filename, SimConfig& config) {
    std::ifstream file(filename);
    if (!file) {
        std::cerr << "Error: Cannot open config file: " << filename << std::endl;
        return false;
    }
    
    // Default values
    config.grid_width = 256;
    config.grid_height = 256;
    config.num_steps = 400;
    config.snapshot_interval = 10;
    config.beta = 0.3;
    config.gamma = 0.1;
    config.sigma = 0.2;
    config.seed = 42;
    config.use_seir = false;
    config.use_moore_neighborhood = false;
    
    std::string line;
    while (std::getline(file, line)) {
        // Simple key-value parsing
        size_t colon = line.find(':');
        if (colon == std::string::npos) continue;
        
        std::string key = line.substr(0, colon);
        std::string value = line.substr(colon + 1);
        
        // Trim whitespace, quotes, commas
        auto trim = [](std::string& s) {
            size_t start = s.find_first_not_of(" \t\n\r\"',");
            size_t end = s.find_last_not_of(" \t\n\r\"',");
            if (start != std::string::npos && end != std::string::npos) {
                s = s.substr(start, end - start + 1);
            }
        };
        
        trim(key);
        trim(value);
        
        // Parse values
        if (key == "grid_width") config.grid_width = std::stoi(value);
        else if (key == "grid_height") config.grid_height = std::stoi(value);
        else if (key == "num_steps") config.num_steps = std::stoi(value);
        else if (key == "snapshot_interval") config.snapshot_interval = std::stoi(value);
        else if (key == "beta") config.beta = std::stod(value);
        else if (key == "gamma") config.gamma = std::stod(value);
        else if (key == "sigma") config.sigma = std::stod(value);
        else if (key == "seed") config.seed = std::stoi(value);
        else if (key == "use_seir") config.use_seir = (value == "true");
        else if (key == "use_moore_neighborhood") config.use_moore_neighborhood = (value == "true");
    }
    
    return true;
}

std::vector<Event> load_events(const char* filename) {
    std::vector<Event> events;
    std::ifstream file(filename);
    
    if (!file) {
        return events; // Empty if file doesn't exist (optional)
    }
    
    std::string line;
    while (std::getline(file, line)) {
        Event event;
        
        // Parse JSONL line (simple parsing)
        size_t t_pos = line.find("\"t\":");
        size_t type_pos = line.find("\"type\":");
        
        if (t_pos != std::string::npos) {
            size_t t_start = t_pos + 4;
            size_t t_end = line.find_first_of(",}", t_start);
            event.timestep = std::stoi(line.substr(t_start, t_end - t_start));
        }
        
        if (type_pos != std::string::npos) {
            size_t type_start = line.find('"', type_pos + 7) + 1;
            size_t type_end = line.find('"', type_start);
            event.type = line.substr(type_start, type_end - type_start);
        }
        
        // Parse additional parameters based on type
        if (event.type == "beta_scale") {
            size_t k_pos = line.find("\"k\":");
            if (k_pos != std::string::npos) {
                size_t k_start = k_pos + 4;
                size_t k_end = line.find_first_of(",}", k_start);
                event.k = std::stod(line.substr(k_start, k_end - k_start));
            }
        } else if (event.type == "vaccinate") {
            // Parse x1, y1, x2, y2, p
            auto extract_int = [&](const std::string& key) -> int {
                size_t pos = line.find("\"" + key + "\":");
                if (pos != std::string::npos) {
                    size_t start = pos + key.length() + 3;
                    size_t end = line.find_first_of(",}", start);
                    return std::stoi(line.substr(start, end - start));
                }
                return 0;
            };
            
            auto extract_double = [&](const std::string& key) -> double {
                size_t pos = line.find("\"" + key + "\":");
                if (pos != std::string::npos) {
                    size_t start = pos + key.length() + 3;
                    size_t end = line.find_first_of(",}", start);
                    return std::stod(line.substr(start, end - start));
                }
                return 0.0;
            };
            
            event.x1 = extract_int("x1");
            event.y1 = extract_int("y1");
            event.x2 = extract_int("x2");
            event.y2 = extract_int("y2");
            event.p = extract_double("p");
            
        } else if (event.type == "seed_infection") {
            auto extract_int = [&](const std::string& key) -> int {
                size_t pos = line.find("\"" + key + "\":");
                if (pos != std::string::npos) {
                    size_t start = pos + key.length() + 3;
                    size_t end = line.find_first_of(",}", start);
                    return std::stoi(line.substr(start, end - start));
                }
                return 0;
            };
            
            auto extract_double = [&](const std::string& key) -> double {
                size_t pos = line.find("\"" + key + "\":");
                if (pos != std::string::npos) {
                    size_t start = pos + key.length() + 3;
                    size_t end = line.find_first_of(",}", start);
                    return std::stod(line.substr(start, end - start));
                }
                return 0.0;
            };
            
            event.x = extract_int("x");
            event.y = extract_int("y");
            event.radius = extract_int("radius");
            event.p = extract_double("p");
        }
        
        events.push_back(event);
    }
    
    return events;
}

MetricsWriter::MetricsWriter(const char* filename) {
    file_ = fopen(filename, "w");
}

MetricsWriter::~MetricsWriter() {
    if (file_) fclose(file_);
}

void MetricsWriter::write_header() {
    if (file_) {
        fprintf(file_, "t,S,I,R,E,new_infections\n");
    }
}

void MetricsWriter::write_row(int t, int S, int I, int R, int E, int new_infections) {
    if (file_) {
        fprintf(file_, "%d,%d,%d,%d,%d,%d\n", t, S, I, R, E, new_infections);
    }
}

SnapshotWriter::SnapshotWriter(const char* filename, int width, int height) 
    : width_(width), height_(height) {
    file_ = fopen(filename, "wb");
}

SnapshotWriter::~SnapshotWriter() {
    if (file_) fclose(file_);
}

void SnapshotWriter::write_snapshot(const uint8_t* state) {
    if (file_) {
        size_t total = width_ * height_;
        fwrite(state, sizeof(uint8_t), total, file_);
    }
}
