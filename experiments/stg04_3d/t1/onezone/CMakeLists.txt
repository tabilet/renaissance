# The T1 one-zone Grackle driver, built in T1's build step against T1's own Grackle 3.4.0.
# It does not use Grackle's installed CMake package: on CMake 4 that package fails
# (GrackleConfig.cmake asks for cmake_minimum_required(VERSION 3.3), below CMake 4's floor of 3.5,
# and Grackle_static_targets.cmake names toolchain::m, a target defined only inside Grackle's own
# build; T1 attempt 2, 2026-12-23). It links the static library directly, from GRACKLE_ROOT only,
# with the dependencies Grackle's package names for it: HDF5's C library, the Fortran runtime
# (gfortran and quadmath, taken from the Fortran compiler's own implicit link libraries) and libm.
cmake_minimum_required(VERSION 3.18)
project(grackle_onezone C Fortran)
if (NOT GRACKLE_ROOT)
  message(FATAL_ERROR "GRACKLE_ROOT must name T1's Grackle installation")
endif()
find_library(GRACKLE_LIBRARY NAMES libgrackle.a PATHS "${GRACKLE_ROOT}/lib" NO_DEFAULT_PATH REQUIRED)
find_path(GRACKLE_INCLUDE_DIR NAMES grackle.h PATHS "${GRACKLE_ROOT}/include" NO_DEFAULT_PATH REQUIRED)
find_package(HDF5 REQUIRED COMPONENTS C)
add_executable(grackle_onezone grackle_onezone.c)
target_include_directories(grackle_onezone PRIVATE "${GRACKLE_INCLUDE_DIR}" ${HDF5_C_INCLUDE_DIRS})
target_link_directories(grackle_onezone PRIVATE ${CMAKE_Fortran_IMPLICIT_LINK_DIRECTORIES})
target_link_libraries(grackle_onezone PRIVATE "${GRACKLE_LIBRARY}" ${HDF5_C_LIBRARIES}
                      ${CMAKE_Fortran_IMPLICIT_LINK_LIBRARIES} m)
set_target_properties(grackle_onezone PROPERTIES C_STANDARD 99 C_STANDARD_REQUIRED ON)
