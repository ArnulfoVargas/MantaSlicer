from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from bench import commands, coupon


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
