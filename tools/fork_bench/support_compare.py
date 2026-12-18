"""Measure support material on the same T coupon using OrcaSlicer's CLI statistics."""
import argparse
import json
from pathlib import Path

from bench import PROFILE, coupon, digest, measure


STYLES = [
    ("normal(auto)", "grid"),
    ("normal(auto)", "snug"),
    ("tree(auto)", "default"),
    ("tree(auto)", "organic"),
    ("tree(auto)", "tree_slim"),
    ("tree(auto)", "tree_strong"),
    ("tree(auto)", "tree_hybrid"),
]


def verify_settings(gcode, profile):
    expected = {key: profile[key] for key in
                ("enable_support", "layer_height", "support_type", "support_style")}
    applied = {}
    with gcode.open(encoding="utf-8") as stream:
        for line in stream:
            if line.startswith("; "):
                key, _, value = line[2:].strip().partition(" = ")
                if key in expected:
                    applied[key] = value
    if applied != expected:
        raise ValueError(f"{gcode} expected {expected}, found {applied}")
    return applied


def read_estimates(stats):
    units = stats["units"]
    if (units["volume"], units["weight"], units["time"]) != ("mm3", "g", "s"):
        raise ValueError(f"Unsupported units {units}")
    summary = stats["summary"]
    supports = [f["support"] for f in summary["filaments"]]
    volume = sum(s["volume"] for s in supports)
    if not 0 < volume < summary["volume"]:
        raise ValueError(f"Unexpected support volume {volume}")
    return dict(support_mm3=round(volume, 3),
                support_g=round(sum(s["weight"] for s in supports), 4),
                total_g=summary["weight"], print_seconds=summary["time"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    binary = args.binary.resolve(strict=True)
    root = args.out.resolve()
    if root.exists():
        parser.error("Choose a fresh output directory")
    root.mkdir(parents=True)
    model = root / "coupon.stl"
    coupon(model)
    base = json.loads(PROFILE.read_text(encoding="utf-8"))
    results = {}
    print("style         support mm3  support g  vs grid    total g   print min")
    for kind, style in STYLES:
        directory = root / style
        directory.mkdir()
        profile = dict(base, support_type=kind, support_style=style)
        settings = directory / "process.json"
        settings.write_text(json.dumps(profile, indent=2), encoding="utf-8")
        run = measure(binary, model, directory, settings, export_statistics=True)
        applied = verify_settings(directory / "plate_1.gcode", profile)
        stats = json.loads((directory / "plate_1.statistics.json").read_text(encoding="utf-8"))
        row = read_estimates(stats)
        results[style] = row
        delta = 100 * (row["support_mm3"] / results["grid"]["support_mm3"] - 1)
        row.update(settings=applied, generator=stats["generator"],
                   commands_sha256=run["commands_sha256"], vs_grid_percent=round(delta, 2))
        print(f"{style:<12} {row['support_mm3']:12.3f} {row['support_g']:10.4f}"
              f" {delta:+7.2f}% {row['total_g']:10.4f} {row['print_seconds']/60:10.2f}")
    report = dict(binary_sha256=digest(binary), model_sha256=digest(model),
                  base_profile_sha256=digest(PROFILE), styles=results)
    (root / "support_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
