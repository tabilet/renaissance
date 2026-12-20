# The T1 one-zone Grackle driver, built in T1's build step against the installed Grackle 3.4.0
# (find_package with the same Grackle_DIR that Enzo's builds use).
cmake_minimum_required(VERSION 3.16)
project(grackle_onezone C)
find_package(Grackle REQUIRED)
add_executable(grackle_onezone grackle_onezone.c)
target_link_libraries(grackle_onezone PRIVATE Grackle::Grackle m)
set_target_properties(grackle_onezone PROPERTIES C_STANDARD 99 C_STANDARD_REQUIRED ON)
