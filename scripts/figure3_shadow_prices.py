from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import geopandas as gpd
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import pandas as pd

from common import (
    COMPONENT_DIR,
    DATA_DIR,
    DERIVED_DATA_DIR,
    ROOT,
    ChinaMap,
    ensure_dir,
    grid_gdf_from_lon_lat,
    read_csv_clean,
    save_figure,
    set_style,
)


BIVAR_COLORS = {
    "00": "#ffffff",
    "01": "#dbe9f6",
    "02": "#b7d5f0",
    "03": "#92c1e9",
    "04": "#6eaddf",
    "10": "#f6dbdb",
    "11": "#dbcfcf",
    "12": "#b7c3d0",
    "13": "#92b7cd",
    "14": "#6eabc8",
    "20": "#f0b7b7",
    "21": "#d0b0b0",
    "22": "#a0a0c0",
    "23": "#8080c0",
    "24": "#6060c0",
    "30": "#e99292",
    "31": "#cd9292",
    "32": "#a092b7",
    "33": "#8080b7",
    "34": "#6060b7",
    "40": "#df6e6e",
    "41": "#c86e6e",
    "42": "#b76ea0",
    "43": "#9255a8",
    "44": "#7040a0",
}


def load_resource_gdfs(scenario: str, year: str, cell_size: float = 0.25) -> tuple[gpd.GeoDataFrame, ...]:
    scenario_dir = DATA_DIR / scenario / str(year)
    upv = grid_gdf_from_lon_lat(read_csv_clean(scenario_dir / "upv_attr_era5_cell_2019.csv"), cell_size)
    dpv = grid_gdf_from_lon_lat(read_csv_clean(scenario_dir / "dpv_attr_era5_cell_2019.csv"), cell_size)
    onshore = grid_gdf_from_lon_lat(read_csv_clean(scenario_dir / "onshore_attr_era5_cell_2019.csv"), cell_size)
    offshore = grid_gdf_from_lon_lat(read_csv_clean(scenario_dir / "offshore_attr_era5_cell_2019.csv"), cell_size)
    wind = gpd.GeoDataFrame(pd.concat([onshore, offshore], ignore_index=True), geometry="geometry", crs="epsg:4326")
    return upv, dpv, wind


def capsp_class(value: float) -> int:
    if value < 5:
        return 0
    if value < 40:
        return 1
    if value < 80:
        return 2
    if value < 120:
        return 3
    return 4


def prepare_pv_bivariate(upv: gpd.GeoDataFrame, dpv: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    dpv_cap = dpv[["lon", "lat", "cap_sp"]].rename(columns={"cap_sp": "capsp_dpv"})
    pv = upv.merge(dpv_cap, on=["lon", "lat"], how="left")
    pv["capsp_dpv"] = pv["capsp_dpv"].fillna(0.0)
    pv = pv.loc[(pv["capsp_dpv"] > 0) | (pv["cap_sp"] > 0)].copy()
    pv["x_class"] = pv["cap_sp"].apply(capsp_class)
    pv["y_class"] = pv["capsp_dpv"].apply(capsp_class)
    pv["bivar_class"] = pv["y_class"].astype(str) + pv["x_class"].astype(str)
    pv["color"] = pv["bivar_class"].map(BIVAR_COLORS)
    return pv


def export_2060_shadow_price_samples(year: str, output_path: Path) -> None:
    records = []
    for scenario in ["Base", "ConLS", "OpenLS"]:
        scen_dir = DATA_DIR / scenario / str(year)
        for technology, files in {
            "wind": ["onshore_attr_era5_cell_2019.csv", "offshore_attr_era5_cell_2019.csv"],
            "solar": ["upv_attr_era5_cell_2019.csv", "dpv_attr_era5_cell_2019.csv"],
        }.items():
            for file in files:
                df = read_csv_clean(scen_dir / file)
                subset = df[["lon", "lat", "grid", "tot", "cap_sp"]].copy()
                subset["scenario"] = {"ConLS": "ConservativeLS", "Base": "Base", "OpenLS": "OpenLS"}[scenario]
                subset["technology"] = technology
                subset["source_file"] = file
                subset["year"] = int(year)
                records.append(subset)
    ensure_dir(output_path.parent)
    pd.concat(records, ignore_index=True).to_csv(output_path, index=False)


def plot_wind_map(wind: gpd.GeoDataFrame, china_map: ChinaMap, output_stem: Path) -> None:
    set_style(font_size=25)
    fig, ax = plt.subplots(figsize=(12.4, 8.6), dpi=600)
    china_map.draw_base(ax=ax, natn_fc="gainsboro", add_south=True)
    wind = wind.loc[wind["cap_sp"] > 0].copy()
    wind.to_crs(china_map.crs).plot(
        ax=ax,
        column="cap_sp",
        vmax=400,
        vmin=0,
        cmap="viridis_r",
        linewidth=0,
        edgecolor="none",
        rasterized=True,
    )
    china_map.add_colorbar(
        fig,
        vmax=400,
        label="Shadow price (yuan/kW)",
        vmin=0,
        cmap="viridis_r",
        loc=[0.08, 0.12, 0.30, 0.025],
        vertical=False,
        extend="max",
    )
    save_figure(fig, output_stem)
    plt.close(fig)


def plot_pv_map(pv: gpd.GeoDataFrame, china_map: ChinaMap, output_stem: Path) -> None:
    set_style(font_size=25)
    fig, ax = plt.subplots(figsize=(12.4, 8.6), dpi=600)
    china_map.draw_base(ax=ax, natn_fc="gainsboro", add_south=True)
    pv.to_crs(china_map.crs).plot(
        ax=ax,
        color=pv["color"],
        edgecolor="none",
        linewidth=0,
        rasterized=True,
    )

    legend_ax = ax.inset_axes((0.04, 0.135, 0.25, 0.2))
    for i in range(5):
        for j in range(5):
            legend_ax.add_patch(mpatches.Rectangle((j, i), 1, 1, color=BIVAR_COLORS[f"{i}{j}"], ec="none"))
    legend_ax.set_xticks([0, 1, 2, 3, 4])
    legend_ax.set_xticklabels(["0", "5", "40", "80", "120+"], fontsize=15, rotation=90)
    legend_ax.set_xlabel("UPV (yuan/kW)->", fontsize=20, labelpad=15)
    legend_ax.set_yticks([0, 1, 2, 3, 4])
    legend_ax.set_yticklabels(["0", "5", "40", "80", "120+"], fontsize=15)
    legend_ax.set_ylabel("DPV (yuan/kW)->", fontsize=20, labelpad=15)
    legend_ax.set_xlim(-0.5, 5.5)
    legend_ax.set_ylim(-0.5, 5.5)
    legend_ax.set_aspect("equal")
    legend_ax.set_frame_on(False)
    save_figure(fig, output_stem)
    plt.close(fig)


def stage_reference_distribution_panels(output_dir: Path) -> None:
    source_dir = ROOT / "reference" / "components" / "figure3"
    for name in ["cap_sp_con.pdf", "cap_sp_base.pdf", "cap_sp_open.pdf"]:
        src = source_dir / name
        if src.exists():
            shutil.copy2(src, output_dir / name)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Figure 3 shadow-price component panels.")
    parser.add_argument("--scenario", default="ConLS", help="Scenario for the 2060 map panels.")
    parser.add_argument("--year", default="2060")
    parser.add_argument(
        "--skip-reference-distributions",
        action="store_true",
        help="Do not copy the published cap_sp_con/base/open panels into outputs.",
    )
    args = parser.parse_args()

    output_dir = ensure_dir(COMPONENT_DIR / "figure3")
    export_2060_shadow_price_samples(args.year, DERIVED_DATA_DIR / "figure3_shadow_price_2060_samples.csv")

    upv, dpv, wind = load_resource_gdfs(args.scenario, args.year)
    pv = prepare_pv_bivariate(upv, dpv)
    pv.drop(columns="geometry").to_csv(DERIVED_DATA_DIR / "figure3_pv_bivariate_classes_2060.csv", index=False)

    china_map = ChinaMap()
    china_map.bound_color = "dimgrey"
    scenario_slug = "conls" if args.scenario == "ConLS" else args.scenario.lower()
    plot_wind_map(wind, china_map, output_dir / f"we_capsp_{scenario_slug}_{args.year}")
    plot_pv_map(pv, china_map, output_dir / f"pv_capsp_{scenario_slug}_{args.year}")

    if not args.skip_reference_distributions:
        stage_reference_distribution_panels(output_dir)


if __name__ == "__main__":
    main()
