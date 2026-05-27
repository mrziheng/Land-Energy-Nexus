from __future__ import annotations

from pathlib import Path

import matplotlib
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import cm
from matplotlib.patches import Patch

from common import DATA_DIR, DERIVED_DATA_DIR, OUTPUT_DIR, ensure_dir, read_csv_clean, save_figure, set_style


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
POWER_COLUMNS = ["coal", "nuclear", "gas", "hydro", "bio", "onshore", "offshore", "upv", "dpv", "ptc"]
POWER_LABELS = ["Coal", "Nuclear", "Gas", "Hydro", "Bio", "Onshore wind", "Offshore wind", "UPV", "DPV", "CSP"]


def load_inputs() -> tuple[pd.DataFrame, ...]:
    ps_base = read_csv_clean(DATA_DIR / "Base" / "power_struc_nation.csv", index_col="year")
    ps_con = read_csv_clean(DATA_DIR / "ConLS" / "power_struc_nation.csv", index_col="year")
    ps_open = read_csv_clean(DATA_DIR / "OpenLS" / "power_struc_nation.csv", index_col="year")
    tx_base = read_csv_clean(DATA_DIR / "Base" / "trans_cap_dist.csv", index_col="scen")
    tx_con = read_csv_clean(DATA_DIR / "ConLS" / "trans_cap_dist.csv", index_col="scen")
    tx_open = read_csv_clean(DATA_DIR / "OpenLS" / "trans_cap_dist.csv", index_col="scen")
    obj_delta = read_csv_clean(DATA_DIR / "obj_delta.csv", index_col="scenario")

    for df in [ps_base, ps_con, ps_open]:
        df["sto"] = df["bat"] * 4 + df["phs"] * 8
    return ps_base, ps_con, ps_open, tx_base, tx_con, tx_open, obj_delta


def export_companion_data(
    ps_base: pd.DataFrame,
    ps_con: pd.DataFrame,
    ps_open: pd.DataFrame,
    tx_base: pd.DataFrame,
    tx_con: pd.DataFrame,
    tx_open: pd.DataFrame,
    obj_delta: pd.DataFrame,
) -> None:
    ensure_dir(DERIVED_DATA_DIR)
    power_records = []
    for scenario, df in [("Base", ps_base), ("ConservativeLS", ps_con), ("OpenLS", ps_open)]:
        tmp = df[POWER_COLUMNS + ["phs", "bat", "sto"]].copy()
        tmp.insert(0, "scenario", scenario)
        tmp.insert(1, "year", tmp.index.astype(int))
        power_records.append(tmp)
    pd.concat(power_records, ignore_index=True).to_csv(DERIVED_DATA_DIR / "figure4_power_and_storage_capacity.csv", index=False)

    tx_records = []
    for scenario, df in [("Base", tx_base), ("ConservativeLS", tx_con), ("OpenLS", tx_open)]:
        tmp = df[["cap_dist"]].copy()
        tmp.insert(0, "scenario", scenario)
        tmp.insert(1, "year", tmp.index.astype(int))
        tx_records.append(tmp)
    pd.concat(tx_records, ignore_index=True).to_csv(DERIVED_DATA_DIR / "figure4_transmission_capacity.csv", index=False)
    obj_delta.to_csv(DERIVED_DATA_DIR / "figure4_scoe_delta.csv")


def plot_figure(output_stem: Path) -> None:
    ps_base, ps_con, ps_open, tx_base, tx_con, tx_open, obj_delta = load_inputs()
    export_companion_data(ps_base, ps_con, ps_open, tx_base, tx_con, tx_open, obj_delta)

    set_style(font_size=18)
    fig = plt.figure(figsize=(22, 20), dpi=300)
    gs = fig.add_gridspec(2, 2, hspace=0.12, wspace=0.35)
    axes = [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])]

    x = np.arange(len(ps_base.index))
    width = 0.22
    offset_con, offset_base, offset_open = -0.26, 0, 0.26

    scenarios = [
        (ps_con, "ConservativeLS", offset_con, "#E1F5FE", "#800000"),
        (ps_base, "Base", offset_base, "#81D4FA", "#424242"),
        (ps_open, "OpenLS", offset_open, "#0288D1", "#000080"),
    ]

    ax = axes[0]
    norm = mcolors.Normalize(vmin=-4.5, vmax=4.5)
    cmap = matplotlib.colormaps["RdBu_r"]
    ax.axhline(y=0, color="gray", linestyle="--", linewidth=1, alpha=0.5, zorder=1)
    ax.text(x[-1], 0.1, "Base (0%)", color="gray", fontsize=14, ha="right", va="bottom", alpha=0.8)
    ax.text(x=x[0], y=4.0, s="ConservativeLS", color=cmap(norm(4.5)), fontsize=20, fontweight="bold", ha="left", va="center")
    ax.text(x=x[0], y=-4.0, s="OpenLS", color=cmap(norm(-4.5)), fontsize=20, fontweight="bold", ha="left", va="center")
    for i, year in enumerate(obj_delta.index):
        val_high = obj_delta.loc[year, "ConservativeLS"]
        val_low = obj_delta.loc[year, "OpenLS"]
        ax.vlines(x=i, ymin=val_low, ymax=val_high, color="gray", alpha=0.6, linewidth=2, zorder=2)
        ax.scatter(i, val_high, color=cmap(norm(val_high)), s=150, edgecolor="black", linewidth=0.5, zorder=3)
        ax.text(i, val_high + 0.25, f"{val_high:.1f}", ha="center", va="bottom", fontsize=12)
        ax.scatter(i, val_low, color=cmap(norm(val_low)), s=150, edgecolor="black", linewidth=0.5, zorder=3)
        ax.text(i, val_low - 0.25, f"{val_low:.1f}", ha="center", va="top", fontsize=12)
    cbar = plt.colorbar(cm.ScalarMappable(cmap=cmap, norm=norm), cax=ax.inset_axes([1.02, 0.0, 0.03, 1.0]))
    cbar.set_label("Deviation Magnitude (%)", rotation=270, labelpad=25, fontweight="bold")
    cbar.outline.set_visible(False)
    ax.set_ylabel("SCOE increase rate to the base case (%)", fontweight="bold")
    ax.set_ylim(-4.5, 4.5)

    ax = axes[1]
    ax.grid(axis="y", linestyle="--", alpha=0.4, zorder=0)
    for df, _, offset, _, edge_color in scenarios:
        bottom = np.zeros(len(df))
        for col, label in zip(POWER_COLUMNS, POWER_LABELS):
            ax.bar(x + offset, df[col], width, bottom=bottom, color=POWER_COLOR[label], edgecolor="none", zorder=3)
            bottom += df[col]
        ax.bar(x + offset, bottom, width, color="none", edgecolor=edge_color, linewidth=1.5, zorder=4)
        for i, val in enumerate(bottom):
            ax.text(x[i] + offset, val + 150, f"{int(val)}", ha="center", va="bottom", fontsize=10, rotation=90)
    ax.set_ylabel("Capacity (GW)", fontweight="bold")
    ax.set_ylim(0, 13000)
    tech_patches = [Patch(facecolor=POWER_COLOR[label], label=label) for label in POWER_LABELS]
    scen_patches = [
        Patch(facecolor="white", edgecolor="#800000", lw=2, label="ConservativeLS (left)"),
        Patch(facecolor="white", edgecolor="#424242", lw=2, label="Base (center)"),
        Patch(facecolor="white", edgecolor="#000080", lw=2, label="OpenLS (right)"),
    ]
    leg1 = ax.legend(handles=tech_patches[::-1], loc="upper left", frameon=False, ncol=2, title="Technology", title_fontproperties={"weight": "bold", "size": 13}, fontsize=12)
    ax.legend(handles=scen_patches, loc="upper left", bbox_to_anchor=(0.42, 1.0), frameon=False, title="Scenarios", title_fontproperties={"weight": "bold", "size": 13}, fontsize=12)
    ax.add_artist(leg1)

    ax = axes[2]
    ax.grid(axis="y", linestyle="--", alpha=0.4, zorder=0)
    for df_tx, name, offset, color_tx in [
        (tx_con, "ConservativeLS", offset_con, "#BBDEFB"),
        (tx_base, "Base", offset_base, "#03A9F4"),
        (tx_open, "OpenLS", offset_open, "#01579B"),
    ]:
        ax.bar(x + offset, df_tx["cap_dist"], width, color=color_tx, label=name, edgecolor="none", zorder=3)
        for i, val in enumerate(df_tx["cap_dist"]):
            ax.text(x[i] + offset, val + 80, f"{int(val)}", ha="center", va="bottom", fontsize=10, rotation=90)
    ax.set_ylabel("Transmission capacity (TW-km)", fontweight="bold")
    ax.set_ylim(0, 3100)
    ax.legend(loc="upper left", frameon=False, title="Scenarios", title_fontproperties={"weight": "bold", "size": 13}, fontsize=12)

    ax = axes[3]
    ax.grid(axis="y", linestyle="--", alpha=0.4, zorder=0)
    for df, _, offset, edge_color in [
        (ps_con, "ConservativeLS", offset_con, "#795548"),
        (ps_base, "Base", offset_base, "#9E9E9E"),
        (ps_open, "OpenLS", offset_open, "#607D8B"),
    ]:
        phs_eng = df["phs"] * 8
        bat_eng = df["bat"] * 4
        ax.bar(x + offset, phs_eng, width, color=POWER_COLOR["PHS"], edgecolor=edge_color, linewidth=1.5, zorder=3, alpha=0.9)
        ax.bar(x + offset, bat_eng, width, bottom=phs_eng, color=POWER_COLOR["BAT"], edgecolor=edge_color, linewidth=1.5, zorder=3, alpha=0.9)
        total_sto = phs_eng + bat_eng
        for i, val in enumerate(total_sto):
            ax.text(x[i] + offset, val + 150, f"{int(val)}", ha="center", va="bottom", fontsize=10, rotation=90)
    ax.set_ylabel("Storage energy capacity (GWh)", fontweight="bold")
    ax.set_ylim(0, 8000)
    sto_patches = [Patch(facecolor=POWER_COLOR["PHS"], edgecolor="black", label="PHS"), Patch(facecolor=POWER_COLOR["BAT"], edgecolor="black", label="Battery")]
    scen_patches = [
        Patch(facecolor="white", edgecolor="#800000", lw=2, label="ConservativeLS (left)"),
        Patch(facecolor="white", edgecolor="#424242", lw=2, label="Base (center)"),
        Patch(facecolor="white", edgecolor="#000080", lw=2, label="OpenLS (right)"),
    ]
    leg_c = ax.legend(handles=sto_patches, loc="upper left", frameon=False, title="Technology", title_fontproperties={"weight": "bold", "size": 13}, fontsize=12)
    ax.legend(handles=scen_patches, loc="upper left", bbox_to_anchor=(0.22, 1.0), frameon=False, title="Scenarios", title_fontproperties={"weight": "bold", "size": 13}, fontsize=12)
    ax.add_artist(leg_c)

    for idx, ax in enumerate(axes):
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.minorticks_on()
        ax.tick_params(axis="y", which="major", length=8, color="black")
        ax.tick_params(axis="y", which="minor", length=4, color="black")
        ax.set_xlim(-0.6, len(x) - 0.4)
        ax.set_xticks(x)
        ax.set_xticklabels(ps_base.index)
        if idx in [0, 1]:
            ax.tick_params(axis="x", which="major", bottom=True, labelbottom=False)
            ax.tick_params(axis="x", which="minor", bottom=False)
        else:
            ax.tick_params(axis="x", which="major", bottom=True, labelbottom=True)
            ax.tick_params(axis="x", which="minor", bottom=False)
            ax.set_xlabel("Year", fontweight="bold")
        ax.text(-0.1, 1.05, chr(97 + idx), ha="center", va="center", transform=ax.transAxes, size=24, weight="bold")

    save_figure(fig, output_stem, dpi=300)
    plt.close(fig)


def main() -> None:
    plot_figure(ensure_dir(OUTPUT_DIR / "final") / "figure4_power_structure")


if __name__ == "__main__":
    main()
