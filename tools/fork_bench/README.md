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
