"""Screen support cross sections by extruded length. All distances in mm."""
from dataclasses import dataclass
from math import ceil, hypot, pi
from itertools import product


@dataclass(frozen=True)
class Coupon:
    # One side of the T. The first and last panel are inset by half a pitch.
    width: float = 15.
    depth: float = 20.
    height: float = 28.
    line: float = .45
    layer: float = .2
    interface_layers: int = 2
    gap: float = .2
    pitch: float = 3.

    def estimate(self, opening=0., rise=0., amplitude=0., neck_fraction=1.):
        """Rectangular windows, optionally topped with triangular arches.

        amplitude is the lateral offset at the midpoint of each 10 mm fold.
        neck_fraction is the fraction of one final body layer retained as tabs.
        """
        n = ceil(self.width / self.pitch)
        cells = 2
        period = self.depth / cells
        body = self.height - self.gap - self.layer * self.interface_layers
        band = 1.2  # continuous rails above and below the openings
        if not (0 < self.layer <= self.line and body > 2 * band + rise
                and 0 <= opening <= period - 2 * self.line and 0 <= rise <= opening / 2
                and 0 <= amplitude < self.width / n - self.line and 0 < neck_fraction <= 1):
            raise ValueError("Outside model domain")
        # Centerline area in the YZ section, per panel. An arch replaces the
        # upper part of a rectangular void with a triangular void.
        void = cells * opening * (body - 2 * band - rise / 2)
        stretch = hypot(period, 2 * amplitude) / period
        if amplitude and opening:
            raise ValueError("Folded sheets must be continuous in this model")
        panel = (body * self.depth - void - self.layer * self.depth * (1 - neck_fraction)) * stretch
        bead = self.layer * (self.line - self.layer) + pi * self.layer**2 / 4
        roof = self.interface_layers * ceil(self.width / self.line) * self.depth
        volume = (n * panel / self.layer + roof) * bead
        # Assume load is distributed equally across surviving columns.
        concentration = period / (period - opening)
        return volume, concentration, n * self.depth * neck_fraction * stretch


def sweep(coupon, bridge_limit, min_web):
    for span, arch in product(range(1, 10), (False, True)):
        if coupon.depth / 2 - span < min_web or (not arch and span > bridge_limit):
            continue
        yield span, arch, coupon.estimate(span, span / 2 if arch else 0)


if __name__ == "__main__":
    c = Coupon()
    ref = c.estimate()[0]
    print("variant,mm3_per_wing,reduction_pct,stress_ratio,neck_length_mm")
    def show(name, result):
        volume, stress, neck = result
        print(f"{name},{volume:.2f},{100*(1-volume/ref):.2f},{stress:.2f},{neck:.2f}")
    show("sheet", c.estimate())
    show("fold", c.estimate(amplitude=1))
    show("tabs", c.estimate(neck_fraction=.5))
    for width, peaked, values in sweep(c, bridge_limit=5, min_web=4):
        show(f"{'arch' if peaked else 'window'}-{width}", values)
