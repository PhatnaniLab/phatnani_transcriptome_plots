"""Regression tests for the drawing functions and the Visium slide plotter."""

import json

import matplotlib

matplotlib.use("Agg")

import matplotlib.colors as mcolors  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pytest  # noqa: E402

from pha_plots import draw_colorbar, draw_spinal_cord  # noqa: E402
from pha_plots.spatial import draw_visium_center_grid, plot_visium_slide  # noqa: E402
from pha_plots.spatial.visium import get_visium_positions  # noqa: E402
from pha_plots.utils import normalize_colors  # noqa: E402


@pytest.fixture
def ax():
    fig, ax = plt.subplots()
    yield ax
    plt.close(fig)


# ── normalize_colors autoscaling ──────────────────────────────────────────────

class TestNormalizeColorsAutoscale:
    def test_default_range_spans_data(self):
        result = normalize_colors([1.0, 2.0, 3.0], "viridis")
        cmap = plt.get_cmap("viridis")
        np.testing.assert_allclose(result[0], cmap(0.0))
        np.testing.assert_allclose(result[2], cmap(1.0))

    def test_default_range_ignores_nan_and_strings(self):
        result = normalize_colors([np.nan, 1.0, "red", 3.0], "viridis")
        cmap = plt.get_cmap("viridis")
        np.testing.assert_allclose(result[1], cmap(0.0))
        np.testing.assert_allclose(result[3], cmap(1.0))
        assert result[2] == "red"

    def test_only_vmin_given(self):
        result = normalize_colors([0.0, 5.0, 10.0], "viridis", vmin=5.0)
        cmap = plt.get_cmap("viridis")
        np.testing.assert_allclose(result[1], cmap(0.0))
        np.testing.assert_allclose(result[2], cmap(1.0))


# ── draw_spinal_cord ──────────────────────────────────────────────────────────

class TestDrawSpinalCord:
    def test_regions_share_one_color_scale(self, ax):
        patches = draw_spinal_cord(ax, {"Dors_Horn": 1.0, "Vent_Horn": 5.0}, "viridis")
        cmap = plt.get_cmap("viridis")
        np.testing.assert_allclose(patches["Dors_Horn"][0].get_facecolor(), cmap(0.0))
        np.testing.assert_allclose(patches["Vent_Horn"][0].get_facecolor(), cmap(1.0))

    def test_nan_value_uses_nan_color(self, ax):
        patches = draw_spinal_cord(
            ax, {"Dors_Horn": 1.0, "Cent_Can": np.nan}, "viridis",
            vmin=0, vmax=1, nan_color="pink",
        )
        np.testing.assert_allclose(
            patches["Cent_Can"][0].get_facecolor(), mcolors.to_rgba("pink")
        )

    def test_missing_region_uses_nan_color(self, ax):
        patches = draw_spinal_cord(ax, {"Dors_Horn": 1.0}, "viridis", nan_color="pink")
        np.testing.assert_allclose(
            patches["Vent_Horn"][0].get_facecolor(), mcolors.to_rgba("pink")
        )


# ── draw_colorbar ─────────────────────────────────────────────────────────────

class TestDrawColorbar:
    def test_vertical_ticks_on_y_axis(self, ax):
        _, cax = draw_colorbar(ax, (0, 0, 0.1, 1), "viridis", 0, 1)
        np.testing.assert_allclose(cax.get_yticks(), [0, 1])

    def test_horizontal_ticks_on_x_axis(self, ax):
        _, cax = draw_colorbar(
            ax, (0, 0, 1, 0.1), "viridis", 0, 1, orientation="horizontal"
        )
        np.testing.assert_allclose(cax.get_xticks(), [0, 1])

    def test_user_ticks_are_kept(self, ax):
        _, cax = draw_colorbar(ax, (0, 0, 0.1, 1), "viridis", 0, 1, ticks=[0, 0.5, 1])
        np.testing.assert_allclose(cax.get_yticks(), [0, 0.5, 1])


# ── Visium ────────────────────────────────────────────────────────────────────

@pytest.fixture
def spaceranger_dir(tmp_path):
    """Write a minimal Space Ranger ``outs/spatial`` directory: a 4x6 hex grid."""
    spatial = tmp_path / "outs" / "spatial"
    spatial.mkdir(parents=True)

    rows = []
    for r in range(4):
        for col in range(r % 2, 12, 2):
            rows.append({
                "barcode": f"BC{r}_{col}",
                "in_tissue": int(col > 5),
                "array_row": r,
                "array_col": col,
                "pxl_row_in_fullres": 100 + r * 173.2,
                "pxl_col_in_fullres": 100 + col * 100.0,
            })
    pd.DataFrame(rows).to_csv(spatial / "tissue_positions.csv", index=False)

    (spatial / "scalefactors_json.json").write_text(json.dumps({
        "tissue_hires_scalef": 0.2,
        "tissue_lowres_scalef": 0.1,
        "spot_diameter_fullres": 50.0,
    }))
    plt.imsave(spatial / "tissue_lowres_image.png", np.ones((100, 150, 3)))
    return tmp_path


class TestPlotVisiumSlide:
    def test_unnamed_series_colors(self, ax, spaceranger_dir):
        positions = get_visium_positions(spaceranger_dir)
        c = positions.set_index(["array_row", "array_col"])["in_tissue"].astype(float)
        plot_visium_slide(ax, spaceranger_dir, c=c.rename(None))

    def test_series_named_like_positions_column(self, ax, spaceranger_dir):
        positions = get_visium_positions(spaceranger_dir)
        c = positions.set_index(["array_row", "array_col"])["in_tissue"]
        plot_visium_slide(ax, spaceranger_dir, c=c)

    def test_color_string_list(self, ax, spaceranger_dir):
        n = len(get_visium_positions(spaceranger_dir))
        plot_visium_slide(ax, spaceranger_dir, c=["red"] * n)

    def test_rgba_array(self, ax, spaceranger_dir):
        n = len(get_visium_positions(spaceranger_dir))
        plot_visium_slide(ax, spaceranger_dir, c=np.zeros((n, 4)))

    def test_nan_spots_have_no_border(self, ax, spaceranger_dir):
        n = len(get_visium_positions(spaceranger_dir))
        c = np.arange(n, dtype=float)
        c[:3] = np.nan
        plot_visium_slide(ax, spaceranger_dir, c=c)
        border = ax.collections[-1]
        assert len(border.get_offsets()) == n - 3

    def test_center_grid_without_spots(self, ax, spaceranger_dir):
        plot_visium_slide(
            ax, spaceranger_dir, add_spots=False,
            draw_center_grid=((1, 5), 45), center_grid_kwargs={"color": "red"},
        )
        assert len(ax.lines) == 2
        assert len(ax.texts) == 1  # the arrow annotation


class TestDrawVisiumCenterGrid:
    @pytest.fixture
    def positions(self, spaceranger_dir):
        positions = get_visium_positions(spaceranger_dir)
        positions["pixel_row"] = positions["pxl_row_in_fullres"] * 0.1
        positions["pixel_col"] = positions["pxl_col_in_fullres"] * 0.1
        return positions

    @staticmethod
    def _arrow_vector(ax):
        arrow = ax.texts[-1]
        return np.subtract(arrow.xy, arrow.xyann)

    def test_center_maps_to_pixels(self, ax, positions):
        draw_visium_center_grid(ax, positions, (2, 4), 0)
        # Each crosshair arm is centred on array (row 2, col 4).
        expected = (10 + 4 * 10.0, 10 + 2 * 17.32)
        for line in ax.lines:
            np.testing.assert_allclose(np.mean(line.get_xydata(), axis=0), expected)

    @pytest.mark.parametrize("angle, unit", [
        (0, (1, 0)),     # +array_col -> right
        (90, (0, -1)),   # -array_row -> up the image (smaller pixel row)
        (180, (-1, 0)),
    ])
    def test_arrow_direction(self, ax, positions, angle, unit):
        draw_visium_center_grid(ax, positions, (1, 5), angle, radius=1)
        vec = self._arrow_vector(ax)
        # radius=1 is one spot-to-spot spacing: 2 columns = 20 px.
        np.testing.assert_allclose(vec, np.multiply(unit, 20.0), atol=1e-6)

    def test_arrow_is_a_crosshair_arm(self, ax, positions):
        draw_visium_center_grid(ax, positions, (1, 5), 30)
        vec = self._arrow_vector(ax)
        arm = np.diff(ax.lines[0].get_xydata(), axis=0)[0]
        np.testing.assert_allclose(vec[0] * arm[1] - vec[1] * arm[0], 0, atol=1e-6)
