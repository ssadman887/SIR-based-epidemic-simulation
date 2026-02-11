#ifndef TIMING_HPP
#define TIMING_HPP

#include <chrono>
#include <iostream>

class Timer {
public:
    Timer(const char* name) : name_(name) {
        start_ = std::chrono::high_resolution_clock::now();
    }
    
    ~Timer() {
        auto end = std::chrono::high_resolution_clock::now();
        auto duration = std::chrono::duration_cast<std::chrono::milliseconds>(end - start_);
        std::cout << name_ << " took " << duration.count() << " ms" << std::endl;
    }
    
    double elapsed_ms() const {
        auto end = std::chrono::high_resolution_clock::now();
        auto duration = std::chrono::duration_cast<std::chrono::milliseconds>(end - start_);
        return duration.count();
    }

private:
    const char* name_;
    std::chrono::high_resolution_clock::time_point start_;
};

#endif // TIMING_HPP
