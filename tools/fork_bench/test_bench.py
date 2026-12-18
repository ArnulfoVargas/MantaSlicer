from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from bench import commands, coupon
from smart_compare import MODES, validate
from support_compare import read_estimates, verify_settings


class BenchTests(unittest.TestCase):
    def test_command_comparison(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "example.gcode"
            path.write_bytes(b"; date A\nG1 X10 E1 ; wall\n")
            first = commands(path)["commands_sha256"]
            path.write_bytes(b"; date B\r\n\r\nG1 X10 E1\r\n")
            self.assertEqual(first, commands(path)["commands_sha256"])
            path.write_bytes(b"G1 X10 E2\n")
            self.assertNotEqual(first, commands(path)["commands_sha256"])
            path.write_bytes(b"; no commands\n")
            with self.assertRaises(ValueError):
                commands(path)

    def test_effective_settings(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "plate_1.gcode"
            expected = dict(enable_support="1", layer_height="0.2",
                            support_type="tree(auto)", support_style="organic")
            path.write_text("".join(f"; {k} = {v}\n" for k, v in expected.items()))
            self.assertEqual(verify_settings(path, expected), expected)
            with self.assertRaises(ValueError):
                verify_settings(path, dict(expected, support_style="tree_slim"))

    def test_support_estimates(self):
        stats = dict(units=dict(volume="mm3", weight="g", time="s"),
                     summary=dict(filaments=[dict(support=dict(volume=200, weight=0.25)),
                                             dict(support=dict(volume=300, weight=0.375))],
                                  volume=3000, weight=3.75, time=900))
        self.assertEqual(read_estimates(stats), dict(support_mm3=500, support_g=0.625,
                                                   total_g=3.75, print_seconds=900))
        stats["units"]["volume"] = "cm3"
        with self.assertRaises(ValueError):
            read_estimates(stats)

    def test_contour_coupon(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "slope.stl"
            coupon(path, sloped=True)
            vertices = [line.split() for line in path.read_text().splitlines() if line.startswith("vertex ")]
        heights = {(float(x), float(z)) for _, x, y, z in vertices if float(z) > 28}
        self.assertEqual(heights, {(0, 32), (40, 36)})

    def test_island_array(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "islands.stl"
            coupon(path, array=True)
            vertices = [line.split() for line in path.read_text().splitlines() if line.startswith("vertex ")]
        self.assertEqual(len(vertices), 12 * 28 * 3)
        self.assertEqual(len({(x, y) for _, x, y, z in vertices if z == "0"}), 12 * 4)

    def test_smart_guards(self):
        rows = {k: dict(commands_sha256="original", support_mm3=100) for k in ("default", *MODES)}
        validate(rows, tree=True)
        rows["windows"].update(commands_sha256="cut", support_mm3=90)
        rows["eco"] = rows["windows"].copy()
        validate(rows, tree=False)
        with self.assertRaises(ValueError):
            validate(rows, tree=True)
        rows["eco"]["support_mm3"] = 104
        with self.assertRaises(ValueError):
            validate(rows, tree=False)
        rows["eco"] = rows["off"].copy()
        rows["off"]["commands_sha256"] = "bad"
        with self.assertRaises(ValueError):
            validate(rows, tree=False)

    def test_closed_coupon(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "coupon.stl"
            coupon(path)
            vertices = [line for line in path.read_text().splitlines() if line.startswith("vertex ")]
        self.assertEqual(len(vertices), 28 * 3)
        edges = Counter()
        for i in range(0, len(vertices), 3):
            a, b, c = vertices[i:i+3]
            edges.update([(a, b), (b, c), (c, a)])
        for (a, b), n in edges.items():
            self.assertEqual(n, 1)
            self.assertEqual(edges[b, a], 1)


if __name__ == "__main__":
    unittest.main()
