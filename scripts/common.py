from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
from shapely.geometry import LineString, Point, Polygon


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "outputs"
BUILD_DIR = ROOT / "tmp" / "figure_build"
COMPONENT_DIR = BUILD_DIR / "components"
FINAL_DIR = OUTPUT_DIR


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def clean_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(column).strip() for column in df.columns]
    return df


def read_csv_clean(path: Path, **kwargs) -> pd.DataFrame:
    return clean_columns(pd.read_csv(path, skipinitialspace=True, **kwargs))


def cell_polygon(lon: float, lat: float, cell_size: float = 0.25) -> Polygon:
    return Polygon(
        [
            (lon, lat),
            (lon + cell_size, lat),
            (lon + cell_size, lat - cell_size),
            (lon, lat - cell_size),
        ]
    )


def grid_geodataframe(
    df: pd.DataFrame,
    cell_size: float = 0.25,
) -> gpd.GeoDataFrame:
    geometry = [cell_polygon(row.lon, row.lat, cell_size) for row in df.itertuples()]
    return gpd.GeoDataFrame(df.copy(), geometry=geometry, crs="epsg:4326")


class MapViser:
    """Map helper preserving the settings used by the original figure code."""

    def __init__(self, data_dir: Path = DATA_DIR) -> None:
        self.crs = "epsg:2380"
        self.bound = self._map_bound().to_crs(self.crs)
        self.geo_dir = data_dir / "geo" / "Base"
        self.natn = gpd.read_file(self.geo_dir / "nation.shp")
        self.prov = gpd.read_file(self.geo_dir / "province.shp")
        self.grid = gpd.read_file(self.geo_dir / "power_grid.shp")
        self.hu_line = gpd.GeoDataFrame(
            {"name": ["Heihe-Tengchong"]},
            geometry=[LineString([(127.5, 50.25), (98.5, 24.13)])],
            crs="epsg:4326",
        )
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

    def add_hu_line(self, ax: plt.Axes) -> None:
        self.hu_line.to_crs(self.crs).plot(
            ax=ax,
            linestyle="-.",
            linewidth=2.0,
            label="Hu line",
            color="black",
            alpha=0.5,
        )

    def add_south_sea(
        self,
        ax: plt.Axes,
        loc: list[float] | None = None,
    ) -> None:
        loc = loc or [0.65, 0.15, 0.18, 0.18]
        south_sea = ax.inset_axes(loc, transform=ax.transAxes)
        self.prov.boundary.to_crs(self.crs).plot(
            ax=south_sea,
            edgecolor="white",
            facecolor="gainsboro",
            linestyle="-",
            linewidth=0.5,
            rasterized=True,
        )
        self.natn.boundary.to_crs(self.crs).plot(
            ax=south_sea,
            edgecolor="gainsboro",
            linestyle="-",
            linewidth=0.5,
            rasterized=True,
        )
        south_sea.set_xlim(self.bound.geometry[4].x, self.bound.geometry[5].x)
        south_sea.set_ylim(self.bound.geometry[4].y, self.bound.geometry[5].y)
        south_sea.set_xticks([])
        south_sea.set_yticks([])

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
    ) -> None:
        loc = loc or [0.17, 0.45, 0.02, 0.23]
        cax = fig.add_axes(loc)
        scalar = plt.cm.ScalarMappable(
            cmap=cmap,
            norm=plt.Normalize(vmin=vmin, vmax=vmax),
        )
        cbar = fig.colorbar(
            scalar,
            cax=cax,
            extend=extend,
            orientation="vertical" if vertical else "horizontal",
        )
        cbar.outline.set_edgecolor("none")
        cbar.ax.tick_params(labelsize=12)
        cax.minorticks_on()
        if vertical:
            cax.yaxis.tick_left()
        else:
            cax.xaxis.tick_bottom()
        cbar.set_label(label, font={"size": 18})

    def add_compass(
        self,
        ax: plt.Axes,
        loc: list[float] | None = None,
    ) -> None:
        loc = loc or [1.025, 0.82, 0.025, 0.1]
        compass_ax = ax.inset_axes(loc, transform=ax.transAxes)
        compass_ax.text(
            x=0.5,
            y=1.0,
            s="N",
            font={"family": "Times New Roman", "weight": "normal", "size": 18},
            horizontalalignment="center",
            verticalalignment="bottom",
        )
        compass_ax.arrow(
            x=0.5,
            y=0.99,
            dx=0,
            dy=0.01,
            length_includes_head=True,
            head_width=0.001,
            head_length=0.006,
            width=0.0005,
            fc="black",
            ec="silver",
        )
        compass_ax.axis("off")

    def draw_base(
        self,
        fig: plt.Figure,
        ax: plt.Axes,
        natn_fc: str = "none",
        natn_ec: str = "gainsboro",
        grid_ec: str = "white",
        add_south: bool = True,
    ) -> None:
        del fig
        ax.axis("off")
        ax.set_xlim(self.bound.geometry[0].x, self.bound.geometry[1].x)
        ax.set_ylim(self.bound.geometry[2].y, self.bound.geometry[3].y)
        self.natn.to_crs(self.crs).plot(
            ax=ax,
            edgecolor=natn_ec,
            facecolor=natn_fc,
            linestyle="-",
            linewidth=1.0,
            rasterized=True,
        )
        self.grid.boundary.to_crs(self.crs).plot(
            ax=ax,
            edgecolor=grid_ec,
            linestyle="-",
            linewidth=0.5,
            rasterized=True,
        )
        self.natn.boundary.to_crs(self.crs).plot(
            ax=ax,
            edgecolor=self.bound_color,
            linestyle="-",
            linewidth=0.5,
            rasterized=True,
        )
        if add_south:
            self.add_south_sea(ax, loc=[0.89, 0.025, 0.18, 0.2])
        self.add_compass(ax)
