"""Compare OrcaSlicer CLI processes using isolated data and output directories."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
PROFILE = HERE / "process.json"
BOX = HERE.parents[1] / "tests/data/test_stl/ASCII/20mmbox-LF.stl"


def coupon(path, sloped=False, array=False):
    """A 40 x 20 x 32 mm T with two 15 mm cantilevers."""
    outline = [(15, 0), (25, 0), (25, 28), (40, 28),
               (40, 32), (0, 32), (0, 28), (15, 28)]
    if sloped:
        outline = [(x, z + x / 10 if z == 32 else z) for x, z in outline]
    front = [(x, 0, z) for x, z in outline]
    back = [(x, 20, z) for x, z in outline]
    facets = []
    for a, b, c in [(0, 1, 2), (0, 2, 7), (7, 2, 4),
                    (2, 3, 4), (7, 4, 5), (7, 5, 6)]:
        facets.extend([(front[a], front[b], front[c]), (back[c], back[b], back[a])])
    for i in range(len(front)):
        facets.extend([(front[i], front[i-1], back[i-1]), (front[i], back[i-1], back[i])])
    if array:
        # Twelve separate T sections leave 24 overhangs in the same layer.
        facets = [[(x + 50 * i, y + 30 * j, z) for x, y, z in triangle]
                  for i in range(3) for j in range(4) for triangle in facets]
    with path.open("w", encoding="ascii", newline="\n") as out:
        out.write("solid coupon\n")
        for triangle in facets:
            out.write("facet normal 0 0 0\nouter loop\n")
            for x, y, z in triangle:
                out.write(f"vertex {x} {y} {z}\n")
            out.write("endloop\nendfacet\n")
        out.write("endsolid coupon\n")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def commands(path):
    fingerprint = hashlib.sha256()
    count = supports = 0
    with path.open("rb") as stream:
        for line in stream:
            if line.startswith(b";TYPE:Support"):
                supports += 1
            command = line.partition(b";")[0].strip()
            if command:
                fingerprint.update(command + b"\n")
                count += 1
    if not count:
        raise ValueError(f"No commands in {path}")
    return dict(commands_sha256=fingerprint.hexdigest(), commands=count, support_sections=supports)


def measure(binary, model, directory, profile=PROFILE, export_statistics=False):
    data = directory / "data"
    data.mkdir(parents=True)
    args = [binary, "--datadir", data, "--slice", "0", "--outputdir", directory,
            "--load-settings", profile, model]
    if export_statistics:
        args.insert(1, "--export-statistics")
    log = directory / "cli.log"
    rss = None
    with log.open("wb") as stream:
        start = time.perf_counter()
        with subprocess.Popen(args, cwd=directory, env=dict(os.environ, HOME=str(data)),
                              stdout=stream, stderr=subprocess.STDOUT) as proc:
            if hasattr(os, "wait4"):
                _, status, usage = os.wait4(proc.pid, 0)
                proc.returncode = os.waitstatus_to_exitcode(status)
                rss = usage.ru_maxrss / (1048576 if sys.platform == "darwin" else 1024)
            else:
                proc.wait()
        seconds = time.perf_counter() - start
    if proc.returncode or len(list(directory.glob("*.gcode"))) != 1:
        raise RuntimeError(f"Expected one plate, exit code {proc.returncode}. See {log}")
    result = commands(directory / "plate_1.gcode")
    if model.name in ("coupon.stl", "islands.stl") and not result["support_sections"]:
        raise ValueError(f"Missing supports in {directory}")
    return dict(seconds=seconds, peak_rss_mib=rss, **result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path, nargs="?")
    parser.add_argument("--islands", action="store_true", help="Also test normal supports under twelve T roofs")
    parser.add_argument("--zaa", action="store_true", help="Also test a sloped T with Z contouring enabled")
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.runs < 1 or args.out.exists():
        parser.error("Choose a new output directory and at least one timed run")
    root = args.out.resolve()
    binaries = {"baseline": args.baseline.resolve(strict=True)}
    if args.candidate:
        binaries["candidate"] = args.candidate.resolve(strict=True)
    root.mkdir(parents=True)
    tee = root / "coupon.stl"
    coupon(tee)
    report = dict(platform=platform.platform(), profile_sha256=digest(PROFILE),
                  binaries={label: digest(path) for label, path in binaries.items()}, cases={})
    cases = [("box", BOX, PROFILE), ("coupon", tee, PROFILE)]
    if args.zaa:
        slope = root / "slope.stl"
        coupon(slope, sloped=True)
        profile = root / "contour.json"
        settings = json.loads(PROFILE.read_text(encoding="utf-8"))
        settings.update(zaa_enabled="1", name="Fork contour")
        profile.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
        cases.append(("contour", slope, profile))
    if args.islands:
        array = root / "islands.stl"
        coupon(array, array=True)
        profile = root / "islands.json"
        settings = json.loads(PROFILE.read_text(encoding="utf-8"))
        settings.update(support_type="normal(auto)", support_style="grid", name="Fork islands")
        profile.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
        cases.append(("islands", array, profile))
    for name, model, profile in cases:
        samples = {label: [] for label in binaries}
        for i in range(args.runs + 1):
            order = list(binaries) if i % 2 else list(reversed(binaries))
            for label in order:
                directory = root / name / label / str(i)
                result = measure(binaries[label], model, directory, profile)
                if name == "contour":
                    lines = (directory / "plate_1.gcode").read_bytes().splitlines()
                    if b"; zaa_enabled = 1" not in lines or not any(
                            line.startswith(b"G1 ") and all(axis in line for axis in (b" Z", b" E", b" X"))
                            for line in lines):
                        raise ValueError("Expected enabled Z contouring and simultaneous XZE extrusion")

                if i:
                    samples[label].append(result)
        stable = len({r["commands_sha256"] for group in samples.values() for r in group}) == 1
        summary = {}
        for label, group in samples.items():
            peaks = [r["peak_rss_mib"] for r in group if r["peak_rss_mib"] is not None]
            times = sorted(r["seconds"] for r in group)
            mid = median(times)
            summary[label] = dict(median_seconds=mid, mad_seconds=median(abs(t - mid) for t in times),
                                  p95_seconds=times[(95 * len(times) - 1) // 100],
                                  peak_rss_mib=max(peaks, default=None))
        print(name, "MATCH" if stable else "DIFFERENT", summary)
        report["cases"][name] = dict(model_sha256=digest(model), profile_sha256=digest(profile), match=stable,
                                     summary=summary, samples=samples)
    (root / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return int(any(not case["match"] for case in report["cases"].values()))


if __name__ == "__main__":
    sys.exit(main())
