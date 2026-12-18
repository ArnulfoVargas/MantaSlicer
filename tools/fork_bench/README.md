# OrcaSlicer CLI benchmark

Use Python 3.11+ with the standard library. Run from the repository root. Supply the executable inside the application bundle on macOS. Choose a fresh output directory outside the checkout for each invocation.

```sh
python3 tools/fork_bench/test_bench.py
python3 tools/fork_bench/bench.py /Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer --out ../baseline
python3 tools/fork_bench/bench.py /path/to/base /path/to/fork --runs 10 --out ../comparison
```

Each CLI process slices one plate with a fresh `--datadir` and output directory. The inputs are the repository's 20 mm box and a generated T with two 15 mm cantilevers. The coupon must produce support sections. The shared process file selects a 0.2 mm layer height and automatic tree supports. Unspecified parameters inherit each binary's defaults. Compare release builds from the same upstream revision with matching resources and an idle machine.

Run 0 warms up the executable and filesystem for each case and binary. Timed runs alternate which binary starts first. `report.json` records input and executable SHA-256 hashes, all timed samples, median elapsed seconds and maximum peak resident memory in MiB on macOS and Linux (null without wait4). Timing includes startup, slicing and writing the plate. Hashing takes place afterward. Review spread across samples before attributing a difference to a change.

The comparison keeps command order and values, stripping semicolon comments, blank lines and surrounding whitespace. Every measured run must match, including repeats of a single binary. A mismatch exits with status 1. CLI failures and missing output also fail the run. Inspect `CASE/LABEL/RUN/cli.log` and `plate_1.gcode` to investigate. The generated G-code uses generic defaults and is for offline comparisons only. Do not send it to a printer.

## Support material comparison

Use a build with `--export-statistics` (tested on OrcaSlicer 2.5.3).

```sh
python3 tools/fork_bench/support_compare.py /Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer --out ../supports
```

The script slices the T coupon once per style and verifies the support switch, layer height, type and style in the emitted G-code. Each style directory retains its process file, CLI log, G-code and statistics. The script stops if the CLI rejects a style, silently substitutes another setting or omits support sections. It records the command hash so identical toolpaths are visible even when styles differ. Tree Default resolves to Organic in this version.

`support_report.json` sums the `support` entries across filaments in the statistics summary. Support volume includes the interface. Percentage differences use support volume relative to Normal Grid. Total mass and print time refer to the whole plate. The generic profile leaves filament density unspecified, so compare volumes first. The 2.5.3 estimates imply 1.245 g/cm³. These estimates for a single coupon do not measure support removal, surface quality, reliability or actual consumption.

## Z contouring regression

Append `--zaa` to the benchmark command to include a third case. The T roof rises from 32 to 36 mm across 40 mm. Only this temporary process profile enables existing Z contouring. The harness checks the saved setting and looks for G1 moves containing X, Z and E together. This smoke check does not verify the deposited volume. Compare repeated command hashes between release binaries as for the planar cases.

## Phase 1 and Smart Support

[Results and selector guide in Spanish](RESULTADOS.md). Use separate output directories. Run timing tests with other builds and tests stopped.

```sh
python3 -m unittest discover -s tools/fork_bench
python3 tools/fork_bench/bench.py /path/to/upstream /path/to/fork --runs 20 --zaa --islands --out ../phase1
python3 tools/fork_bench/smart_compare.py /path/to/fork --out ../smart
python3 tools/fork_bench/eco_timing.py /path/to/fork --runs 10 --out ../eco
```

The islands case uses a single STL with a 3 × 4 array of T coupons, normal Grid supports and 24 overhangs. The summary includes median absolute deviation and nearest-rank p95. Smart comparison checks all modes, omitted vs explicit off, tree exclusion, automatic choices and estimated support volume. Dense Grid uses 0.5 mm spacing. Eco timing alternates explicit off and Eco in a single binary and verifies the emitted spacing and mode. These experiments use isolated generic profiles for offline measurements.
