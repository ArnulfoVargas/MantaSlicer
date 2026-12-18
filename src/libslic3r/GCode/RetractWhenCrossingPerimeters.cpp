#include "../ClipperUtils.hpp"
#include "../Layer.hpp"
#include "../Polyline.hpp"
#include "libslic3r/Surface.hpp"
#include <vector>
#include "libslic3r/AABBTreeIndirect.hpp"
#include <cstddef>
#include "libslic3r/ExPolygon.hpp"
#include "libslic3r/BoundingBox.hpp"
#include "libslic3r/libslic3r.h"
#include <cassert>
#include "libslic3r/Polygon.hpp"

#include "RetractWhenCrossingPerimeters.hpp"
#include "libslic3r/Point.hpp"
#include "libslic3r/SurfaceCollection.hpp"

namespace Slic3r {

bool RetractWhenCrossingPerimeters::travel_inside_support(const SupportLayer &layer, const Polyline &travel)
{
    const size_t islands = layer.support_islands.size();
    const size_t count = islands + (layer.support_type == stInnerTree ? layer.base_areas.size() : 0);
    auto area = [&](size_t i) -> const ExPolygon & {
        return i < islands ? layer.support_islands[i] : layer.base_areas[i - islands];
    };

    // Avoid building an index for small collections. Keep the original predicate for degenerate paths.
    if (count < 16 || travel.points.size() < 2) {
        for (size_t i = 0; i < count; ++i)
            if (area(i).contains(travel))
                return true;
        return false;
    }

    // Support geometry is immutable during export. Store indices, never references into the polygons.
    if (m_support_layer != &layer) {
        std::vector<AABBTreeIndirect::BoundingBoxWrapper> boxes;
        boxes.reserve(count);
        for (size_t i = 0; i < count; ++i)
            boxes.emplace_back(i, get_extents(area(i)));
        m_support_tree.build_modify_input(boxes);
        m_support_layer = &layer;
    }

    const BoundingBox bounds = get_extents(travel);
    const AABBTree::BoundingBox query{bounds.min, bounds.max};
    bool found = false;
    AABBTreeIndirect::traverse(m_support_tree,
        [&](const AABBTree::Node &node) { return query.intersects(node.bbox); },
        [&](const AABBTree::Node &node) {
            found = area(node.idx).contains(travel);
            return !found;
        });
    return found;
}

bool RetractWhenCrossingPerimeters::travel_inside_internal_regions(const Layer &layer, const Polyline &travel)
{
    if (m_layer != &layer) {
        // Update cache.
        m_layer = &layer;
        m_internal_islands.clear();
        m_aabbtree_internal_islands.clear();
        // Collect expolygons of internal slices.
        for (const LayerRegion *layerm : layer.regions())
            for (const Surface &surface : layerm->get_slices().surfaces)
                if (surface.is_internal())
                    m_internal_islands.emplace_back(&surface.expolygon);
        // Calculate bounding boxes of internal slices.
        std::vector<AABBTreeIndirect::BoundingBoxWrapper> bboxes;
        bboxes.reserve(m_internal_islands.size());
        for (size_t i = 0; i < m_internal_islands.size(); ++ i)
            bboxes.emplace_back(i, get_extents(*m_internal_islands[i]));
        // Build AABB tree over bounding boxes of internal slices.
        m_aabbtree_internal_islands.build_modify_input(bboxes);
    }

    BoundingBox           bbox_travel = get_extents(travel);
    AABBTree::BoundingBox bbox_travel_eigen{ bbox_travel.min, bbox_travel.max };
    int result = -1;
    bbox_travel.offset(SCALED_EPSILON);
    AABBTreeIndirect::traverse(m_aabbtree_internal_islands, 
        [&bbox_travel_eigen](const AABBTree::Node &node) {
            return bbox_travel_eigen.intersects(node.bbox);
        },
        [&travel, &bbox_travel, &result, &islands = m_internal_islands](const AABBTree::Node &node) {
            assert(node.is_leaf());
            assert(node.is_valid());
            Polygons clipped = ClipperUtils::clip_clipper_polygons_with_subject_bbox(*islands[node.idx], bbox_travel);
            if (diff_pl(travel, clipped).empty()) {
                // Travel path is completely inside an "internal" island. Don't retract.
                result = int(node.idx);
                // Stop traversal.
                return false;
            }
            // Continue traversal.
            return true;
        });
    return result != -1;
}

} // namespace Slic3r
