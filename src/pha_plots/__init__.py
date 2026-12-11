"""pha_plots — transcriptome visualisation utilities for PhatnaniLab."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__: str = version("pha-plots")
except PackageNotFoundError:  # pragma: no cover
    __version__ = "0.2.0"

__all__ = [
    "__version__",
    "draw_frontal_cortex",
    "draw_motor_cortex",
    "draw_spinal_cord",
    "plot_visium_slide",
    "draw_colorbar"
]

from .spatial import draw_frontal_cortex, draw_motor_cortex, draw_spinal_cord, plot_visium_slide
from .utils import draw_colorbar
