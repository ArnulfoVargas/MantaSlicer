#pragma once

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct MantaApertureGrid {
    uint32_t columns;
    uint32_t rows;
    uint32_t status;
} MantaApertureGrid;

enum {
    MANTA_GRID_OK = 0,
    MANTA_GRID_TOO_SMALL = 1,
    MANTA_GRID_OVER_BUDGET = 2,
    MANTA_GRID_USE_CPP = 3
};

// Dimensions are in mm; valid budget range is 0..4096. No allocation or pointers.
MantaApertureGrid manta_aperture_grid_v1(double dx, double dy, double width, double depth,
                                       double web, uint32_t budget);

#ifdef __cplusplus
}
#endif
