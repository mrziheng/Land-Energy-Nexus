from __future__ import annotations

from pathlib import Path

import geopandas as gpd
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


RESOURCE_FILES = {
    "onshore": "onshore_attr_era5_cell_2019.csv",
    "offshore": "offshore_attr_era5_cell_2019.csv",
    "upv": "upv_attr_era5_cell_2019.csv",
    "dpv": "dpv_attr_era5_cell_2019.csv",
}


def load_2060_capacity(scenario: str, year: int = 2060) -> tuple[pd.DataFrame, pd.DataFrame]:
    scenario_dir = DATA_DIR / scenario / str(year)
    tables = {
        technology: read_csv_clean(
            scenario_dir / filename,
            usecols=["lon", "lat", "tot"],
        )
        for technology, filename in RESOURCE_FILES.items()
    }
    wind = pd.concat([tables["onshore"], tables["offshore"]], ignore_index=True)
    wind = wind.set_index(["lon", "lat"]).sort_index()
    solar = pd.concat([tables["upv"], tables["dpv"]], ignore_index=True)
    solar = solar.groupby(["lon", "lat"], sort=True).sum(numeric_only=True)
    return wind, solar


def capacity_difference(
    scenario_data: pd.DataFrame,
    base_data: pd.DataFrame,
) -> pd.DataFrame:
    difference = scenario_data[["tot"]].join(
        base_data[["tot"]].rename(columns={"tot": "base_tot"}),
        how="outer",
    )
    difference["diff_cap"] = difference["tot"] - difference["base_tot"]
    difference = difference.loc[difference["diff_cap"].notna() & (difference["diff_cap"] != 0)]
    return difference.reset_index()


def plot_difference_map(
    data: pd.DataFrame,
    map_vis: MapViser,
    vmin: float,
    vmax: float,
    output_stem: Path,
) -> None:
    gdf = grid_geodataframe(data)
    with plt.rc_context():
        plt.rcParams["font.family"] = "Arial"
        plt.rcParams["font.size"] = 25
        plt.rcParams["pdf.fonttype"] = 42
        plt.rcParams["ps.fonttype"] = 42

        cmap = "seismic"
        fig, ax = plt.subplots(figsize=(12.4, 8.6), dpi=600)
        map_vis.draw_base(fig=fig, ax=ax, natn_fc="gainsboro")
        gdf.to_crs(map_vis.crs).plot(
            ax=ax,
            column="diff_cap",
            vmax=vmax,
            vmin=vmin,
            cmap=cmap,
        )
        map_vis.add_hu_line(ax)
        map_vis.add_colorbar(
            fig=fig,
            vmax=vmax,
            vmin=vmin,
            label="Capacity difference (GW)",
            cmap=cmap,
            loc=[0.225, 0.25, 0.2, 0.02],
            vertical=False,
            extend="both",
        )
        fig.savefig(output_stem.with_suffix(".pdf"), bbox_inches="tight")
        plt.close(fig)


def load_regional_capacity() -> dict[str, tuple[pd.DataFrame, pd.DataFrame]]:
    result = {}
    for scenario in ["ConLS", "Base", "OpenLS"]:
        wind = read_csv_clean(DATA_DIR / scenario / "we_cap_admin1.csv").set_index("scenario")
        solar = read_csv_clean(DATA_DIR / scenario / "pv_cap_admin1.csv").set_index("scenario")
        result[scenario] = (wind, solar)
    return result


def plot_regional_capacity(
    regional: dict[str, tuple[pd.DataFrame, pd.DataFrame]],
    output_stem: Path,
) -> None:
    we_con, pv_con = regional["ConLS"]
    we_base, pv_base = regional["Base"]
    we_open, pv_open = regional["OpenLS"]

    admin_labels = ["South", "Central", "East", "North", "Northeast", "Northwest"]
    admin_columns = ["SC", "CC", "EC", "NC", "NE", "NW"]
    admin_color = {
        "North": sns.xkcd_rgb["periwinkle blue"],
        "South": sns.xkcd_rgb["blue"],
        "Central": sns.xkcd_rgb["bright blue"],
        "East": sns.xkcd_rgb["cornflower"],
        "Northwest": sns.xkcd_rgb["pale lilac"],
        "Northeast": sns.xkcd_rgb["light periwinkle"],
    }
    region_colors = [admin_color[label] for label in admin_labels]

    with plt.rc_context():
        plt.rcParams["font.family"] = "Arial"
        plt.rcParams["font.size"] = 35
        plt.rcParams["pdf.fonttype"] = 42
        plt.rcParams["ps.fonttype"] = 42

        width = 0.25
        fig, axes = plt.subplots(1, 2, figsize=(36, 14), dpi=400)

        for ax, datasets in zip(
            axes,
            [(we_con, we_base, we_open), (pv_con, pv_base, pv_open)],
        ):
            con, base, open_ = datasets
            for frame, edgecolor, label, position in [
                (con, "#1E88E5", "Conservative (left)", 1.75),
                (base, "#00897B", "Base (center)", 0.5),
                (open_, "#FDD835", "Open (right)", -0.75),
            ]:
                frame.plot.bar(
                    ax=ax,
                    y="natn",
                    xlabel="",
                    color="white",
                    edgecolor=edgecolor,
                    label=label,
                    linewidth=2.5,
                    width=width,
                    position=position,
                    legend=False,
                )
            for frame, position in [(con, 1.75), (base, 0.5), (open_, -0.75)]:
                frame.plot.bar(
                    ax=ax,
                    y=admin_columns,
                    xlabel="",
                    stacked=True,
                    color=region_colors,
                    label=admin_labels,
                    linewidth=0.1,
                    width=width,
                    position=position,
                    legend=False,
                )

            ax.set_ylim(0, 5200)
            ax.set_xlim(-0.5, 6.5)
            ax.set_xlabel("Year")
            ax.set_ylabel("Capacity (GW)")
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.minorticks_on()
            ax.tick_params(axis="y", which="major", length=8, color="black")
            ax.tick_params(axis="y", which="minor", length=4, color="black")
            ax.tick_params(axis="x", which="major", length=8, color="black")
            ax.tick_params(axis="x", which="minor", length=0, color="black")

        handles, labels = axes[0].get_legend_handles_labels()
        scenario_handles = handles[:-12]
        scenario_labels = labels[:-12]
        axes[0].legend(
            scenario_handles[::-1],
            scenario_labels[::-1],
            loc="upper left",
            bbox_to_anchor=(0, 1),
            borderaxespad=0,
            frameon=False,
        )

        fig.tight_layout()
        fig.savefig(output_stem.with_suffix(".pdf"), bbox_inches="tight")
        plt.close(fig)


def main() -> None:
    output_dir = ensure_dir(COMPONENT_DIR / "figure2")
    base_wind, base_solar = load_2060_capacity("Base")
    con_wind, con_solar = load_2060_capacity("ConLS")
    open_wind, open_solar = load_2060_capacity("OpenLS")

    differences = {
        ("ConservativeLS", "wind"): capacity_difference(con_wind, base_wind),
        ("ConservativeLS", "solar"): capacity_difference(con_solar, base_solar),
        ("OpenLS", "wind"): capacity_difference(open_wind, base_wind),
        ("OpenLS", "solar"): capacity_difference(open_solar, base_solar),
    }

    map_vis = MapViser()
    map_vis.bound_color = "gainsboro"
    for key, stem, limits in [
        (("ConservativeLS", "wind"), "we_conls_diff_2060", (-2.5, 2.5)),
        (("ConservativeLS", "solar"), "pv_conls_diff_2060", (-15, 15)),
        (("OpenLS", "wind"), "we_openls_diff_2060", (-2.5, 2.5)),
        (("OpenLS", "solar"), "pv_openls_diff_2060", (-15, 15)),
    ]:
        plot_difference_map(
            differences[key],
            map_vis,
            limits[0],
            limits[1],
            output_dir / stem,
        )

    regional = load_regional_capacity()
    plot_regional_capacity(regional, output_dir / "vre_cap_admin_1")


if __name__ == "__main__":
    main()
