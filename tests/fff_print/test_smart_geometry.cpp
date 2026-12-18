#include <catch2/catch_test_macros.hpp>
#include <catch2/generators/catch_generators.hpp>
#include "libslic3r/ClipperUtils.hpp"
#include "libslic3r/Support/SmartSupportGeometry.hpp"

#include <cstddef>
#include <vector>

using namespace Slic3r;
using namespace Slic3r::SmartSupportGeometry;

namespace {
Polygons box(double x, double y, double side)
{
    return {Polygon{Point::new_scale(x, y), Point::new_scale(x + side, y),
                    Point::new_scale(x + side, y + side), Point::new_scale(x, y + side)}};
}

struct Column {
    std::vector<SupportGeneratorLayer> storage;
    SupportGeneratorLayersPtr layers;
    explicit Column(size_t count, double side = 24.) : storage(count)
    {
        for (size_t i = 0; i < count; ++i) {
            auto &layer = storage[i];
            layer.layer_type = SupporLayerType::Base;
            layer.height     = 0.2;
            layer.print_z    = (i + 1) * layer.height;
            layer.polygons   = box(-12, -12, side);
            layers.push_back(&layer);
        }
    }
};
} // namespace

TEST_CASE("Support apertures preserve the outer rim, caps and existing holes", "[SmartGeometry]")
{
    const Pattern pattern = GENERATE(Pattern::Windows, Pattern::Arches, Pattern::Folds, Pattern::Tabs);
    Column column(80, 48.);
    const Polygons original = diff(box(-12, -12, 48.), box(8, 8, 8.));
    for (auto *layer : column.layers)
        layer->polygons = original;
    const Changes changes = generate(column.layers, pattern, 0.4, 2.5);
    REQUIRE_FALSE(changes.empty());
    const Polygons interior = offset(original, -float(scale_(2.5)));
    for (const auto &[i, candidate] : changes) {
        REQUIRE(i >= 6);
        REQUIRE(i < column.layers.size() - 6);
        CHECK(column.layers[i]->polygons == original);
        CHECK(area(candidate) < area(original));
        CHECK(diff(candidate, original).empty());
        CHECK(diff(diff(original, candidate), interior).empty());
    }
}

TEST_CASE("Pointed support arches narrow toward the roof while tabs affect a single plane", "[SmartGeometry]")
{
    Column column(60);
    const Changes arches = generate(column.layers, Pattern::Arches, 0.4, 2.5);
    REQUIRE(arches.size() > 1);
    CHECK(area(arches.back().second) > area(arches.front().second));
    for (size_t i = 1; i < arches.size(); ++i)
        CHECK(diff(arches[i - 1].second, arches[i].second).empty());
    CHECK(generate(column.layers, Pattern::Tabs, 0.4, 2.5).size() == 1);
}

TEST_CASE("Discontinuous or narrow support columns keep the original geometry", "[SmartGeometry]")
{
    Column column(20);
    CHECK(generate(column.layers, Pattern::Disabled, 0.4, 2.5).empty());
    CHECK(generate(column.layers, Pattern::Windows, 0., 2.5).empty());
    CHECK(generate(Column(40, 5.).layers, Pattern::Windows, 0.4, 2.5).empty());
    REQUIRE_FALSE(generate(column.layers, Pattern::Windows, 0.4, 2.5).empty());
    enum class Obstacle { Interface, Gap, Narrow, Bridge };
    switch (GENERATE(Obstacle::Interface, Obstacle::Gap, Obstacle::Narrow, Obstacle::Bridge)) {
    case Obstacle::Interface: column.layers[10]->layer_type = SupporLayerType::TopInterface; break;
    case Obstacle::Gap:       column.layers.erase(column.layers.begin() + 10); break;
    case Obstacle::Narrow:    column.layers[10]->polygons = box(10, -12, 24.); break;
    case Obstacle::Bridge:    column.layers[10]->bridging = true; break;
    }
    CHECK(generate(column.layers, Pattern::Windows, 0.4, 2.5).empty());
}
