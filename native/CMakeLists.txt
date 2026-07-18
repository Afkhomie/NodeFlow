cmake_minimum_required(VERSION 3.16)
project(nodeflow_native LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_library(nodeflow_native SHARED src/nodeflow_native.cpp)
target_include_directories(nodeflow_native PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/src)

if(WIN32)
    target_compile_definitions(nodeflow_native PRIVATE NODEFLOW_EXPORTS)
endif()
