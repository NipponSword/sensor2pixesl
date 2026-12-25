cmake_minimum_required(VERSION 3.15)
project(libapx_python LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)

# 1. pybind11
execute_process(
    COMMAND python3 -c "import pybind11; print(pybind11.get_cmake_dir())"
    OUTPUT_VARIABLE pybind11_DIR
    OUTPUT_STRIP_TRAILING_WHITESPACE
)
find_package(pybind11 REQUIRED)

# 2. libapx, change depends on your environment
set(Libapx_DIR "/home/teramoto/package/libapx/install/cmake")
find_package(Libapx REQUIRED)

pybind11_add_module(pyapx src/libapx_py.cpp)

# 4. libapx link
target_link_libraries(pyapx PRIVATE Libapx::APX)