#include "ApertureGrid.h"

#include <cmath>
#include <cstdio>
#include <initializer_list>
#include <limits>

static bool match_original(double dx, double dy, double w, double h, double web, uint32_t budget)
{
    const auto got = manta_aperture_grid_v1(dx, dy, w, h, web, budget);
    if (dx < w || dy < h)
        return got.status == MANTA_GRID_TOO_SMALL;
    const double nx = std::floor((dx + web) / (w + web));
    const double ny = std::floor((dy + web) / (h + web));
    if (nx * ny > budget)
        return got.status == MANTA_GRID_OVER_BUDGET;
    return got.status == MANTA_GRID_OK && got.columns == nx && got.rows == ny;
}

int main()
{
    unsigned cases = 0;
    for (double w : {0.4, 0.6, 3.0})
        for (double h : {0.3, 1.2, 2.0})
            for (double web : {0.0, 0.4, 1.0})
                for (unsigned n = 1; n <= 24; ++n)
                    for (unsigned m = 1; m <= 24; ++m) {
                        const double x = n * (w + web) - web;
                        const double y = m * (h + web) - web;
                        for (double dx : {x, std::nextafter(x, 0.0), std::nextafter(x, std::numeric_limits<double>::infinity())})
                            for (uint32_t budget : {0u, n * m - 1, n * m, 4096u}) {
                                ++cases;
                                if (!match_original(dx, y, w, h, web, budget)) {
                                    std::fprintf(stderr, "Grid parity mismatch for %.17g %.17g %.17g %.17g %.17g %u\n", dx, y, w, h, web, budget);
                                    return 1;
                                }
                            }
                    }
    if (manta_aperture_grid_v1(std::numeric_limits<double>::quiet_NaN(), 7.0, 3.0, 3.0, 1.0, 6).status != MANTA_GRID_USE_CPP)
        return 1;
    std::printf("%u original C++/Rust grid cases matched\n", cases);
}
