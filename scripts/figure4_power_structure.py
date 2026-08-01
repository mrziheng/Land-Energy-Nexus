from __future__ import annotations

import matplotlib
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import cm
from matplotlib.patches import Patch

from common import DATA_DIR, FINAL_DIR, ensure_dir, read_csv_clean


POWER_COLOR = {
    "Coal": "#737373",
    "Nuclear": "#6a51a3",
    "Gas": "#08519c",
    "Hydro": "#006d2c",
    "Bio": "#74c476",
    "Onshore wind": "#6baed6",
    "Offshore wind": "#9ecae1",
    "UPV": "#fd8d3c",
    "DPV": "#fdd0a2",
    "CSP": "#e6550d",
    "PHS": "#B39DDB",
    "BAT": "#7E57C2",
}
POWER_COLUMNS = [
    "coal", "nuclear", "gas", "hydro", "bio",
    "onshore", "offshore", "upv", "dpv", "ptc",
]
POWER_LABELS = [
    "Coal", "Nuclear", "Gas", "Hydro", "Bio",
    "Onshore wind", "Offshore wind", "UPV", "DPV", "CSP",
]


def load_inputs() -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame], pd.DataFrame]:
    power = {}
    transmission = {}
    for scenario in ["ConLS", "Base", "OpenLS"]:
        power[scenario] = read_csv_clean(
            DATA_DIR / scenario / "power_struc_nation.csv"
        ).set_index("year")
        transmission[scenario] = read_csv_clean(
            DATA_DIR / scenario / "trans_cap_dist.csv"
        ).set_index("scen")
    objective = read_csv_clean(DATA_DIR / "obj_delta.csv").set_index("scenario")
    return power, transmission, objective


def main() -> None:
    power, transmission, objective = load_inputs()
    ps_con = power["ConLS"]
    ps_base = power["Base"]
    ps_open = power["OpenLS"]
    tx_con = transmission["ConLS"]
    tx_base = transmission["Base"]
    tx_open = transmission["OpenLS"]

    with plt.rc_context():
        plt.rcParams["font.family"] = "Arial"
        plt.rcParams["font.size"] = 18
        plt.rcParams["pdf.fonttype"] = 42

        fig = plt.figure(figsize=(22, 20), dpi=300)
        gs = fig.add_gridspec(2, 2, hspace=0.12, wspace=0.35)
        axes = [
            fig.add_subplot(gs[0, 0]),
            fig.add_subplot(gs[0, 1]),
            fig.add_subplot(gs[1, 0]),
            fig.add_subplot(gs[1, 1]),
        ]

        x = np.arange(len(ps_base.index))
        width = 0.22
        offset_con, offset_base, offset_open = -0.26, 0, 0.26

        scenarios = [
            (ps_con, "ConservativeLS", offset_con, "#800000"),
            (ps_base, "Base", offset_base, "#424242"),
            (ps_open, "OpenLS", offset_open, "#000080"),
        ]

        ax = axes[0]
        norm = mcolors.Normalize(vmin=-4.5, vmax=4.5)
        cmap = matplotlib.colormaps["RdBu_r"]
        ax.axhline(y=0, color="gray", linestyle="--", linewidth=1, alpha=0.5, zorder=1)
        ax.text(x[-1], 0.1, "Base (0%)", color="gray", fontsize=14, ha="right", va="bottom", alpha=0.8)
        ax.text(x[0], 4.0, "ConservativeLS", color=cmap(norm(4.5)), fontsize=20, fontweight="bold", ha="left", va="center")
        ax.text(x[0], -4.0, "OpenLS", color=cmap(norm(-4.5)), fontsize=20, fontweight="bold", ha="left", va="center")
        for i, year in enumerate(objective.index):
            high = objective.loc[year, "ConservativeLS"]
            low = objective.loc[year, "OpenLS"]
            ax.vlines(i, low, high, color="gray", alpha=0.6, linewidth=2, zorder=2)
            ax.scatter(i, high, color=cmap(norm(high)), s=150, edgecolor="black", linewidth=0.5, zorder=3)
            ax.text(i, high + 0.25, f"{high:.1f}", ha="center", va="bottom", fontsize=12)
            ax.scatter(i, low, color=cmap(norm(low)), s=150, edgecolor="black", linewidth=0.5, zorder=3)
            ax.text(i, low - 0.25, f"{low:.1f}", ha="center", va="top", fontsize=12)
        scalar = cm.ScalarMappable(cmap=cmap, norm=norm)
        scalar.set_array([])
        cax = ax.inset_axes([1.02, 0.0, 0.03, 1.0])
        cbar = plt.colorbar(scalar, cax=cax)
        cbar.set_label("Deviation Magnitude (%)", rotation=270, labelpad=25, fontweight="bold")
        cbar.outline.set_visible(False)
        ax.set_ylabel("SCOE increase rate to the base case (%)", fontweight="bold")
        ax.set_ylim(-4.5, 4.5)

        ax = axes[1]
        ax.grid(axis="y", linestyle="--", alpha=0.4, zorder=0)
        for frame, _, offset, edge_color in scenarios:
            bottom = np.zeros(len(frame))
            for column, label in zip(POWER_COLUMNS, POWER_LABELS):
                ax.bar(x + offset, frame[column], width, bottom=bottom, color=POWER_COLOR[label], edgecolor="none", zorder=3)
                bottom += frame[column].to_numpy()
            ax.bar(x + offset, bottom, width, color="none", edgecolor=edge_color, linewidth=1.5, zorder=4)
            for i, value in enumerate(bottom):
                ax.text(x[i] + offset, value + 150, f"{int(value)}", ha="center", va="bottom", fontsize=10, rotation=90)
        ax.set_ylabel("Capacity (GW)", fontweight="bold")
        ax.set_ylim(0, 13000)
        tech_patches = [Patch(facecolor=POWER_COLOR[label], label=label) for label in POWER_LABELS]
        scenario_patches = [
            Patch(facecolor="white", edgecolor="#800000", linewidth=2, label="ConservativeLS (left)"),
            Patch(facecolor="white", edgecolor="#424242", linewidth=2, label="Base (center)"),
            Patch(facecolor="white", edgecolor="#000080", linewidth=2, label="OpenLS (right)"),
        ]
        technology_legend = ax.legend(
            handles=tech_patches[::-1],
            loc="upper left",
            frameon=False,
            ncol=2,
            title="Technology",
            title_fontproperties={"weight": "bold", "size": 13},
            fontsize=12,
        )
        ax.legend(
            handles=scenario_patches,
            loc="upper left",
            bbox_to_anchor=(0.42, 1.0),
            frameon=False,
            title="Scenarios",
            title_fontproperties={"weight": "bold", "size": 13},
            fontsize=12,
        )
        ax.add_artist(technology_legend)

        ax = axes[2]
        ax.grid(axis="y", linestyle="--", alpha=0.4, zorder=0)
        for frame, name, offset, color in [
            (tx_con, "ConservativeLS", offset_con, "#BBDEFB"),
            (tx_base, "Base", offset_base, "#03A9F4"),
            (tx_open, "OpenLS", offset_open, "#01579B"),
        ]:
            ax.bar(x + offset, frame["cap_dist"], width, color=color, label=name, edgecolor="none", zorder=3)
            for i, value in enumerate(frame["cap_dist"]):
                ax.text(x[i] + offset, value + 80, f"{int(value)}", ha="center", va="bottom", fontsize=10, rotation=90)
        ax.set_ylabel("Transmission capacity (TW-km)", fontweight="bold")
        ax.set_ylim(0, 3100)
        ax.legend(
            loc="upper left",
            frameon=False,
            title="Scenarios",
            title_fontproperties={"weight": "bold", "size": 13},
            fontsize=12,
        )

        ax = axes[3]
        ax.grid(axis="y", linestyle="--", alpha=0.4, zorder=0)
        for frame, _, offset, edge_color in [
            (ps_con, "ConservativeLS", offset_con, "#795548"),
            (ps_base, "Base", offset_base, "#9E9E9E"),
            (ps_open, "OpenLS", offset_open, "#607D8B"),
        ]:
            phs_energy = frame["phs"] * 8
            battery_energy = frame["bat"] * 4
            ax.bar(x + offset, phs_energy, width, color=POWER_COLOR["PHS"], edgecolor=edge_color, linewidth=1.5, zorder=3, alpha=0.9)
            ax.bar(x + offset, battery_energy, width, bottom=phs_energy, color=POWER_COLOR["BAT"], edgecolor=edge_color, linewidth=1.5, zorder=3, alpha=0.9)
            total = phs_energy + battery_energy
            for i, value in enumerate(total):
                ax.text(x[i] + offset, value + 150, f"{int(value)}", ha="center", va="bottom", fontsize=10, rotation=90)
        ax.set_ylabel("Storage energy capacity (GWh)", fontweight="bold")
        ax.set_ylim(0, 8000)
        storage_legend = ax.legend(
            handles=[
                Patch(facecolor=POWER_COLOR["PHS"], edgecolor="black", label="PHS"),
                Patch(facecolor=POWER_COLOR["BAT"], edgecolor="black", label="Battery"),
            ],
            loc="upper left",
            frameon=False,
            title="Technology",
            title_fontproperties={"weight": "bold", "size": 13},
            fontsize=12,
        )
        ax.legend(
            handles=scenario_patches,
            loc="upper left",
            bbox_to_anchor=(0.22, 1.0),
            frameon=False,
            title="Scenarios",
            title_fontproperties={"weight": "bold", "size": 13},
            fontsize=12,
        )
        ax.add_artist(storage_legend)

        for index, ax in enumerate(axes):
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.minorticks_on()
            ax.tick_params(axis="y", which="major", length=8, color="black")
            ax.tick_params(axis="y", which="minor", length=4, color="black")
            ax.set_xlim(-0.6, len(x) - 0.4)
            ax.set_xticks(x)
            ax.set_xticklabels(ps_base.index)
            if index in [0, 1]:
                ax.tick_params(axis="x", which="major", bottom=True, labelbottom=False)
                ax.tick_params(axis="x", which="minor", bottom=False)
            else:
                ax.tick_params(axis="x", which="major", bottom=True, labelbottom=True)
                ax.tick_params(axis="x", which="minor", bottom=False)
                ax.set_xlabel("Year", fontweight="bold")
            ax.text(-0.1, 1.05, chr(97 + index), ha="center", va="center", transform=ax.transAxes, size=24, weight="bold")

        ensure_dir(FINAL_DIR)
        fig.savefig(FINAL_DIR / "figure4.pdf", bbox_inches="tight")
        plt.close(fig)


if __name__ == "__main__":
    main()
