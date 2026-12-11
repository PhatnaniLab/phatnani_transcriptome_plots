"""Visium slide plotting from Space Ranger output directories."""

from __future__ import annotations

import json
import os
from typing import Any

import matplotlib.colors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.image import AxesImage


def _spaceranger_spatial_path_expansion(path: str | os.PathLike[str], file: str) -> str:
    """Return the path to *file* inside the Space Ranger ``outs/spatial/`` directory."""
    return os.path.join(
        path,
        'outs',
        'spatial',
        file
    )


def get_visium_positions(
    spaceranger_output_path: str | os.PathLike[str]
) -> pd.DataFrame:
    """
    Load spot positions from a Space Ranger output directory.

    Reads ``outs/spatial/tissue_positions.csv`` and returns it indexed by
    barcode.

    :param spaceranger_output_path: Root of the Space Ranger output directory
        (the folder that contains ``outs/``).
    :type spaceranger_output_path: str or os.PathLike
    :returns: DataFrame with one row per spot and columns for ``in_tissue``,
        ``array_row``, ``array_col``, ``pxl_row_in_fullres``, and
        ``pxl_col_in_fullres``.
    :rtype: pandas.DataFrame
    """
    return pd.read_csv(
        _spaceranger_spatial_path_expansion(
            spaceranger_output_path,
            'tissue_positions.csv'
        ),
        index_col=0
    )


def get_visium_scales(
    spaceranger_output_path: str | os.PathLike[str]
) -> dict[str, Any]:
    """
    Load scale factors from a Space Ranger output directory.

    Reads ``outs/spatial/scalefactors_json.json``, which contains
    ``tissue_hires_scalef``, ``tissue_lowres_scalef``, and
    ``spot_diameter_fullres`` among other fields.

    :param spaceranger_output_path: Root of the Space Ranger output directory.
    :type spaceranger_output_path: str or os.PathLike
    :returns: Dictionary of scale factor key/value pairs.
    :rtype: dict
    """
    with open(
        _spaceranger_spatial_path_expansion(
            spaceranger_output_path,
            'scalefactors_json.json'
        )
    ) as f:
        scales: dict[str, Any] = json.load(f)
    return scales


def plot_visium_image(
    ax: Axes,
    spaceranger_output_path: str | os.PathLike[str],
    highres: bool = False
) -> AxesImage:
    """
    Render the tissue image from a Space Ranger output directory onto *ax*.

    :param ax: Axes on which to render the image.
    :type ax: matplotlib.axes.Axes
    :param spaceranger_output_path: Root of the Space Ranger output directory.
    :type spaceranger_output_path: str or os.PathLike
    :param highres: Use the high-resolution image (``tissue_hires_image.png``)
        instead of the low-resolution one. Defaults to ``False``.
    :type highres: bool
    :returns: The :class:`~matplotlib.image.AxesImage` returned by
        :func:`~matplotlib.axes.Axes.imshow`.
    :rtype: matplotlib.image.AxesImage
    """
    if highres:
        filename = 'tissue_hires_image.png'
    else:
        filename = 'tissue_lowres_image.png'

    image_path = _spaceranger_spatial_path_expansion(spaceranger_output_path, filename)

    _ref = ax.imshow(
        plt.imread(image_path),
        aspect="equal"
    )
    ax.set_xticks([])
    ax.set_yticks([])

    return _ref


def _array_to_pixel_transform(positions: pd.DataFrame) -> np.ndarray:
    """
    Fit an affine map from array grid coordinates to image pixel coordinates.

    :param positions: Positions table with ``array_row``, ``array_col``,
        ``pixel_row`` and ``pixel_col`` columns.
    :type positions: pandas.DataFrame
    :returns: 3x2 matrix ``M`` such that
        ``[array_row, array_col, 1] @ M == [pixel_row, pixel_col]``.
    :rtype: numpy.ndarray
    """
    design = np.column_stack([
        positions['array_row'].to_numpy(dtype=float),
        positions['array_col'].to_numpy(dtype=float),
        np.ones(len(positions))
    ])
    target = positions[['pixel_row', 'pixel_col']].to_numpy(dtype=float)
    transform: np.ndarray = np.linalg.lstsq(design, target, rcond=None)[0]
    return transform


def draw_visium_center_grid(
    ax: Axes,
    positions: pd.DataFrame,
    array_center: tuple[float, float],
    array_angle: float,
    radius: float = 8,
    color: Any = 'black',
    lw: float = 1.0,
    zorder: float = 3
) -> None:
    """
    Draw a grid compass on a Visium slide plot.

    The compass is a crosshair centred on *array_center* and rotated to
    *array_angle*, with an arrow along one arm. Array coordinates are mapped
    to image pixels by an affine fit over all spots, so the compass follows
    any rotation or flip of the array relative to the image, and
    *array_center* need not be a spot.

    :param ax: Axes holding the slide image.
    :type ax: matplotlib.axes.Axes
    :param positions: Positions table with ``array_row``, ``array_col``,
        ``pixel_row`` and ``pixel_col`` columns, in the image's pixel scale.
    :type positions: pandas.DataFrame
    :param array_center: ``(row, column)`` array coordinate of the compass centre.
    :type array_center: tuple[float, float]
    :param array_angle: Arrow direction in degrees, measured counter-clockwise
        from the array x-axis (increasing ``array_col``, pointing right).
        90 points toward decreasing ``array_row``.
    :type array_angle: float
    :param radius: Crosshair arm and arrow length, in spot-to-spot spacings.
        Defaults to ``8``.
    :type radius: float
    :param color: Line and arrow colour. Defaults to ``'black'``.
    :param lw: Line width. Defaults to ``1.0``.
    :type lw: float
    :param zorder: Drawing order for the compass artists. Defaults to ``3``.
    :type zorder: float
    """
    transform = _array_to_pixel_transform(positions)

    center_row, center_col = array_center
    # Work in (x, y) = (pixel_col, pixel_row), matching the scatter overlay.
    center_xy = (np.array([center_row, center_col, 1.0]) @ transform)[::-1]

    # Pixel displacement for one step along each array axis, as (x, y).
    col_step = transform[1][::-1]
    row_step = transform[0][::-1]

    # Neighbouring spots in a row are 2 columns apart on the Visium hex grid.
    _radius = radius * 2 * np.linalg.norm(col_step)

    x_axis = col_step / np.linalg.norm(col_step)
    y_axis = -row_step / np.linalg.norm(row_step)

    # Rotate the crosshair so the arrow lies along one of its arms.
    theta = np.deg2rad(array_angle)
    direction = np.cos(theta) * x_axis + np.sin(theta) * y_axis
    perpendicular = -np.sin(theta) * x_axis + np.cos(theta) * y_axis

    for axis in (direction, perpendicular):
        ends = np.vstack([center_xy - axis * _radius, center_xy + axis * _radius])
        ax.plot(ends[:, 0], ends[:, 1], color=color, lw=lw, zorder=zorder)

    ax.annotate(
        '',
        xy=center_xy + direction * _radius,
        xytext=center_xy,
        arrowprops=dict(arrowstyle='-|>', color=color, lw=lw, shrinkA=0, shrinkB=0),
        zorder=zorder
    )


def plot_visium_slide(
    ax: Axes,
    spaceranger_output_path: str | os.PathLike[str],
    highres: bool = False,
    add_spots: bool = True,
    add_spot_border: bool = True,
    in_tissue: bool = False,
    c: Any = None,
    alpha: float = 0.5,
    spot_scale: float = 1.0,
    draw_center_grid: tuple[tuple[float, float], float] | None = None,
    center_grid_kwargs: dict[str, Any] | None = None,
    **kwargs: Any
) -> AxesImage:
    """
    Plot a Visium tissue image with an optional spot overlay.

    Renders the tissue image via :func:`plot_visium_image`, then optionally
    overlays scatter points at each spot's pixel position. Spot positions and
    sizes are derived from the Space Ranger scale factors so they align
    correctly with the image regardless of whether the high- or low-resolution
    image is used.

    :param ax: Axes on which to draw the plot.
    :type ax: matplotlib.axes.Axes
    :param spaceranger_output_path: Root of the Space Ranger output directory.
    :type spaceranger_output_path: str or os.PathLike
    :param highres: Use the high-resolution tissue image. Defaults to ``False``.
    :type highres: bool
    :param add_spots: Overlay spots on the image. Defaults to ``True``.
    :type add_spots: bool
    :param add_spot_border: Draw a thin black border circle around each spot
        that has a colour value. Defaults to ``True``.
    :type add_spot_border: bool
    :param in_tissue: Colour spots by their ``in_tissue`` flag (gray = outside,
        red = inside). Overrides *c* when ``True``. Defaults to ``False``.
    :type in_tissue: bool
    :param c: Per-spot colour values. Accepts anything accepted by
        :func:`~matplotlib.axes.Axes.scatter` for its *c* argument. If a
        :class:`pandas.Series` indexed by spot row and column, values are aligned
        to spots via the ``array_row``/``array_col`` columns of the positions table.
    :param alpha: Spot opacity. Defaults to ``0.5``.
    :type alpha: float
    :param spot_scale: Multiplicative scaling factor for spot size relative to
        the diameter reported by Space Ranger. Defaults to ``1.0``.
    :type spot_scale: float
    :param draw_center_grid: ``(array_center, array_angle)`` tuple. When set,
        draw a grid compass (see :func:`draw_visium_center_grid`) centred on
        ``array_center``, a ``(row, column)`` array coordinate, with an arrow
        pointing ``array_angle`` degrees counter-clockwise from the array
        x-axis (pointing right). Defaults to ``None`` (no compass).
    :type draw_center_grid: tuple[tuple[float, float], float] or None
    :param center_grid_kwargs: Additional keyword arguments forwarded to
        :func:`draw_visium_center_grid`, e.g. ``radius``, ``color``, ``lw``.
        Ignored unless *draw_center_grid* is set. Defaults to ``None``.
    :type center_grid_kwargs: dict or None
    :param kwargs: Additional keyword arguments forwarded to
        :func:`~matplotlib.axes.Axes.scatter` for the filled spot layer,
        e.g. ``cmap``, ``vmin``, ``vmax``, ``norm``.
    :returns: The :class:`~matplotlib.image.AxesImage` from the underlying
        tissue image render.
    :rtype: matplotlib.image.AxesImage
    """
    _plot_ref = plot_visium_image(ax, spaceranger_output_path, highres=highres)

    if not add_spots and draw_center_grid is None:
        return _plot_ref

    scales = get_visium_scales(spaceranger_output_path)
    positions = get_visium_positions(spaceranger_output_path)

    if highres:
        scale_scalar = scales['tissue_hires_scalef']
    else:
        scale_scalar = scales['tissue_lowres_scalef']

    # Convert full-resolution pixel coordinates to image-resolution pixel coordinates.
    positions['pixel_row'] = positions['pxl_row_in_fullres'] * scale_scalar
    positions['pixel_col'] = positions['pxl_col_in_fullres'] * scale_scalar

    if draw_center_grid is not None:
        array_center, array_angle = draw_center_grid
        draw_visium_center_grid(
            ax,
            positions,
            array_center,
            array_angle,
            **(center_grid_kwargs or {})
        )

    if not add_spots:
        return _plot_ref

    if in_tissue:
        # Override c so spots are coloured by whether they fall inside the tissue.
        c = positions['in_tissue'].to_numpy()
        kwargs['cmap'] = matplotlib.colors.ListedColormap(['gray', 'red'])

    # Spot diameter in image pixels; sqrt converts area→radius then re-scales for scatter's
    # point-area unit (s), keeping visual size proportional to the actual capture area.
    _spot_diameter = np.sqrt(scales['spot_diameter_fullres'] * scale_scalar * 0.5) * spot_scale

    if isinstance(c, pd.Series):
        # Align colour values to the positions DataFrame using array grid coordinates.
        # Rename first: join needs a named Series, and the name must not clash
        # with an existing positions column.
        c = positions.join(
            c.rename('_spot_color'), on=['array_row', 'array_col']
        )['_spot_color'].to_numpy()

    ax.scatter(
        positions['pixel_col'],
        positions['pixel_row'],
        c=c,
        alpha=alpha,
        s=_spot_diameter,
        edgecolor="None",
        **kwargs
    )

    if add_spot_border:
        _c = None if c is None or isinstance(c, str) else np.asarray(c, dtype=object)
        if _c is not None and _c.shape == (len(positions),):
            # One value per spot: skip borders for spots with no colour value.
            # (RGB/RGBA arrays are 2-D and keep every border.)
            _edgeidx = pd.Series(pd.isna(_c), index=positions.index)
        else:
            _edgeidx = pd.Series(False, index=positions.index)

        ax.scatter(
            positions.loc[~_edgeidx, 'pixel_col'],
            positions.loc[~_edgeidx, 'pixel_row'],
            facecolor='None',
            edgecolor='black',
            alpha=1,
            lw=0.25,
            s=_spot_diameter
        )

    return _plot_ref
