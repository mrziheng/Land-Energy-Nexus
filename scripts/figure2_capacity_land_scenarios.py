from __future__ import annotations

import argparse
from pathlib import Path

import geopandas as gpd
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from common import (
    COMPONENT_DIR,
    DATA_DIR,
    DERIVED_DATA_DIR,
    ChinaMap,
    clean_columns,
    ensure_dir,
    grid_gdf_from_lon_lat,
    read_csv_clean,
    save_figure,
    set_style,
)


SCENARIO_LABELS = {
    "ConLS": "ConservativeLS",
    "Base": "Base",
    "OpenLS": "OpenLS",
}

REGION_COLUMNS = ["SC", "CC", "EC", "NC", "NE", "NW"]
REGION_LABELS = ["South", "Central", "East", "North", "Northeast", "Northwest"]
REGION_COLORS = {
    "South": sns.xkcd_rgb["blue"],
    "Central": sns.xkcd_rgb["bright blue"],
    "East": sns.xkcd_rgb["cornflower"],
    "North": sns.xkcd_rgb["periwinkle blue"],
    "Northeast": sns.xkcd_rgb["light periwinkle"],
    "Northwest": sns.xkcd_rgb["pale lilac"],
}
SCENARIO_EDGES = {
    "ConLS": "#1E88E5",
    "Base": "#00897B",
    "OpenLS": "#FDD835",
}


def load_resource_table(scenario: str, year: str, technology: str) -> pd.DataFrame:
    scen_dir = DATA_DIR / scenario / str(year)
    if technology == "wind":
        parts = [
            read_csv_clean(scen_dir / "onshore_attr_era5_cell_2019.csv"),
            read_csv_clean(scen_dir / "offshore_attr_era5_cell_2019.csv"),
        ]
    elif technology == "solar":
        parts = [
            read_csv_clean(scen_dir / "upv_attr_era5_cell_2019.csv"),
            read_csv_clean(scen_dir / "dpv_attr_era5_cell_2019.csv"),
        ]
    else:
        raise ValueError(f"Unknown technology: {technology}")

    table = pd.concat(parts, ignore_index=True)
    return table.groupby(["lon", "lat"], as_index=True).sum(numeric_only=True)


def capacity_difference(year: str, technology: str, scenario: str) -> pd.DataFrame:
    base = load_resource_table("Base", year, technology)
    other = load_resource_table(scenario, year, technology)
    diff = other["tot"].subtract(base["tot"], fill_value=0).rename("diff_cap").reset_index()
    diff = diff.loc[diff["diff_cap"] != 0].copy()
    diff["technology"] = technology
    diff["scenario"] = SCENARIO_LABELS[scenario]
    diff["year"] = int(year)
    return diff


def make_difference_gdf(df: pd.DataFrame) -> gpd.GeoDataFrame:
    return grid_gdf_from_lon_lat(df[["lon", "lat", "diff_cap", "technology", "scenario", "year"]])


def plot_difference_map(
    gdf: gpd.GeoDataFrame,
    china_map: ChinaMap,
    output_stem: Path,
    vmin: float,
    vmax: float,
) -> None:
    set_style(font_size=25)
    fig, ax = plt.subplots(figsize=(12.4, 8.6), dpi=600)
    china_map.draw_base(ax=ax, natn_fc="gainsboro")

    norm = mcolors.TwoSlopeNorm(vmin=vmin, vcenter=0, vmax=vmax)
    gdf.to_crs(china_map.crs).plot(
        ax=ax,
        column="diff_cap",
        cmap="seismic",
        norm=norm,
        linewidth=0,
        edgecolor="none",
        legend=False,
        rasterized=True,
    )
    china_map.add_hu_line(ax)
    china_map.add_colorbar(
        fig,
        vmax=vmax,
        vmin=vmin,
        label="Capacity difference (GW)",
        cmap="seismic",
        extend="both",
        loc=[0.225, 0.25, 0.20, 0.02],
        vertical=False,
        norm=norm,
    )
    save_figure(fig, output_stem)
    plt.close(fig)


def load_admin_capacity(technology: str) -> dict[str, pd.DataFrame]:
    filename = "we_cap_admin1.csv" if technology == "wind" else "pv_cap_admin1.csv"
    result: dict[str, pd.DataFrame] = {}
    for scenario in ["ConLS", "Base", "OpenLS"]:
        df = read_csv_clean(DATA_DIR / scenario / filename)
        df = clean_columns(df)
        df = df.set_index("scenario")
        result[scenario] = df
    return result


def export_admin_capacity_data(output_path: Path) -> None:
    records = []
    for technology in ["wind", "solar"]:
        tables = load_admin_capacity(technology)
        for scenario, df in tables.items():
            for year, row in df.iterrows():
                for region, label in zip(REGION_COLUMNS, REGION_LABELS):
                    records.append(
                        {
                            "technology": technology,
                            "scenario": SCENARIO_LABELS[scenario],
                            "year": int(year),
                            "region_code": region,
                            "region": label,
                            "capacity_gw": row[region],
                            "national_capacity_gw": row["natn"],
                        }
                    )
    ensure_dir(output_path.parent)
    pd.DataFrame.from_records(records).to_csv(output_path, index=False)


def plot_admin_panel(ax: plt.Axes, tables: dict[str, pd.DataFrame], show_legend: bool = False) -> None:
    years = tables["Base"].index.astype(int).to_numpy()
    x = np.arange(len(years))
    width = 0.25
    offsets = {"ConLS": -width, "Base": 0.0, "OpenLS": width}

    for scenario in ["ConLS", "Base", "OpenLS"]:
        df = tables[scenario].copy()
        positions = x + offsets[scenario]
        ax.bar(
            positions,
            df["natn"].to_numpy(),
            width,
            color="white",
            edgecolor=SCENARIO_EDGES[scenario],
            linewidth=2.5,
            label={
                "ConLS": "Conservative (left)",
                "Base": "Base (center)",
                "OpenLS": "Open (right)",
            }[scenario],
            zorder=2,
        )
        bottom = np.zeros(len(df))
        for region_col, region_label in zip(REGION_COLUMNS, REGION_LABELS):
            values = df[region_col].to_numpy()
            ax.bar(
                positions,
                values,
                width,
                bottom=bottom,
                color=REGION_COLORS[region_label],
                linewidth=0.1,
                label=region_label if scenario == "ConLS" else None,
                zorder=3,
            )
            bottom += values

    ax.set_ylim(0, 5200)
    ax.set_xlim(-0.5, len(years) - 0.5)
    ax.set_xticks(x)
    ax.set_xticklabels(years, rotation=90)
    ax.set_xlabel("Year")
    ax.set_ylabel("Capacity (GW)")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.minorticks_on()
    ax.tick_params(axis="y", which="major", length=8, color="black")
    ax.tick_params(axis="y", which="minor", length=4, color="black")
    ax.tick_params(axis="x", which="major", length=8, color="black")
    ax.tick_params(axis="x", which="minor", length=0, color="black")

    if show_legend:
        handles, labels = ax.get_legend_handles_labels()
        unique = {}
        for handle, label in zip(handles, labels):
            if label and label not in unique:
                unique[label] = handle
        order = [
            "Northwest",
            "Northeast",
            "North",
            "East",
            "Central",
            "South",
            "Open (right)",
            "Base (center)",
            "Conservative (left)",
        ]
        ax.legend(
            [unique[label] for label in order if label in unique],
            [label for label in order if label in unique],
            loc="upper left",
            bbox_to_anchor=(0, 1),
            borderaxespad=0,
            frameon=False,
        )


def plot_admin_capacity(output_stem: Path) -> None:
    set_style(font_size=35)
    fig, axes = plt.subplots(1, 2, figsize=(36, 14), dpi=400)
    plot_admin_panel(axes[0], load_admin_capacity("wind"), show_legend=True)
    plot_admin_panel(axes[1], load_admin_capacity("solar"), show_legend=False)
    fig.tight_layout()
    save_figure(fig, output_stem, dpi=400)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Figure 2 component panels.")
    parser.add_argument("--year", default="2060")
    args = parser.parse_args()

    output_dir = ensure_dir(COMPONENT_DIR / "figure2")
    derived_rows = []
    china_map = ChinaMap()
    china_map.bound_color = "gainsboro"

    panel_specs = [
        ("ConLS", "wind", "we_conls_diff_2060", -2.5, 2.5),
        ("OpenLS", "wind", "we_openls_diff_2060", -2.5, 2.5),
        ("ConLS", "solar", "pv_conls_diff_2060", -15, 15),
        ("OpenLS", "solar", "pv_openls_diff_2060", -15, 15),
    ]
    for scenario, technology, name, vmin, vmax in panel_specs:
        diff = capacity_difference(args.year, technology, scenario)
        derived_rows.append(diff)
        plot_difference_map(make_difference_gdf(diff), china_map, output_dir / name, vmin, vmax)

    ensure_dir(DERIVED_DATA_DIR)
    pd.concat(derived_rows, ignore_index=True).to_csv(
        DERIVED_DATA_DIR / "figure2_capacity_diff_2060.csv",
        index=False,
    )
    export_admin_capacity_data(DERIVED_DATA_DIR / "figure2_regional_vre_capacity.csv")
    plot_admin_capacity(output_dir / "vre_cap_admin_1")


if __name__ == "__main__":
    main()
