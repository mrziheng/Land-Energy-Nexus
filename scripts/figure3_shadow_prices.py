from __future__ import annotations

import argparse
from pathlib import Path

import geopandas as gpd
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from common import (
    COMPONENT_DIR,
    DATA_DIR,
    MapViser,
    ensure_dir,
    grid_geodataframe,
    read_csv_clean,
)


SCENARIO_LABELS = {
    "ConLS": "ConservativeLS",
    "Base": "Base",
    "OpenLS": "OpenLS",
}
YEARS = [2030, 2035, 2040, 2045, 2050, 2055, 2060]
RESOURCE_FILES = {
    "onshore": "onshore_attr_era5_cell_2019.csv",
    "offshore": "offshore_attr_era5_cell_2019.csv",
    "upv": "upv_attr_era5_cell_2019.csv",
    "dpv": "dpv_attr_era5_cell_2019.csv",
}

BIVAR_COLORS = {
    "00": "#ffffff", "01": "#dbe9f6", "02": "#b7d5f0", "03": "#92c1e9", "04": "#6eaddf",
    "10": "#f6dbdb", "11": "#dbcfcf", "12": "#b7c3d0", "13": "#92b7cd", "14": "#6eabc8",
    "20": "#f0b7b7", "21": "#d0b0b0", "22": "#a0a0c0", "23": "#8080c0", "24": "#6060c0",
    "30": "#e99292", "31": "#cd9292", "32": "#a092b7", "33": "#8080b7", "34": "#6060b7",
    "40": "#df6e6e", "41": "#c86e6e", "42": "#b76ea0", "43": "#9255a8", "44": "#7040a0",
}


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


def load_map_data(
    scenario: str,
    year: int,
) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    scenario_dir = DATA_DIR / scenario / str(year)
    tables = {
        technology: read_csv_clean(
            scenario_dir / filename,
            usecols=["lon", "lat", "cap_sp"],
        )
        for technology, filename in RESOURCE_FILES.items()
    }
    gdfs = {technology: grid_geodataframe(frame) for technology, frame in tables.items()}

    wind = gpd.GeoDataFrame(
        pd.concat([gdfs["onshore"], gdfs["offshore"]], ignore_index=True),
        geometry="geometry",
        crs="epsg:4326",
    )
    wind = wind.loc[wind["cap_sp"] > 0].copy()

    dpv_cap = gdfs["dpv"][["lon", "lat", "cap_sp"]].rename(
        columns={"cap_sp": "capsp_dpv"}
    )
    pv = gdfs["upv"].merge(dpv_cap, on=["lon", "lat"], how="left")
    pv["capsp_dpv"] = pv["capsp_dpv"].fillna(0.0)
    pv = pv.loc[(pv["capsp_dpv"] > 0) | (pv["cap_sp"] > 0)].copy()
    pv["x_class"] = pv["cap_sp"].apply(capsp_class)
    pv["y_class"] = pv["capsp_dpv"].apply(capsp_class)
    pv["bivar_class"] = pv["y_class"].astype(str) + pv["x_class"].astype(str)
    pv["color"] = pv["bivar_class"].map(BIVAR_COLORS)
    return wind, pv


def plot_pv_map(pv: gpd.GeoDataFrame, map_vis: MapViser, output_stem: Path) -> None:
    with plt.rc_context():
        plt.rcParams["font.family"] = "Arial"
        plt.rcParams["font.size"] = 25
        plt.rcParams["pdf.fonttype"] = 42

        fig, ax = plt.subplots(figsize=(12.4, 8.6), dpi=600)
        map_vis.draw_base(fig=fig, ax=ax, natn_fc="gainsboro")
        pv.to_crs(map_vis.crs).plot(
            color=pv["color"],
            edgecolor="none",
            linewidth=0.25,
            ax=ax,
        )
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_frame_on(False)

        legend_ax = ax.inset_axes((0.042, 0.1085, 0.2, 0.2))
        for i in range(5):
            for j in range(5):
                legend_ax.add_patch(
                    mpatches.Rectangle(
                        (j, i),
                        1,
                        1,
                        color=BIVAR_COLORS[f"{i}{j}"],
                        edgecolor="silver",
                        linewidth=0.5,
                    )
                )
        legend_ax.set_xticks([0, 1, 2, 3, 4])
        legend_ax.set_xticklabels(["0", "5", "40", "80", "120+"], fontsize=15)
        legend_ax.set_xlabel("UPV (yuan/kW)→", fontsize=18, labelpad=15)
        for label in legend_ax.get_xticklabels():
            label.set_rotation(90)
            label.set_horizontalalignment("center")
        legend_ax.set_yticks([0, 1, 2, 3, 4])
        legend_ax.set_yticklabels(["0", "5", "40", "80", "120+"], fontsize=15)
        legend_ax.set_ylabel("DPV (yuan/kW)→", fontsize=18, labelpad=15)
        legend_ax.set_xlim(-0.5, 5.5)
        legend_ax.set_ylim(-0.5, 5.5)
        legend_ax.set_aspect("equal")
        legend_ax.set_frame_on(False)

        fig.savefig(output_stem.with_suffix(".pdf"), bbox_inches="tight")
        plt.close(fig)


def plot_wind_map(wind: gpd.GeoDataFrame, map_vis: MapViser, output_stem: Path) -> None:
    with plt.rc_context():
        plt.rcParams["font.family"] = "Arial"
        plt.rcParams["font.size"] = 25
        plt.rcParams["pdf.fonttype"] = 42

        cmap = "viridis_r"
        fig, ax = plt.subplots(figsize=(12.4, 8.6), dpi=600)
        map_vis.draw_base(
            fig=fig,
            ax=ax,
            natn_fc="gainsboro",
            grid_ec="white",
            natn_ec="gainsboro",
        )
        wind.to_crs(map_vis.crs).plot(
            ax=ax,
            column="cap_sp",
            vmax=400,
            cmap=cmap,
            zorder=3,
        )
        map_vis.add_colorbar(
            fig=fig,
            vmax=400,
            label="Shadow price (yuan/kW)",
            cmap=cmap,
            loc=[0.225, 0.25, 0.2, 0.02],
            vertical=False,
            extend="max",
        )

        fig.savefig(output_stem.with_suffix(".pdf"), bbox_inches="tight")
        plt.close(fig)


def load_distribution_samples(scenario: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    wind_samples = []
    solar_samples = []
    for year in YEARS:
        scenario_dir = DATA_DIR / scenario / str(year)
        attr = {
            technology: read_csv_clean(
                scenario_dir / filename,
                usecols=["cap_sp"],
            )
            for technology, filename in RESOURCE_FILES.items()
        }
        wind = pd.concat([attr["onshore"][["cap_sp"]], attr["offshore"][["cap_sp"]]])
        solar = pd.concat([attr["upv"][["cap_sp"]], attr["dpv"][["cap_sp"]]])
        # KDEs describe the distribution conditional on a binding constraint.
        # Retain every strictly positive shadow price and exclude only exact
        # zeros, which represent non-binding capacity constraints.
        wind = wind.loc[wind["cap_sp"] > 0].copy()
        solar = solar.loc[solar["cap_sp"] > 0].copy()
        wind["scen"] = year
        solar["scen"] = year
        wind_samples.append(wind)
        solar_samples.append(solar)
    return pd.concat(wind_samples), pd.concat(solar_samples)


def plot_distribution_panel(
    wind: pd.DataFrame,
    solar: pd.DataFrame,
    scenario_name: str,
    output_stem: Path,
) -> None:
    with plt.rc_context():
        # Preserve the original white plotting area; the dashed grid is added
        # explicitly below rather than through Seaborn's grey darkgrid style.
        sns.set_theme(style="white")
        plt.rcParams["font.family"] = "Arial"
        plt.rcParams["pdf.fonttype"] = 42
        fig, axes = plt.subplots(1, 2, figsize=(18, 5))
        fig.patch.set_facecolor("white")
        for ax in axes:
            ax.set_facecolor("white")
        palette = sns.color_palette("RdPu", n_colors=len(YEARS))

        sns.kdeplot(
            data=wind,
            x="cap_sp",
            hue="scen",
            fill=True,
            palette=palette,
            alpha=0.3,
            linewidth=1.5,
            common_norm=False,
            ax=axes[0],
        )
        axes[0].set_xlabel("Shadow Price of Resource Constraint (yuan/kW)", fontsize=18)
        axes[0].set_ylabel("Density", fontsize=18)
        axes[0].grid(True, linestyle="--", alpha=0.5)
        axes[0].set_xlim(0, 600)
        axes[0].get_legend().set_title("Wind")
        axes[0].get_legend().get_title().set_fontsize(15)
        for text in axes[0].get_legend().get_texts():
            text.set_fontsize(14)
        axes[0].spines["top"].set_visible(False)
        axes[0].spines["right"].set_visible(False)
        axes[0].minorticks_on()
        axes[0].tick_params(axis="y", which="major", length=8, color="black", labelsize=16)
        axes[0].tick_params(axis="y", which="minor", length=4, color="black")
        axes[0].tick_params(axis="x", which="minor", bottom=False)
        axes[0].tick_params(axis="x", rotation=0, labelsize=16)

        sns.kdeplot(
            data=solar,
            x="cap_sp",
            hue="scen",
            fill=True,
            palette=palette,
            alpha=0.3,
            linewidth=1.5,
            common_norm=False,
            ax=axes[1],
        )
        axes[1].set_xlabel("Shadow Price of Resource Constraint (yuan/kW)", fontsize=18)
        axes[1].set_ylabel("")
        axes[1].grid(True, linestyle="--", alpha=0.5)
        axes[1].set_xlim(0, 150)
        axes[1].get_legend().set_title("Solar")
        axes[1].get_legend().get_title().set_fontsize(15)
        for text in axes[1].get_legend().get_texts():
            text.set_fontsize(14)
        axes[1].spines["top"].set_visible(False)
        axes[1].spines["right"].set_visible(False)
        axes[1].minorticks_on()
        axes[1].tick_params(axis="y", which="major", length=8, color="black", labelsize=16)
        axes[1].tick_params(axis="y", which="minor", length=4, color="black")
        axes[1].tick_params(axis="x", which="minor", bottom=False)
        axes[1].tick_params(axis="x", rotation=0, labelsize=16)

        fig.suptitle(scenario_name, fontsize=22, fontweight="bold", y=0.975)
        # Use the available panel height more efficiently.  Explicit margins
        # enlarge the plotting areas and reduce the white space between each
        # scenario title and its pair of KDE axes without changing styling.
        fig.subplots_adjust(
            left=0.06,
            right=0.995,
            bottom=0.16,
            top=0.87,
            wspace=0.12,
        )
        fig.savefig(output_stem.with_suffix(".pdf"), bbox_inches="tight")
        plt.close(fig)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate all Figure 3 component panels.")
    parser.add_argument("--map-scenario", default="ConLS", choices=SCENARIO_LABELS)
    parser.add_argument("--map-year", default=2060, type=int)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    output_dir = ensure_dir(COMPONENT_DIR / "figure3")

    wind_map, pv_map = load_map_data(args.map_scenario, args.map_year)
    map_vis = MapViser()
    map_vis.bound_color = "gainsboro"
    scenario_slug = "conls" if args.map_scenario == "ConLS" else args.map_scenario.lower()
    plot_wind_map(wind_map, map_vis, output_dir / f"we_capsp_{scenario_slug}_{args.map_year}")
    plot_pv_map(pv_map, map_vis, output_dir / f"pv_capsp_{scenario_slug}_{args.map_year}")

    for scenario, output_name in [
        ("ConLS", "cap_sp_con"),
        ("Base", "cap_sp_base"),
        ("OpenLS", "cap_sp_open"),
    ]:
        wind, solar = load_distribution_samples(scenario)
        plot_distribution_panel(
            wind,
            solar,
            SCENARIO_LABELS[scenario],
            output_dir / output_name,
        )


if __name__ == "__main__":
    main()
