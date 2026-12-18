import unittest
from support_geometry import Coupon, sweep


class GeometryTests(unittest.TestCase):
    def test_limits(self):
        c = Coupon()
        with self.assertRaises(ValueError):
            c.estimate(10)
        with self.assertRaises(ValueError):
            c.estimate(2, 2)
        with self.assertRaises(ValueError):
            c.estimate(neck_fraction=0)
        cases = list(sweep(c, 5, 4))
        self.assertEqual(len(cases), 11)
        self.assertTrue(all(w <= 5 or arch for w, arch, _ in cases))

    def test_rails_and_tabs(self):
        c = Coupon()
        full, _, length = c.estimate()
        window, ratio, _ = c.estimate(5)
        self.assertAlmostEqual(ratio, 2)
        self.assertAlmostEqual(100 * (1 - window/full), 41.50, places=2)
        self.assertLess(window, c.estimate(5, 2.5)[0])
        self.assertLess(c.estimate(5, 2.5)[0], full)
        self.assertEqual(c.estimate(neck_fraction=.5)[2], length/2)
        self.assertGreater(c.estimate(amplitude=1)[0], full)


if __name__ == '__main__':
    unittest.main()
