# VRE Land-Use Figure Package

This directory provides a cleaned, reproducible figure package for the final figures used in the manuscript. It keeps only the data and scripts needed to reproduce the selected figures, while excluding exploratory notebooks, temporary outputs, validation plots, and unrelated intermediate files.

## Quick Start

```powershell
cd Land-Energy-Nexus
python scripts/run_all.py
python scripts/compile_latex.py
```

`run_all.py` regenerates the Python-based figure panels and companion CSV files. `compile_latex.py` combines the Figure 2, Figure 3, and Figure 5 component panels into final standalone PDFs. Figure 4 is generated directly as a complete figure by Python.

## Directory Structure

- `data/`: Minimal input data required by the cleaned figure scripts, including scenario CSV files, 2060 grid-cell VRE attributes, hourly electricity-price profiles, and China map base layers.
- `scripts/`: Cleaned Python plotting scripts converted from the final notebook/script workflow.
- `latex/`: Standalone TikZ/LaTeX files used to compose Figure 2, Figure 3, and Figure 5.
- `outputs/components/`: Regenerated single-panel PDF/JPG files.
- `outputs/data/`: Companion CSV files exported during plotting for value checks and manuscript traceability.
- `outputs/final/`: Regenerated final figure files.
- `reference/`: Published/reference component panels and final figures copied from the original manuscript figure directories for comparison.

## Figure-Script Map

| Final figure | Script | Main inputs | Main outputs |
| --- | --- | --- | --- |
| Figure 2: land-scenario capacity differences and regional VRE capacity | `scripts/figure2_capacity_land_scenarios.py` | `data/*/2060/*_attr_era5_cell_2019.csv`, `data/*/we_cap_admin1.csv`, `data/*/pv_cap_admin1.csv`, `data/geo/Base/*` | `outputs/components/figure2/*.pdf`, `outputs/data/figure2_*.csv`, `outputs/final/figure2.pdf` |
| Figure 3: resource shadow prices | `scripts/figure3_shadow_prices.py` | 2060 resource `cap_sp` columns, map base layers, preserved final KDE panels | `outputs/components/figure3/*.pdf`, `outputs/data/figure3_*.csv`, `outputs/final/figure3.pdf` |
| Figure 4: power structure and system-cost changes | `scripts/figure4_power_structure.py` | `power_struc_nation.csv`, `trans_cap_dist.csv`, `obj_delta.csv` | `outputs/final/figure4_power_structure.pdf`, `outputs/data/figure4_*.csv` |
| Figure 5: electricity-price patterns | `scripts/figure5_price_patterns.py` | `grid_sp_attr.csv`, `2060/sp_prof.pkl` | `outputs/components/figure5/*.pdf`, `outputs/data/figure5_*.csv`, `outputs/final/figure5.pdf` |

## Reproducibility Notes

The cleaned scripts are designed to run from the repository root and use only relative paths inside this package. The plotting pipeline exports companion data tables to `outputs/data/` so that figure values can be checked independently of the rendered graphics.

The current regenerated final files are:

```text
outputs/final/figure2.pdf
outputs/final/figure3.pdf
outputs/final/figure4_power_structure.pdf
outputs/final/figure4_power_structure.jpg
outputs/final/figure5.pdf
```

## Important Note on Figure 3

The cleaned input data include the 2060 grid-cell resource shadow prices used to regenerate the top map panels of Figure 3. However, the full 2030-2060 wind and solar sample tables needed to regenerate the three lower KDE panels from raw values were not found in the available `Vis` or `Response/Vis` data folders.

To keep the final figure reconstructable, the published KDE panels are preserved in:

```text
reference/components/figure3/
```

`scripts/figure3_shadow_prices.py` copies these panels into:

```text
outputs/components/figure3/
```

The script still exports the available 2060 shadow-price data to:

```text
outputs/data/figure3_shadow_price_2060_samples.csv
outputs/data/figure3_pv_bivariate_classes_2060.csv
```

If the original 2030-2055 resource-constraint shadow-price samples are recovered later, the Figure 3 KDE panels can be moved fully into the Python regeneration workflow.

## Provenance

- Cleaned scripts were derived from the final plotting code in `Vis/`.
- Scenario inputs were taken from `Vis/data/`, which matches the final figure workflow.
- Published component PDFs used for comparison and Figure 3 KDE staging were copied from `Paper/Figures/figin/`.
- Final reference PDFs were copied from `Paper/Figures/` and `Vis/fig/`.

## Dependencies

Install the Python packages listed in `requirements.txt`:

```powershell
pip install -r requirements.txt
```

The LaTeX composition step requires `xelatex` or `pdflatex` to be available on `PATH`. If LaTeX is unavailable, the Python-generated component PDF/JPG files and companion CSV files can still be produced with `python scripts/run_all.py`.
