# Data manifest

This folder contains only the input data needed by the cleaned figure scripts.

## Scenario folders

Each of `Base/`, `ConLS/`, and `OpenLS/` contains:

- `we_cap_admin1.csv`: regional wind capacity by model year.
- `pv_cap_admin1.csv`: regional solar capacity by model year.
- `power_struc_nation.csv`: national generator and storage capacity by model year.
- `trans_cap_dist.csv`: long-distance transmission capacity by model year.
- `grid_sp_attr.csv`: grid-level electricity-price summary statistics by model year.
- `2060/*_attr_era5_cell_2019.csv`: 2060 grid-cell VRE resource tables with `tot` and `cap_sp` columns.
- `2060/sp_prof.pkl`: 2060 hourly provincial electricity-price profiles.

## Shared files

- `obj_delta.csv`: SCOE change relative to the Base scenario.
- `geo/Base/`: minimal China map base layers used by the cleaned map utilities.

The large elevation raster, GPKG intermediates, weather-sensitivity files, and unused validation inputs were intentionally left out.
