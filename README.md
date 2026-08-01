# Land-Energy Nexus Figure Reproduction Package

This repository contains the cleaned data and scripts needed to reproduce Figures 2--5 of the manuscript. Figure 1 and Extended Data Figure 1 are conceptual schematics and are therefore not included in the numerical figure workflow.

## Quick start

```powershell
git clone https://github.com/mrziheng/Land-Energy-Nexus.git
cd Land-Energy-Nexus
python -m pip install -r requirements.txt
python scripts/run_all.py
```

The unified runner recreates all intermediate panels, composes the final figures, writes only the four publication PDFs to `outputs/`, and removes the temporary build files.

## Repository structure

- `data/`: Minimal inputs required by the figure scripts, including scenario results, grid-cell VRE attributes, hourly electricity-price profiles, and China map layers.
- `scripts/`: One cleaned plotting script per manuscript figure, plus shared utilities and the unified runner.
- `latex/`: Standalone LaTeX files used to compose Figures 2, 3, and 5.
- `outputs/`: The regenerated `figure2.pdf`, `figure3.pdf`, `figure4.pdf`, and `figure5.pdf` files.

## Figure-script map

| Final figure | Script | Main inputs | Output |
| --- | --- | --- | --- |
| Figure 2: land-scenario capacity differences and regional VRE capacity | `scripts/figure2_capacity_land_scenarios.py` | 2060 grid-cell VRE attributes and regional wind/solar capacity | `outputs/figure2.pdf` |
| Figure 3: resource shadow prices | `scripts/figure3_shadow_prices.py` | 2030--2060 grid-cell `cap_sp` values and map layers | `outputs/figure3.pdf` |
| Figure 4: power structure and system-cost changes | `scripts/figure4_power_structure.py` | National power structure, transmission capacity, and SCOE changes | `outputs/figure4.pdf` |
| Figure 5: electricity-price patterns | `scripts/figure5_price_patterns.py` | Provincial price statistics and 2060 hourly price profiles | `outputs/figure5.pdf` |

## Figure 3 data treatment

Panels a and b use the 2060 ConservativeLS files. Panels c--e combine onshore and offshore wind into the wind distribution and utility-scale and distributed PV into the solar distribution for each scenario and planning year. The kernel density estimates use all finite, strictly positive shadow prices (`cap_sp > 0`); zero-valued constraints are excluded from the displayed distributions.

The 2030--2055 resource files retain only `lon`, `lat`, and `cap_sp`. The 2060 files also retain `tot`, which is required by the Figure 2 capacity-difference maps. Figure 3 explicitly selects only its required columns.

## Reproducibility environment

The final workflow was verified with Python 3.12.10 and the direct package versions pinned in `requirements.txt`. Figure composition requires a working LaTeX installation with `xelatex` or `pdflatex` on `PATH`.

## Data and map notes

The data manifest is provided in `data/README.md`. Public input datasets are cited in the manuscript and Supplementary Information. Chinese provincial boundaries in the map layers were redrawn with reference to the Tianditu standard map (approval no. GS(2024)0605; https://www.tianditu.gov.cn).
