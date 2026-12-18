#pragma once

#include "../BoundingBox.hpp"
#include "../ClipperUtils.hpp"
#include "../ExPolygon.hpp"
#include <algorithm>
#include <cmath>

namespace Slic3r {

// V5 F contact pattern with a BY peel gap. Empty requests conventional fill.
// Angle is CCW from +Y. All strands use the caller's actual interface flow.
inline Polylines contact_ribs_v5(const ExPolygon &region, double angle_rad, double width_mm)
{
    if (region.contour.points.size() < 3 || !std::isfinite(angle_rad) ||
        !std::isfinite(width_mm) || width_mm < 0.30 || width_mm > 0.60)
        return {};

    const BoundingBox box = get_extents_rotated(region, -angle_rad);
    const double span = unscale_(box.size().x());
    const double length = unscale_(box.size().y());
    if (span < 6. || length < 3.)
        return {};

    // Reference coupon: 12 interior strands between two edge strands.
    // Keep even counts so the release slot always falls between strands.
    const double pitch = std::max(1., width_mm + 0.54);
    const int count = 2 * int(std::round((span - 2.49 - 0.54) / (2. * pitch)));
    if (count < 4)
        return {};
    const double step = (span - 2.49 + 0.46) / (count + 1);
    const double split = (span - 0.57) / 2.;
    const double clearance = (0.50 + width_mm) / 2.;
    const ExPolygons safe = offset_ex(region, -scale_(width_mm / 2. + 0.001));
    if (safe.empty())
        return {};

    Polylines result;
    for (int side = 0; side < 2; ++side) {
        Polylines ribs;
        const int half = count / 2 + 1;
        for (int j = side * half; j < (side + 1) * half; ++j) {
            const double phase = PI * j / (count + 1);
            const double center = j == 0 ? 0.53 : j == count + 1 ? span - 1.01 : 0.73 + j * step;
            Polyline line;
            for (int i = 0; i <= int(std::ceil(length * 4.)); ++i) {
                const double a = PI * i / 20.;
                double x = center + 0.04 * std::sin(a + phase) + 0.09 * std::sin(phase) * std::sin(a);
                x = side ? std::max(x, split + clearance) : std::min(x, split - clearance);
                line.points.emplace_back(box.min + Point::new_scale(x, i * 0.25));
            }
            line.rotate(angle_rad);
            ribs.emplace_back(std::move(line));
        }
        const size_t before = result.size();
        for (Polyline &path : intersection_pl(ribs, safe))
            if (path.length() >= scale_(width_mm * 2.))
                result.emplace_back(std::move(path));
        if (result.size() == before)
            return {};
    }
    return result;
}

} // namespace Slic3r
