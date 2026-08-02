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

from common import COMPONENT_DIR, DATA_DIR, ensure_dir, read_csv_clean


SCENARIOS = {
    "ConservativeLS": "ConLS",
    "Base": "Base",
    "OpenLS": "OpenLS",
}


def load_grid_price_data() -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    frames = {}
    for label, folder in SCENARIOS.items():
        frame = read_csv_clean(DATA_DIR / folder / "grid_sp_attr.csv")
        frame["scenario"] = label
        frames[label] = frame
    return frames, pd.concat(frames.values(), ignore_index=True)


def plot_upper_panel(
    scenario_frames: dict[str, pd.DataFrame],
    combined: pd.DataFrame,
    output_stem,
) -> None:
    con_sp = scenario_frames["ConservativeLS"]
    base_sp = scenario_frames["Base"]
    open_sp = scenario_frames["OpenLS"]

    with plt.rc_context():
        plt.rcParams["font.family"] = "Arial"
        plt.rcParams["font.size"] = 20
        plt.rcParams["pdf.fonttype"] = 42
        plt.rcParams["ps.fonttype"] = 42
        plt.rcParams["axes.linewidth"] = 1.2
        plt.rcParams["xtick.major.width"] = 1.2
        plt.rcParams["ytick.major.width"] = 1.2

        fig = plt.figure(figsize=(22, 18), dpi=600)
        gs = gridspec.GridSpec(2, 2, figure=fig, hspace=0.25, wspace=0.25)
        ax1 = fig.add_subplot(gs[0, 0])
        ax2 = fig.add_subplot(gs[0, 1])
        ax3 = fig.add_subplot(gs[1, 0])
        ax4 = fig.add_subplot(gs[1, 1])

        marker_map = {
            2030: "s", 2035: "^", 2040: "D", 2045: "v",
            2050: "p", 2055: "x", 2060: "o",
        }
        norm = mcolors.Normalize(vmin=0.2, vmax=0.4)
        cmap = plt.get_cmap("viridis_r")
        years = [2030, 2035, 2040, 2045, 2050, 2055, 2060]

        for title, data, ax, letter in [
            ("ConservativeLS", con_sp, ax1, "a"),
            ("Base", base_sp, ax2, "b"),
            ("OpenLS", open_sp, ax3, "c"),
        ]:
            for year in years:
                current = data.loc[data["scen"] == year]
                ax.scatter(
                    current["cov"],
                    current["zero_freq"],
                    c=current["mean_price"],
                    cmap=cmap,
                    norm=norm,
                    s=90,
                    alpha=0.9,
                    edgecolor="white",
                    linewidth=0.8,
                    marker=marker_map[year],
                    zorder=10,
                )
                if title == "OpenLS":
                    ax.scatter([], [], marker=marker_map[year], label=str(year), color="#555555", s=80, edgecolor="none")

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

        legend = ax3.legend(
            title="Year",
            bbox_to_anchor=(0.845, 0.5),
            loc="lower center",
            frameon=False,
            fontsize=15,
            title_fontsize=15,
            borderaxespad=0,
            labelspacing=0.8,
        )
        legend.get_title().set_fontweight("bold")

        cax = ax3.inset_axes([0.80, 0.05, 0.04, 0.35])
        scalar = cm.ScalarMappable(cmap=cmap, norm=norm)
        scalar.set_array([])
        cbar = fig.colorbar(scalar, cax=cax, orientation="vertical")
        cbar.set_label("Load weighted mean price\n(yuan/kWh)", fontsize=15, labelpad=12)
        cbar.outline.set_visible(False)

        custom_palette = ["#66c2a5", "#fc8d62", "#8da0cb"]
        sns.boxplot(
            x="scen",
            y="mean_price",
            hue="scenario",
            data=combined,
            palette=custom_palette,
            width=0.65,
            gap=0.15,
            linewidth=1.2,
            ax=ax4,
        )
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
        fig.savefig(output_stem.with_suffix(".pdf"), dpi=600, bbox_inches="tight")
        plt.close(fig)


def load_hourly_price_data() -> pd.DataFrame:
    records = []
    for scenario_name, scenario_folder in SCENARIOS.items():
        profiles = pd.read_pickle(DATA_DIR / scenario_folder / "2060" / "sp_prof.pkl")
        for (_, province), prices in profiles.items():
            records.append(
                pd.DataFrame(
                    {
                        "Scenario": scenario_name,
                        "Province": province,
                        "Hour": np.arange(8760),
                        "Price": prices,
                    }
                )
            )
    data = pd.concat(records, ignore_index=True)
    base = data.loc[data["Scenario"] == "Base", ["Province", "Hour", "Price"]].rename(
        columns={"Price": "Base_Price"}
    )
    data = data.merge(base, on=["Province", "Hour"])
    data["Diff"] = data["Price"] - data["Base_Price"]
    data["Value_to_plot"] = np.where(data["Scenario"] == "Base", data["Price"], data["Diff"])
    return data


def hourly_statistics(data: pd.DataFrame) -> pd.DataFrame:
    return data.groupby(["Scenario", "Hour"])["Value_to_plot"].agg(
        median="median",
        p25=lambda values: np.percentile(values, 25),
        p75=lambda values: np.percentile(values, 75),
        p0="min",
        p100="max",
    ).reset_index()


def plot_lower_panel(stats: pd.DataFrame, output_stem) -> None:
    with plt.rc_context():
        plt.rcParams["font.family"] = "Arial"
        plt.rcParams["font.size"] = 20
        plt.rcParams["pdf.fonttype"] = 42
        plt.rcParams["ps.fonttype"] = 42
        plt.rcParams["axes.linewidth"] = 1.2
        plt.rcParams["xtick.major.width"] = 1.2
        plt.rcParams["ytick.major.width"] = 1.2

        fig, axes = plt.subplots(3, 1, figsize=(22, 10), dpi=600, sharex=True, sharey=False)
        palette = ["#66c2a5", "#fc8d62", "#8da0cb"]
        scenarios = ["Base", "ConservativeLS", "OpenLS"]
        colors = [palette[1], palette[0], palette[2]]

        for index, scenario in enumerate(scenarios):
            ax = axes[index]
            current = stats.loc[stats["Scenario"] == scenario]
            color = colors[index]
            ax.grid(axis="y", linestyle="--", alpha=0.3)
            ax.fill_between(current["Hour"], current["p0"], current["p100"], color=color, alpha=0.3, edgecolor="none")
            ax.fill_between(current["Hour"], current["p25"], current["p75"], color=color, alpha=0.7, edgecolor="none")
            ax.plot(current["Hour"], current["median"], color="white", linewidth=0.5, alpha=0.9)
            ax.plot(current["Hour"], current["median"], color=color, linewidth=0.2, alpha=1.0)
            ax.set_xlim(0, 8760)

            if scenario == "Base":
                ax.set_ylim(0, 1)
                ax.set_yscale("symlog", linthresh=0.01)
                ticks = [0, 0.01, 0.1, 1]
                ax.set_yticks(ticks)
                ax.set_yticklabels([str(value) for value in ticks])
                ax.text(0.0, 1.2, "Base", transform=ax.transAxes, fontsize=24, fontweight="bold", va="center", ha="left", color=color)
            else:
                ax.set_ylim(-1, 1)
                ax.set_yscale("symlog", linthresh=0.01)
                ticks = [-1, -0.1, -0.01, 0, 0.01, 0.1, 1]
                ax.set_yticks(ticks)
                ax.set_yticklabels([str(value).replace("-", "$-$") if value < 0 else str(value) for value in ticks])
                ax.axhline(0, color="gray", linestyle="-", linewidth=0.5, alpha=0.5)
                ax.text(0.01, 0.9, f"{scenario} $-$ Base", transform=ax.transAxes, fontsize=24, fontweight="bold", va="bottom", ha="left", color=color)

            ax.minorticks_on()
            ax.tick_params(axis="both", which="major", length=8, color="black")
            ax.tick_params(axis="both", which="minor", length=4, color="black")
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)

        axes[-1].set_xticks(np.linspace(0, 8760, 13))
        axes[-1].set_xticklabels([f"{int(value)}" for value in np.linspace(0, 8760, 13)])
        axes[-1].set_xlabel("Hours", fontweight="bold")
        plt.subplots_adjust(left=0.10, right=0.95, top=0.92, bottom=0.08, hspace=0.15)
        fig.text(0.05, 0.98, "e", fontsize=26, fontweight="bold", va="top", ha="center")
        axes[0].set_ylabel("yuan/kWh", fontweight="bold", fontsize=18, labelpad=15)
        axes[1].set_ylabel("")
        axes[2].set_ylabel("")

        legend_elements = [
            Line2D([0], [0], color="black", linewidth=1.0, label="Median"),
            Patch(facecolor="gray", alpha=0.7, label="25th-75th Percentile"),
            Patch(facecolor="gray", alpha=0.3, label="Min-Max"),
        ]
        axes[0].legend(
            handles=legend_elements,
            loc="lower right",
            bbox_to_anchor=(1.0, 1.05),
            frameon=True,
            fontsize=18,
            ncol=3,
        )
        midpoint = (
            axes[1].get_position().y0
            + axes[1].get_position().y1
            + axes[2].get_position().y0
            + axes[2].get_position().y1
        ) / 4
        fig.text(
            0.05,
            midpoint,
            "Difference to Base (yuan/kWh)",
            va="center",
            ha="center",
            rotation="vertical",
            fontweight="bold",
            fontsize=18,
        )

        fig.savefig(output_stem.with_suffix(".pdf"), dpi=600, bbox_inches="tight")
        plt.close(fig)


def main() -> None:
    output_dir = ensure_dir(COMPONENT_DIR / "figure5")

    scenario_frames, combined = load_grid_price_data()
    plot_upper_panel(scenario_frames, combined, output_dir / "fig5upper")

    hourly = load_hourly_price_data()
    stats = hourly_statistics(hourly)
    plot_lower_panel(stats, output_dir / "fig5lower")


if __name__ == "__main__":
    main()
