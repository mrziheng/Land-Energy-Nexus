from __future__ import annotations

import matplotlib.cm as cm
import matplotlib.colors as mcolors
import matplotlib.gridspec as gridspec
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from common import COMPONENT_DIR, DATA_DIR, DERIVED_DATA_DIR, ensure_dir, read_csv_clean, save_figure, set_style


SCENARIO_FOLDERS = {"ConservativeLS": "ConLS", "Base": "Base", "OpenLS": "OpenLS"}
PALETTE = ["#66c2a5", "#fc8d62", "#8da0cb"]


def load_grid_price_stats() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    base = read_csv_clean(DATA_DIR / "Base" / "grid_sp_attr.csv")
    con = read_csv_clean(DATA_DIR / "ConLS" / "grid_sp_attr.csv")
    openls = read_csv_clean(DATA_DIR / "OpenLS" / "grid_sp_attr.csv")
    base["scenario"] = "Base"
    con["scenario"] = "ConservativeLS"
    openls["scenario"] = "OpenLS"
    return con, base, openls, pd.concat([con, base, openls], ignore_index=True)


def export_grid_price_stats(sp: pd.DataFrame) -> None:
    ensure_dir(DERIVED_DATA_DIR)
    sp.to_csv(DERIVED_DATA_DIR / "figure5_grid_price_statistics.csv", index=False)


def plot_upper(output_stem) -> None:
    con_sp, base_sp, open_sp, sp = load_grid_price_stats()
    export_grid_price_stats(sp)

    set_style(font_size=20)
    fig = plt.figure(figsize=(22, 18), dpi=600)
    gs = gridspec.GridSpec(2, 2, figure=fig, hspace=0.25, wspace=0.25)
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])
    ax3 = fig.add_subplot(gs[1, 0])
    ax4 = fig.add_subplot(gs[1, 1])

    marker_map = {2030: "s", 2035: "^", 2040: "D", 2045: "v", 2050: "p", 2055: "x", 2060: "o"}
    norm = mcolors.Normalize(vmin=0.2, vmax=0.4)
    cmap = plt.get_cmap("viridis_r")
    years = [2030, 2035, 2040, 2045, 2050, 2055, 2060]

    for title, data, ax, letter in [
        ("ConservativeLS", con_sp, ax1, "a"),
        ("Base", base_sp, ax2, "b"),
        ("OpenLS", open_sp, ax3, "c"),
    ]:
        for year in years:
            tmp = data.loc[data["scen"] == year]
            marker = marker_map[year]
            point_style = {"linewidth": 0.8, "edgecolor": "white"} if marker != "x" else {"linewidth": 1.2}
            ax.scatter(
                tmp["cov"],
                tmp["zero_freq"],
                c=tmp["mean_price"],
                cmap=cmap,
                norm=norm,
                s=90,
                alpha=0.9,
                marker=marker,
                zorder=10,
                **point_style,
            )
            if title == "OpenLS":
                legend_style = {"edgecolor": "none"} if marker != "x" else {}
                ax.scatter([], [], marker=marker, label=str(year), color="#555555", s=80, **legend_style)
        ax.axvline(x=2.5, color="gray", linestyle="--", alpha=0.5, linewidth=1.5, zorder=0)
        ax.axhline(y=20, color="gray", linestyle="--", alpha=0.5, linewidth=1.5, zorder=0)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.set_xlim(0, 5)
        ax.set_ylim(-5, 45)
        ax.set_ylabel("Frequency of zero or negative electricity prices (%)", labelpad=10, fontweight="bold")
        ax.set_xlabel("Coefficient of Variation", labelpad=10, fontweight="bold")
        ax.minorticks_on()
        ax.tick_params(axis="both", which="major", length=6, width=1.2, direction="out", color="black")
        ax.tick_params(axis="both", which="minor", length=3, width=0.8, direction="out", color="black")
        ax.set_title(title, fontweight="bold", pad=15)
        ax.text(-0.15, 1.05, letter, transform=ax.transAxes, fontsize=26, fontweight="bold", va="bottom", ha="right")

    legend = ax3.legend(title="Year", bbox_to_anchor=(0.845, 0.5), loc="lower center", frameon=False, fontsize=15, title_fontsize=15, borderaxespad=0, labelspacing=0.8)
    legend.get_title().set_fontweight("bold")
    cax = ax3.inset_axes([0.80, 0.05, 0.04, 0.35])
    cbar = fig.colorbar(cm.ScalarMappable(cmap=cmap, norm=norm), cax=cax, orientation="vertical")
    cbar.set_label("Load weighted mean price\n(yuan/kWh)", fontsize=15, labelpad=12)
    cbar.outline.set_visible(False)

    sns.boxplot(x="scen", y="mean_price", hue="scenario", data=sp, palette=PALETTE, width=0.65, gap=0.15, linewidth=1.2, ax=ax4)
    ax4.set_xlabel("Year", fontweight="bold")
    ax4.set_ylabel("Load weighted mean price (yuan/kWh)", fontweight="bold")
    ax4.legend(title="Scenario", loc="upper left", frameon=True, fontsize=16, title_fontsize=16)
    ax4.minorticks_on()
    ax4.tick_params(axis="y", which="major", length=8, color="black")
    ax4.tick_params(axis="y", which="minor", length=4, color="black")
    ax4.tick_params(axis="x", which="major", length=8, color="black")
    ax4.tick_params(axis="x", which="minor", length=0, color="black")
    ax4.spines["top"].set_visible(False)
    ax4.spines["right"].set_visible(False)
    ax4.text(-0.15, 1.05, "d", transform=ax4.transAxes, fontsize=26, fontweight="bold", va="bottom", ha="right")

    plt.subplots_adjust(left=0.08, right=0.96, top=0.92, bottom=0.08)
    save_figure(fig, output_stem)
    plt.close(fig)


def load_hourly_prices() -> pd.DataFrame:
    all_data = []
    for scenario_name, folder in SCENARIO_FOLDERS.items():
        data = pd.read_pickle(DATA_DIR / folder / "2060" / "sp_prof.pkl")
        for (_, province), prices in data.items():
            all_data.append(
                pd.DataFrame(
                    {
                        "Scenario": scenario_name,
                        "Province": province,
                        "Hour": np.arange(8760),
                        "Price": prices,
                    }
                )
            )
    return pd.concat(all_data, ignore_index=True)


def hourly_price_statistics(df_e: pd.DataFrame) -> pd.DataFrame:
    df_base = df_e[df_e["Scenario"] == "Base"][["Province", "Hour", "Price"]].rename(columns={"Price": "Base_Price"})
    df_e = df_e.merge(df_base, on=["Province", "Hour"])
    df_e["Diff"] = df_e["Price"] - df_e["Base_Price"]
    df_e["Value_to_plot"] = np.where(df_e["Scenario"] == "Base", df_e["Price"], df_e["Diff"])
    stats = (
        df_e.groupby(["Scenario", "Hour"])["Value_to_plot"]
        .agg(
            median="median",
            p25=lambda x: np.percentile(x, 25),
            p75=lambda x: np.percentile(x, 75),
            p0="min",
            p100="max",
        )
        .reset_index()
    )
    ensure_dir(DERIVED_DATA_DIR)
    stats.to_csv(DERIVED_DATA_DIR / "figure5_hourly_price_distribution_2060.csv", index=False)
    return stats


def plot_lower(output_stem) -> None:
    stats = hourly_price_statistics(load_hourly_prices())
    set_style(font_size=20)
    fig, axes = plt.subplots(3, 1, figsize=(22, 10), dpi=600, sharex=True, sharey=False)
    scenario_order = ["Base", "ConservativeLS", "OpenLS"]
    colors = [PALETTE[1], PALETTE[0], PALETTE[2]]

    for i, scenario in enumerate(scenario_order):
        ax = axes[i]
        scen_data = stats[stats["Scenario"] == scenario]
        color = colors[i]
        ax.grid(axis="y", linestyle="--", alpha=0.3)
        ax.fill_between(scen_data["Hour"], scen_data["p0"], scen_data["p100"], color=color, alpha=0.3, edgecolor="none")
        ax.fill_between(scen_data["Hour"], scen_data["p25"], scen_data["p75"], color=color, alpha=0.7, edgecolor="none")
        ax.plot(scen_data["Hour"], scen_data["median"], color="white", linewidth=0.5, alpha=0.9)
        ax.plot(scen_data["Hour"], scen_data["median"], color=color, linewidth=0.2, alpha=1.0)
        ax.set_xlim(0, 8760)
        ax.set_yscale("symlog", linthresh=0.01)
        if scenario == "Base":
            ax.set_ylim(0, 1)
            ticks = [0, 0.01, 0.1, 1]
            ax.set_yticks(ticks)
            ax.set_yticklabels([str(t) for t in ticks])
            ax.text(0.0, 1.2, "Base", transform=ax.transAxes, fontsize=24, fontweight="bold", va="center", ha="left", color=color)
        else:
            ax.set_ylim(-1, 1)
            ticks = [-1, -0.1, -0.01, 0, 0.01, 0.1, 1]
            ax.set_yticks(ticks)
            ax.set_yticklabels([str(t).replace("-", "$-$") if t < 0 else str(t) for t in ticks])
            ax.axhline(0, color="gray", linestyle="-", linewidth=0.5, alpha=0.5)
            ax.text(0.01, 0.9, f"{scenario} - Base", transform=ax.transAxes, fontsize=24, fontweight="bold", va="bottom", ha="left", color=color)
        ax.minorticks_on()
        ax.tick_params(axis="both", which="major", length=8, color="black")
        ax.tick_params(axis="both", which="minor", length=4, color="black")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    axes[-1].set_xticks(np.linspace(0, 8760, 13))
    axes[-1].set_xticklabels([f"{int(i)}" for i in np.linspace(0, 8760, 13)])
    axes[-1].set_xlabel("Hours", fontweight="bold")
    plt.subplots_adjust(left=0.10, right=0.95, top=0.92, bottom=0.08, hspace=0.15)
    fig.text(0.05, 0.98, "e", fontsize=26, fontweight="bold", va="top", ha="center")
    axes[0].set_ylabel("yuan/kWh", fontweight="bold", fontsize=18, labelpad=15)
    axes[1].set_ylabel("")
    axes[2].set_ylabel("")
    legend_elements = [
        Line2D([0], [0], color="black", lw=1.0, label="Median"),
        Patch(facecolor="gray", alpha=0.7, label="25th-75th Percentile"),
        Patch(facecolor="gray", alpha=0.3, label="Min-Max"),
    ]
    axes[0].legend(handles=legend_elements, loc="lower right", bbox_to_anchor=(1.0, 1.05), frameon=True, fontsize=18, ncol=3)
    mid_y = (axes[1].get_position().y0 + axes[1].get_position().y1 + axes[2].get_position().y0 + axes[2].get_position().y1) / 4
    fig.text(0.05, mid_y, "Difference to Base (yuan/kWh)", va="center", ha="center", rotation="vertical", fontweight="bold", fontsize=18)
    save_figure(fig, output_stem)
    plt.close(fig)


def main() -> None:
    output_dir = ensure_dir(COMPONENT_DIR / "figure5")
    plot_upper(output_dir / "fig5upper")
    plot_lower(output_dir / "fig5lower")


if __name__ == "__main__":
    main()
