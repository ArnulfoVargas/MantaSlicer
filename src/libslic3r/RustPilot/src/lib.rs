#[repr(C)]
pub struct Grid {
    columns: u32,
    rows: u32,
    status: u32,
}

const OK: u32 = 0;
const TOO_SMALL: u32 = 1;
const OVER_BUDGET: u32 = 2;
const USE_CPP: u32 = 3;

impl Grid {
    fn decision(status: u32) -> Self {
        Self {
            columns: 0,
            rows: 0,
            status,
        }
    }
}

#[no_mangle]
pub extern "C" fn manta_aperture_grid_v1(
    dx: f64,
    dy: f64,
    width: f64,
    depth: f64,
    web: f64,
    budget: u32,
) -> Grid {
    let valid_mm = |x: f64| x.is_finite() && x >= 0.0;
    if ![dx, dy, width, depth, web].into_iter().all(valid_mm)
        || width == 0.0
        || depth == 0.0
        || budget > 4096
    {
        return Grid::decision(USE_CPP);
    }
    if dx < width || dy < depth {
        return Grid::decision(TOO_SMALL);
    }
    let nx = ((dx + web) / (width + web)).floor();
    let ny = ((dy + web) / (depth + web)).floor();
    if !nx.is_finite() || !ny.is_finite() || nx < 1.0 || ny < 1.0 {
        return Grid::decision(USE_CPP);
    }
    if nx * ny > f64::from(budget) {
        return Grid::decision(OVER_BUDGET);
    }
    Grid {
        columns: nx as u32,
        rows: ny as u32,
        status: OK,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn respects_boundaries_and_budget() {
        let g = manta_aperture_grid_v1(11.0, 7.0, 3.0, 3.0, 1.0, 6);
        assert_eq!((g.columns, g.rows, g.status), (3, 2, OK));
        assert_eq!(
            manta_aperture_grid_v1(11.0, 7.0, 3.0, 3.0, 1.0, 5).status,
            OVER_BUDGET
        );
        assert_eq!(
            manta_aperture_grid_v1(2.0, 7.0, 3.0, 3.0, 1.0, 0).status,
            TOO_SMALL
        );
        assert_eq!(
            manta_aperture_grid_v1(1.0, 1.0, 1.0, 1.0, 0.0, 0).status,
            OVER_BUDGET
        );
    }

    #[test]
    fn delegates_unsupported_inputs_to_cpp() {
        for dx in [f64::NAN, f64::INFINITY, -1.0] {
            assert_eq!(
                manta_aperture_grid_v1(dx, 7.0, 3.0, 3.0, 1.0, 6).status,
                USE_CPP
            );
        }
        assert_eq!(
            manta_aperture_grid_v1(f64::MAX, 7.0, 3.0, 3.0, f64::MAX, 6).status,
            USE_CPP
        );
        assert_eq!(
            manta_aperture_grid_v1(11.0, 7.0, 0.0, 3.0, 1.0, 6).status,
            USE_CPP
        );
        assert_eq!(
            manta_aperture_grid_v1(11.0, 7.0, 3.0, 3.0, 1.0, 4097).status,
            USE_CPP
        );
    }
}
