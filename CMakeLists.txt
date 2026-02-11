cmake_minimum_required(VERSION 3.10)
project(episim VERSION 1.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# OpenMP support (required)
find_package(OpenMP REQUIRED)

# Optional MPI support
find_package(MPI)

# Compiler flags for optimization
if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release)
endif()

set(CMAKE_CXX_FLAGS_RELEASE "-O3 -march=native")
set(CMAKE_CXX_FLAGS_DEBUG "-g -Wall -Wextra")

# Source files
set(SOURCES
    src/main.cpp
    src/sim_state.cpp
    src/io.cpp
)

# Main executable
add_executable(episim ${SOURCES})

target_link_libraries(episim PRIVATE OpenMP::OpenMP_CXX)

# Optional MPI version
if(MPI_FOUND)
    message(STATUS "MPI found, building episim_mpi")
    
    add_executable(episim_mpi 
        src/main.cpp
        src/sim_state.cpp
        src/io.cpp
    )
    
    target_compile_definitions(episim_mpi PRIVATE USE_MPI)
    target_link_libraries(episim_mpi PRIVATE 
        OpenMP::OpenMP_CXX 
        MPI::MPI_CXX
    )
else()
    message(STATUS "MPI not found, skipping episim_mpi")
endif()

# Install targets
install(TARGETS episim DESTINATION bin)

if(MPI_FOUND)
    install(TARGETS episim_mpi DESTINATION bin)
endif()
