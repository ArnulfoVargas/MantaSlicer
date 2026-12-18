"""Check optional Smart Support modes on identical T coupons. Never sends G-code."""
import argparse
import json
from pathlib import Path

from bench import PROFILE, coupon, digest, measure
from support_compare import read_estimates, verify_settings

MODES = ("off", "windows", "arches", "folds", "tabs", "eco", "easy_remove")


def run(binary, root, model, kind, style, mode, spacing):
    directory = root / style / (mode or "default")
    directory.mkdir(parents=True)
    profile = json.loads(PROFILE.read_text(encoding="utf-8"))
    profile.update(support_type=kind, support_style=style)
    if spacing is not None:
        profile["support_base_pattern_spacing"] = spacing
    if mode:
        profile["smart_support_optimizer"] = mode
    settings = directory / "process.json"
    settings.write_text(json.dumps(profile, indent=2), encoding="utf-8")
    sample = measure(binary, model, directory, settings, export_statistics=True)
    path = directory / "plate_1.gcode"
    verify_settings(path, profile)
    with path.open(encoding="utf-8") as stream:
        if not any(line.strip() == f"; smart_support_optimizer = {mode or 'off'}" for line in stream):
            raise ValueError(f"Mode was not recorded in {path}")
    stats = json.loads((directory / "plate_1.statistics.json").read_text(encoding="utf-8"))
    return dict(read_estimates(stats), commands_sha256=sample["commands_sha256"],
                generator=stats["generator"])


def validate(rows, tree):
    control = rows["default"]["commands_sha256"]
    if rows["off"]["commands_sha256"] != control:
        raise ValueError("Default and explicit off must agree")
    if tree:
        if any(row["commands_sha256"] != control for row in rows.values()):
            raise ValueError("A tree toolpath changed")
        return
    if rows["eco"]["support_mm3"] > rows["default"]["support_mm3"] + 0.01:
        raise ValueError("Eco increased estimated support volume")
    for mode, choices in (("eco", ("windows", "arches")), ("easy_remove", ("tabs", "folds"))):
        if rows[mode]["commands_sha256"] not in {rows[c]["commands_sha256"] for c in (*choices, "off")}:
            raise ValueError(f"Unexpected choice for {mode}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    binary = args.binary.resolve(strict=True)
    root = args.out.resolve()
    root.mkdir(parents=True)
    model = root / "coupon.stl"
    coupon(model)
    report = dict(binary_sha256=digest(binary), model_sha256=digest(model), cases={})
    for name, kind, style, spacing in (("grid", "normal(auto)", "grid", None),
                                       ("snug", "normal(auto)", "snug", None),
                                       ("dense", "normal(auto)", "grid", "0.5"),
                                       ("organic", "tree(auto)", "organic", None)):
        rows = {}
        for mode in (None, *MODES):
            row = run(binary, root / name, model, kind, style, mode, spacing)
            rows[mode or "default"] = row
            ref = rows["default"]
            row["vs_default_pct"] = round(100 * (row["support_mm3"] / ref["support_mm3"] - 1), 3)
            row["changed"] = row["commands_sha256"] != ref["commands_sha256"]
            print(name, mode or "default", row["support_g"], row["vs_default_pct"], row["changed"], flush=True)
        report["cases"][name] = rows
        (root / "smart.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        validate(rows, style == "organic")
    for mode in ("windows", "folds", "arches", "tabs", "easy_remove"):
        if not any(report["cases"][style][mode]["changed"] for style in ("grid", "snug", "dense")):
            raise ValueError(f"{mode} had no effect on either normal support fixture")


if __name__ == "__main__":
    main()
