# pha-plots

Transcriptome visualisation utilities for PhatnaniLab.

[![CI](https://github.com/PhatnaniLab/phatnani_transcriptome_plots/actions/workflows/ci.yml/badge.svg)](https://github.com/PhatnaniLab/phatnani_transcriptome_plots/actions/workflows/ci.yml)
[![PyPI version](https://img.shields.io/pypi/v/pha-plots.svg)](https://pypi.org/project/pha-plots/)
[![Python versions](https://img.shields.io/pypi/pyversions/pha-plots.svg)](https://pypi.org/project/pha-plots/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## Installation

```bash
pip install pha-plots
```

Install with optional development dependencies:

```bash
pip install "pha-plots[dev]"
```

## Usage

### Cortical slices

`draw_frontal_cortex` and `draw_motor_cortex` each accept a list of per-layer
numeric values (outermost layer first), a colormap, and optional normalization
bounds.  Frontal cortex uses 7 layers (I–VI and white matter); motor cortex
uses 6 (no layer IV).

![Summary of Frontal Cortex](https://github.com/PhatnaniLab/phatnani_transcriptome_plots/blob/main/img/CORTEX.png "Frontal Cortex AAR Plot")

```python
import matplotlib.pyplot as plt
from pha_plots import draw_frontal_cortex, draw_motor_cortex

fig, (ax_f, ax_m) = plt.subplots(1, 2, figsize=(4, 3))

draw_frontal_cortex(
    ax_f,
    values=[0.1, 0.4, 0.8, 0.3, 0.6, 0.9, 0.5],  # 7 layers
    cmap="viridis",
    vmin=0, vmax=1,
)

draw_motor_cortex(
    ax_m,
    values=[0.2, 0.5, 0.7, 0.4, 0.8, 0.6],  # 6 layers
    cmap="viridis",
    vmin=0, vmax=1,
)

for ax in (ax_f, ax_m):
    ax.set_aspect("equal")
    ax.autoscale()
    ax.axis("off")
```

Pass `is_sig` (a list of booleans, one per layer) to mark significant layers
with an annotation character:

```python
draw_frontal_cortex(
    ax, values, "viridis", vmin=0, vmax=1,
    is_sig=[False, False, True, False, True, False, False],
    sig_annotation_char="*",
)
```

### Spinal cord cross-section

`draw_spinal_cord` accepts a dictionary mapping anatomical region IDs to
values.  Any region absent from the dictionary is filled with `nan_color`
(default `'lightgray'`).

Recognized region IDs:

| ID | Anatomy |
|----|---------|
| `Dors_Edge` | Dorsal edge |
| `Lat_Edge` | Lateral edge (bilateral) |
| `Vent_Edge` | Ventral edge |
| `Dors_Med_White` | Dorsal median white matter |
| `Med_Lat_White` | Medial–lateral white matter (bilateral) |
| `Vent_Lat_White` | Ventral lateral white matter (bilateral) |
| `Vent_Med_White` | Ventral median white matter |
| `Dors_Horn` | Dorsal horn (bilateral) |
| `Vent_Horn` | Ventral horn (bilateral) |
| `Med_Grey` | Medial grey matter |
| `Cent_Can` | Central canal |

![Summary of Spinal Cord](https://github.com/PhatnaniLab/phatnani_transcriptome_plots/blob/main/img/SPINAL_CORD.png "Spinal Cord AAR Plot")

```python
from pha_plots import draw_spinal_cord

fig, ax = plt.subplots(figsize=(3, 3))

draw_spinal_cord(
    ax,
    values={
        "Dors_Horn":      0.9,
        "Vent_Horn":      0.7,
        "Med_Grey":       0.4,
        "Dors_Med_White": 0.2,
        "Vent_Med_White": 0.3,
    },
    cmap="plasma",
    vmin=0, vmax=1,
)

ax.set_aspect("equal")
ax.autoscale()
ax.axis("off")
```

Significance annotations use the same `is_sig` / `sig_annotation_char`
pattern, but `is_sig` is a `dict[str, bool]` keyed by region ID:

```python
draw_spinal_cord(
    ax, values, "plasma", vmin=0, vmax=1,
    is_sig={"Dors_Horn": True, "Vent_Horn": False},
)
```

### Colorbar

`draw_colorbar` creates a colorbar inset directly inside an existing axis at a
bounding box given in data coordinates `(x0, y0, width, height)`, so it moves
and scales with the plot.

```python
from pha_plots.utils import draw_colorbar

cbar, cax = draw_colorbar(
    ax,
    xycoords=(x_max + 0.02, y_min, 0.04, y_max - y_min),
    cmap="viridis",
    vmin=0, vmax=1,
    orientation="vertical",
    label="Expression (normalised)",
)
```

`cbar` is the `matplotlib.colorbar.Colorbar` instance; `cax` is the inset
`Axes` on which it was drawn.  Both are returned so tick positions, labels, and
other properties can be adjusted after the call:

```python
cbar.set_ticks([0, 0.5, 1])
cax.yaxis.set_tick_params(labelsize=6)
```

### Combining all four

```python
import matplotlib.pyplot as plt
from pha_plots import draw_frontal_cortex, draw_motor_cortex, draw_spinal_cord
from pha_plots.utils import draw_colorbar

CMAP, VMIN, VMAX = "viridis", 0.0, 1.0

fig, axes = plt.subplots(1, 3, figsize=(8, 3))

draw_frontal_cortex(
    axes[0],
    values=[0.1, 0.4, 0.8, 0.3, 0.6, 0.9, 0.5],
    cmap=CMAP, vmin=VMIN, vmax=VMAX,
)
draw_motor_cortex(
    axes[1],
    values=[0.2, 0.5, 0.7, 0.4, 0.8, 0.6],
    cmap=CMAP, vmin=VMIN, vmax=VMAX,
)
draw_spinal_cord(
    axes[2],
    values={"Dors_Horn": 0.9, "Vent_Horn": 0.7, "Med_Grey": 0.4},
    cmap=CMAP, vmin=VMIN, vmax=VMAX,
)

axes[0].set_title("Frontal Cortex", fontsize=8)
axes[1].set_title("Motor Cortex", fontsize=8)
axes[2].set_title("Spinal Cord", fontsize=8)

for ax in axes:
    ax.set_aspect("equal")
    ax.autoscale()
    ax.axis("off")

# Add a shared colorbar just outside the spinal cord panel.
x0, x1 = axes[2].get_xlim()
y0, y1 = axes[2].get_ylim()
draw_colorbar(
    axes[2],
    xycoords=(x1 + 0.02 * (x1 - x0), y0, 0.04 * (x1 - x0), y1 - y0),
    cmap=CMAP, vmin=VMIN, vmax=VMAX,
    label="Expression",
)

plt.tight_layout()
plt.savefig("expression_figure.pdf", bbox_inches="tight")
```

![Summary of All Plots](https://github.com/PhatnaniLab/phatnani_transcriptome_plots/blob/main/img/ALL_PLOTS.png "All Tissue AAR Plots")


### Visium spatial slides

`plot_visium_slide` renders the tissue image from a Space Ranger output
directory and optionally overlays a scatter of capture spots.  The
`spaceranger_output_path` argument should be the root output folder — the
function locates `outs/spatial/tissue_positions.csv`,
`outs/spatial/scalefactors_json.json`, and the tissue image automatically.

```python
import matplotlib.pyplot as plt
from pha_plots.spatial import plot_visium_slide

fig, ax = plt.subplots(1, 2, figsize=(6, 3), dpi=150)

plot_visium_slide(
    ax[0],
    spaceranger_output_path='./img',
    add_spots=False
)

plot_visium_slide(
    ax[1],
    spaceranger_output_path='./img',
    in_tissue=True,
    spot_scale=2.0
)
```

![Visium slide without and with spot overlay](https://github.com/PhatnaniLab/phatnani_transcriptome_plots/blob/main/img/VISIUM_NO_OVERLAY.png "Visium slide")


Colour spots by a per-spot `pandas.Series` (indexed by spot coordinate) and add a
colorbar:

```python
import pandas as pd
import matplotlib.pyplot as plt
from pha_plots.spatial import plot_visium_slide
from pha_plots.utils import draw_colorbar

expression = pd.Series(...)  # per-barcode values, indexed by spot coordinate

fig, ax = plt.subplots(figsize=(5, 5))

plot_visium_slide(
    ax,
    spaceranger_output_path='img',
    c=expression,
    cmap='viridis',
    vmin=0, vmax=expression.max(),
    alpha=0.8,
)

draw_colorbar(
    ax,
    xy=(0.82, 0.1, 0.04, 0.4),
    xycoords='axes fraction',
    cmap='viridis',
    vmin=0, vmax=expression.max(),
    label='Expression',
)
```

Pass `in_tissue=True` to instead colour spots by their in-tissue flag (gray =
outside, red = inside), which is useful for QC:

```python
plot_visium_slide(ax, spaceranger_output_path='img', in_tissue=True)
```

Pass `draw_center_grid=((row, col), angle)` to draw an orientation compass: a
crosshair centred on that array position, with an arrow along one arm pointing
`angle` degrees counter-clockwise from the array x-axis (increasing `array_col`,
pointing right). The centre does not need to fall on a spot. Style it with
`center_grid_kwargs`, which is passed to `draw_visium_center_grid`:

```python
plot_visium_slide(
    ax,
    spaceranger_output_path='img',
    in_tissue=True,
    draw_center_grid=((38, 64), 90),
    center_grid_kwargs=dict(color='white', radius=12, lw=2),
)
```


## Development setup

```bash
git clone https://github.com/PhatnaniLab/phatnani_transcriptome_plots.git
cd phatnani_transcriptome_plots
pip install -e ".[dev]"
pytest
```

## License

MIT — see [LICENSE](LICENSE).
