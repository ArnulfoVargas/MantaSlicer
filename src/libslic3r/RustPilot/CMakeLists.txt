# Native GNU/Linux only until cross-platform packaging has been tested.
if (NOT CMAKE_SYSTEM_NAME STREQUAL "Linux" OR CMAKE_CROSSCOMPILING OR
    NOT CMAKE_SYSTEM_PROCESSOR MATCHES "^(x86_64|aarch64)$")
    message(FATAL_ERROR "MANTA_RUST_CORE_PILOT currently requires a native x86_64 or aarch64 GNU/Linux build")
endif ()
find_program(MANTA_CARGO cargo)
if (NOT MANTA_CARGO)
    message(FATAL_ERROR "MANTA_RUST_CORE_PILOT needs Cargo and Rust; otherwise leave the option OFF")
endif ()
find_package(Threads REQUIRED)
set(_rust_target "${CMAKE_SYSTEM_PROCESSOR}-unknown-linux-gnu")
set(_rust_dir "${CMAKE_CURRENT_BINARY_DIR}/cargo")
set(_archive "${_rust_dir}/${_rust_target}/release/libmanta_rust_pilot.a")
add_custom_command(OUTPUT "${_archive}"
    COMMAND "${MANTA_CARGO}" build --locked --offline --release --target "${_rust_target}"
            --target-dir "${_rust_dir}" --manifest-path "${CMAKE_CURRENT_SOURCE_DIR}/Cargo.toml"
    DEPENDS Cargo.toml Cargo.lock src/lib.rs
    VERBATIM)
add_custom_target(manta_rust_pilot_build DEPENDS "${_archive}")
add_library(manta_rust_pilot STATIC IMPORTED GLOBAL)
set_target_properties(manta_rust_pilot PROPERTIES IMPORTED_LOCATION "${_archive}")
add_dependencies(manta_rust_pilot manta_rust_pilot_build)
target_link_libraries(manta_rust_pilot INTERFACE Threads::Threads ${CMAKE_DL_LIBS} m rt util)
if (BUILD_TESTS)
    add_executable(manta_rust_grid_parity grid_parity.cpp)
    target_link_libraries(manta_rust_grid_parity PRIVATE manta_rust_pilot)
    add_test(NAME manta_rust_grid_parity COMMAND manta_rust_grid_parity)
endif ()
