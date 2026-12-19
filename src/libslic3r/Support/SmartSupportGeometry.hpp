#pragma once

#include "SupportLayer.hpp"
#ifdef MANTA_RUST_CORE_PILOT
#include "../RustPilot/ApertureGrid.h"
#endif
#include "../BoundingBox.hpp"
#include "../ClipperUtils.hpp"
#include "../ExPolygon.hpp"
#include "../Point.hpp"
#include "../Polygon.hpp"
#include "../libslic3r.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <utility>
#include <vector>

namespace Slic3r::SmartSupportGeometry {

// Experimental internal cutouts in the base fill region. They leave the
// outside rim intact and do not create accessible openings through the walls.
enum class Pattern { Disabled, Windows, Arches, Folds, Tabs };
using Changes = std::vector<std::pair<size_t, Polygons>>;

namespace detail {

// All dimensions in mm. Keep each aperture wholly inside the common footprint,
// including its holes. Clipping a lattice to a boundary could leave loose slivers.
inline Polygons apertures(const Polygons &common, Pattern pattern, double span, double web)
{
    const double fold  = pattern == Pattern::Folds ? span / 3. : 0.;
    const double width = span + fold;
    const double depth = pattern == Pattern::Tabs ? span / 2. : span;
    Polygons masks;
    size_t budget = 4096; // Bound work even for a sparse footprint on a very large bed.
    for (const ExPolygon &island : offset_ex(common, -float(scale_(web)))) {
        const BoundingBox bounds = get_extents(island.contour);
        const double dx = unscale_(bounds.max.x() - bounds.min.x());
        const double dy = unscale_(bounds.max.y() - bounds.min.y());
        double nx, ny;
#ifdef MANTA_RUST_CORE_PILOT
        const auto grid = manta_aperture_grid_v1(dx, dy, width, depth, web, uint32_t(budget));
        if (grid.status == MANTA_GRID_TOO_SMALL)
            continue;
        if (grid.status == MANTA_GRID_OVER_BUDGET)
            return {};
        if (grid.status == MANTA_GRID_OK) {
            nx = grid.columns;
            ny = grid.rows;
        } else
#endif
        {
            // Original C++ backend; also handles inputs outside the Rust pilot's contract.
            if (dx < width || dy < depth)
                continue;
            nx = std::floor((dx + web) / (width + web));
            ny = std::floor((dy + web) / (depth + web));
            if (nx * ny > budget)
                return {};
        }
        budget -= size_t(nx * ny);
        const double x0 = unscale_(bounds.min.x()) + (dx + web - nx * (width + web)) / 2.;
        const double y0 = unscale_(bounds.min.y()) + (dy + web - ny * (depth + web)) / 2.;
        const Polygons inside = to_polygons(island);
        for (size_t j = 0; j < size_t(ny); ++j)
            for (size_t i = 0; i < size_t(nx); ++i) {
                const double x = x0 + i * (width + web);
                const double y = y0 + j * (depth + web);
                Polygon cell;
                auto vertex = [&](double u, double v) { cell.points.push_back(Point::new_scale(x + u, y + v)); };
                vertex(0, 0);
                vertex(span, 0);
                if (fold > 0)
                    vertex(span + fold, depth / 2);
                vertex(span, depth);
                vertex(0, depth);
                if (fold > 0)
                    vertex(fold, depth / 2);
                if (diff(Polygons{cell}, inside).empty())
                    masks.push_back(std::move(cell));
            }
    }
    return masks;
}

inline void carve(const SupportGeneratorLayersPtr &layers, size_t first, size_t end, Pattern pattern,
                  double width, double spacing, Changes &changes)
{
    const double band = std::max(1.2, 3 * width);
    const double floor = layers[first]->bottom_print_z() + band;
    const double roof  = layers[end - 1]->print_z - band;
    // Limit flat closures to 4 mm. A pointed arch narrows by 1 mm on each
    // side per mm of rise, so short columns also need a shorter span.
    const double span = pattern == Pattern::Arches ? std::min(6., roof - floor) : std::min(4., 10 * width);
    if (roof - floor < 2 * width || span < 3 * width)
        return;

    Polygons common = union_(layers[first]->polygons);
    for (size_t i = first + 1; i < end && !common.empty(); ++i)
        if (layers[i]->polygons != layers[i - 1]->polygons)
            common = intersection(common, layers[i]->polygons);
    if (common.empty())
        return;

    const Polygons masks = apertures(common, pattern, span, std::max(spacing + width, 3 * width));
    if (masks.empty())
        return;
    for (size_t i = first + 1; i + 1 < end; ++i) {
        const SupportGeneratorLayer &layer = *layers[i];
        if (layer.bottom_print_z() < floor - EPSILON || layer.print_z > roof + EPSILON)
            continue;
        // A single perforated break plane immediately below the intact upper band.
        if (pattern == Pattern::Tabs && layers[i + 1]->print_z <= roof + EPSILON)
            continue;
        const double inset = pattern == Pattern::Arches ? span / 2. - (roof - layer.print_z) : 0.;
        if (span - 2 * inset < width)
            break;
        // Before the arch starts tapering, identical base footprints have the
        // same cutouts. Copy the previous result instead of clipping it again.
        if (inset <= 0 && !changes.empty() && changes.back().first + 1 == i &&
            layers[i - 1]->polygons == layer.polygons) {
            const Polygons &previous = changes.back().second;
            changes.emplace_back(i, previous);
            continue;
        }
        Polygons cut = inset > 0 ? diff(layer.polygons, offset(masks, -float(scale_(inset)))) :
                                   diff(layer.polygons, masks);
        if (!cut.empty())
            changes.emplace_back(i, std::move(cut));
    }
}

} // namespace detail

// Generate a candidate without mutating live layers. Only continuous, non-bridging
// base runs participate. A gap, contact or interface ends the current run.
inline Changes generate(const SupportGeneratorLayersPtr &layers, Pattern pattern, double extrusion_width_mm,
                        double base_spacing_mm)
{
    Changes result;
    if (pattern == Pattern::Disabled || !(extrusion_width_mm > 0) || !(base_spacing_mm > 0) ||
        !std::isfinite(extrusion_width_mm + base_spacing_mm))
        return result;
    auto usable = [](const SupportGeneratorLayer *l) {
        return l && l->layer_type == SupporLayerType::Base && !l->bridging && !l->polygons.empty() &&
               l->height > EPSILON && std::isfinite(l->height) && std::isfinite(l->print_z);
    };
    for (size_t i = 0; i < layers.size();) {
        if (!usable(layers[i])) {
            ++i;
            continue;
        }
        const size_t first = i++;
        while (i < layers.size() && usable(layers[i]) &&
               std::abs(layers[i]->bottom_print_z() - layers[i - 1]->print_z) <= EPSILON)
            ++i;
        if (i - first >= 3)
            detail::carve(layers, first, i, pattern, extrusion_width_mm, base_spacing_mm, result);
    }
    return result;
}

} // namespace Slic3r::SmartSupportGeometry
