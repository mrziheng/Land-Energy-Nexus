from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
from shapely.geometry import LineString, Point, Polygon


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "outputs"
COMPONENT_DIR = OUTPUT_DIR / "components"
DERIVED_DATA_DIR = OUTPUT_DIR / "data"


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def clean_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(col).strip() for col in df.columns]
    return df


def read_csv_clean(path: Path, **kwargs) -> pd.DataFrame:
    return clean_columns(pd.read_csv(path, skipinitialspace=True, **kwargs))


def set_style(font_size: int = 18) -> None:
    plt.rcParams["font.family"] = "Arial"
    plt.rcParams["font.size"] = font_size
    plt.rcParams["pdf.fonttype"] = 42
    plt.rcParams["axes.linewidth"] = 1.2
    plt.rcParams["xtick.major.width"] = 1.2
    plt.rcParams["ytick.major.width"] = 1.2


def save_figure(fig: plt.Figure, stem: Path, dpi: int = 600) -> None:
    ensure_dir(stem.parent)
    fig.savefig(stem.with_suffix(".pdf"), bbox_inches="tight")
    fig.savefig(stem.with_suffix(".jpg"), dpi=dpi, bbox_inches="tight")


def cell_polygon(lon: float, lat: float, cell_size: float = 0.25) -> Polygon:
    return Polygon(
        [
            (lon, lat),
            (lon + cell_size, lat),
            (lon + cell_size, lat - cell_size),
            (lon, lat - cell_size),
        ]
    )


def grid_gdf_from_lon_lat(df: pd.DataFrame, cell_size: float = 0.25) -> gpd.GeoDataFrame:
    geometries = [cell_polygon(row.lon, row.lat, cell_size=cell_size) for row in df.itertuples()]
    return gpd.GeoDataFrame(df.copy(), geometry=geometries, crs="epsg:4326")


class ChinaMap:
    def __init__(self, data_dir: Path = DATA_DIR, crs: str = "epsg:2380") -> None:
        self.crs = crs
        self.geo_dir = data_dir / "geo" / "Base"
        self.nation = gpd.read_file(self.geo_dir / "nation.shp")
        self.province = gpd.read_file(self.geo_dir / "province.shp")
        self.power_grid = gpd.read_file(self.geo_dir / "power_grid.shp")
        self.bound = self._map_bound().to_crs(self.crs)
        self.bound_color = "gainsboro"

    @staticmethod
    def _map_bound() -> gpd.GeoDataFrame:
        points = pd.DataFrame(
            {
                "x": [72, 135.6, 110, 123, 106.5, 123],
                "y": [40, 48.4, 17.5, 54, 2.8, 24.5],
            }
        )
        return gpd.GeoDataFrame(
            points,
            geometry=[Point(xy) for xy in zip(points["x"], points["y"])],
            crs="epsg:4326",
        )

    @staticmethod
    def hu_line() -> gpd.GeoDataFrame:
        return gpd.GeoDataFrame(
            {"name": ["Heihe-Tengchong"]},
            geometry=[LineString([(127.5, 50.25), (98.5, 24.13)])],
            crs="epsg:4326",
        )

    def draw_base(
        self,
        ax: plt.Axes,
        natn_fc: str = "gainsboro",
        natn_ec: str = "gainsboro",
        grid_ec: str = "white",
        add_south: bool = True,
        add_compass: bool = True,
    ) -> None:
        ax.axis("off")
        ax.set_xlim(self.bound.geometry[0].x, self.bound.geometry[1].x)
        ax.set_ylim(self.bound.geometry[2].y, self.bound.geometry[3].y)
        self.nation.to_crs(self.crs).plot(
            ax=ax,
            edgecolor=natn_ec,
            facecolor=natn_fc,
            linewidth=1.0,
            rasterized=True,
        )
        self.power_grid.boundary.to_crs(self.crs).plot(
            ax=ax,
            edgecolor=grid_ec,
            linewidth=0.5,
            rasterized=True,
        )
        self.nation.boundary.to_crs(self.crs).plot(
            ax=ax,
            edgecolor=self.bound_color,
            linewidth=0.5,
            rasterized=True,
        )
        if add_south:
            self.add_south_sea(ax)
        if add_compass:
            self.add_compass(ax)

    def add_south_sea(self, ax: plt.Axes, loc: list[float] | None = None) -> None:
        loc = loc or [0.89, 0.025, 0.18, 0.2]
        south = ax.inset_axes(loc, transform=ax.transAxes)
        self.province.boundary.to_crs(self.crs).plot(
            ax=south,
            edgecolor="white",
            facecolor="gainsboro",
            linewidth=0.5,
            rasterized=True,
        )
        self.nation.boundary.to_crs(self.crs).plot(
            ax=south,
            edgecolor="gainsboro",
            linewidth=0.5,
            rasterized=True,
        )
        south.set_xlim(self.bound.geometry[4].x, self.bound.geometry[5].x)
        south.set_ylim(self.bound.geometry[4].y, self.bound.geometry[5].y)
        south.set_xticks([])
        south.set_yticks([])

    def add_compass(self, ax: plt.Axes, loc: list[float] | None = None) -> None:
        loc = loc or [1.02, 0.82, 0.035, 0.11]
        compass = ax.inset_axes(loc, transform=ax.transAxes)
        compass.text(0.5, 0.98, "N", ha="center", va="bottom", fontsize=18, family="Times New Roman")
        compass.arrow(
            0.5,
            0.05,
            0,
            0.68,
            width=0.08,
            head_width=0.35,
            head_length=0.22,
            length_includes_head=True,
            fc="black",
            ec="black",
        )
        compass.set_xlim(0, 1)
        compass.set_ylim(0, 1)
        compass.axis("off")

    def add_hu_line(self, ax: plt.Axes) -> None:
        self.hu_line().to_crs(self.crs).plot(
            ax=ax,
            linestyle="-.",
            linewidth=2.0,
            color="black",
            alpha=0.5,
        )

    def add_colorbar(
        self,
        fig: plt.Figure,
        vmax: float,
        label: str,
        vmin: float = 0,
        cmap: str = "autumn_r",
        extend: str = "max",
        loc: list[float] | None = None,
        vertical: bool = True,
        norm=None,
    ) -> None:
        import matplotlib as mpl

        loc = loc or ([0.17, 0.45, 0.02, 0.23] if vertical else [0.08, 0.12, 0.30, 0.025])
        cax = fig.add_axes(loc)
        scalar_norm = norm if norm is not None else mpl.colors.Normalize(vmin=vmin, vmax=vmax)
        sm = plt.cm.ScalarMappable(cmap=cmap, norm=scalar_norm)
        sm.set_array([])
        cbar = fig.colorbar(sm, cax=cax, extend=extend, orientation="vertical" if vertical else "horizontal")
        cbar.outline.set_edgecolor("none")
        cbar.ax.tick_params(labelsize=12)
        cbar.set_label(label, fontsize=18, labelpad=8)
