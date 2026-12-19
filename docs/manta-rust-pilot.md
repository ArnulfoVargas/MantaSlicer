# MantaSlicer C++ → Rust pilot

`MANTA_RUST_CORE_PILOT` is **OFF** by default. The normal build still
uses the original C++ calculations and does not require Rust or Cargo.

The pilot moves only the per-island aperture-grid dimensions and
the 4,096-cell budget decision in Smart Support behind a by-value C ABI.
C++ still places and clips the cutouts and generates toolpaths. Inputs
outside the pilot's contract stay on the C++ path. The pilot changes
neither profile settings nor the default toolpath generator.

## Test the opt-in path

Use a native GNU/Linux x86-64 or AArch64 build with Cargo and the matching
Rust `*-unknown-linux-gnu` target installed. Follow the normal MantaSlicer
dependency setup and pass `-DMANTA_RUST_CORE_PILOT=ON -DBUILD_TESTS=ON`
when configuring. Run `ctest -R manta_rust_grid_parity --output-on-failure`
after building; also run the normal slicer tests on both builds. The crate
itself has no external dependencies:

```sh
cargo test --locked --offline --manifest-path src/libslic3r/RustPilot/Cargo.toml
```

The C++/Rust test covers widths, depths, floating-point neighbors of
grid boundaries and the cell budget. This is **scalar parity**, not
end-to-end G-code parity. Before enabling the experiment more broadly:
compare G-code from full ON and OFF builds for Smart Support fixtures,
profile performance, and validate linking and packaging on Windows and
macOS. There is no performance claim.
