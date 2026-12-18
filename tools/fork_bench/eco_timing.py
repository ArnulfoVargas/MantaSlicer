"""Measure the opt-in cost of Eco against off with one release executable."""
import argparse
import json
from pathlib import Path
from statistics import median

from bench import PROFILE, coupon, digest, measure


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--runs", type=int, default=10)
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be positive")
    binary, root = args.binary.resolve(strict=True), args.out.resolve()
    root.mkdir(parents=True)
    model = root / "coupon.stl"
    coupon(model)
    report = dict(binary_sha256=digest(binary), model_sha256=digest(model), cases={})
    for spacing in ("2.5", "0.5"):
        samples = {"off": [], "eco": []}
        profiles = {}
        for mode in samples:
            settings = json.loads(PROFILE.read_text(encoding="utf-8"))
            settings.update(support_type="normal(auto)", support_style="grid",
                            support_base_pattern_spacing=spacing, smart_support_optimizer=mode)
            profiles[mode] = root / f"{spacing}-{mode}.json"
            profiles[mode].write_text(json.dumps(settings), encoding="utf-8")
        for i in range(args.runs + 1):
            for mode in (list(samples) if i % 2 else reversed(samples)):
                directory = root / spacing / mode / str(i)
                row = measure(binary, model, directory, profiles[mode])
                with (directory / "plate_1.gcode").open(encoding="utf-8") as stream:
                    expected = {f"; smart_support_optimizer = {mode}", f"; support_base_pattern_spacing = {spacing}"}
                    expected.difference_update(line.strip() for line in stream)
                    if expected:
                        raise ValueError(f"Missing settings in {directory}: {expected}")
                if i:
                    samples[mode].append(row)
        if any(len({r["commands_sha256"] for r in rows}) != 1 for rows in samples.values()):
            raise ValueError("Non-repeatable G-code")
        summary = {m: median(r["seconds"] for r in rows) for m, rows in samples.items()}
        report["cases"][spacing] = dict(median_seconds=summary, samples=samples)
        print(spacing, summary, flush=True)
    (root / "eco-timing.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
