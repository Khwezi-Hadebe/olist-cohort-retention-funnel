"""Design tokens for every chart. Change the palette here and nowhere else.

Palette: mint (60% main), purple (30% secondary), mango (10% accent).
Mint is the canvas, purple carries the data, mango marks the one thing to look at.
Mango is below 3:1 contrast on mint, so a mango mark always gets a visible label.
"""

from __future__ import annotations

import matplotlib as mpl
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap

# Palette
MINT_50 = "#F3FBF7"
MINT_100 = "#E3F6EC"
MINT_200 = "#C8EDDB"
MINT_300 = "#A3DFC4"
PURPLE_50 = "#F1EDFB"
PURPLE_300 = "#B9A6E8"
PURPLE_500 = "#6B4FC8"
PURPLE_700 = "#45308F"
PURPLE_900 = "#261A55"
MANGO_400 = "#FFB547"
MANGO_500 = "#F29A1F"
MANGO_700 = "#B86A00"

# Roles
SURFACE = MINT_50
PANEL = MINT_100
GRID = MINT_200
TEXT_PRIMARY = "#1F1A33"
TEXT_SECONDARY = "#5B5670"
DATA = PURPLE_500
DATA_MUTED = PURPLE_300
ACCENT = MANGO_500

# Sequential ramp for magnitude (one hue, light to dark).
SEQUENTIAL = LinearSegmentedColormap.from_list(
    "olist_purple", [PURPLE_50, PURPLE_300, PURPLE_500, PURPLE_700, PURPLE_900]
)

FONT_PREFERENCE = ("Inter", "Space Grotesk", "Sora", "Helvetica Neue", "Arial", "DejaVu Sans")


def pick_font(preference: tuple[str, ...] = FONT_PREFERENCE) -> str:
    """First font family from `preference` that is installed (DejaVu Sans always is)."""
    installed = {font.name for font in font_manager.fontManager.ttflist}
    return next((name for name in preference if name in installed), "DejaVu Sans")


def apply_theme() -> None:
    """Set matplotlib defaults: mint surfaces, recessive grid, no top/right spines."""
    mpl.rcParams.update(
        {
            "font.family": pick_font(),
            "font.size": 11,
            "figure.facecolor": SURFACE,
            "figure.dpi": 110,
            "savefig.facecolor": SURFACE,
            "savefig.dpi": 160,
            "savefig.bbox": "tight",
            "axes.facecolor": SURFACE,
            "axes.edgecolor": GRID,
            "axes.labelcolor": TEXT_SECONDARY,
            "axes.titlecolor": TEXT_PRIMARY,
            "axes.titlesize": 15,
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "axes.titlepad": 14,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "axes.axisbelow": True,
            "grid.color": GRID,
            "grid.linewidth": 0.8,
            "xtick.color": TEXT_SECONDARY,
            "ytick.color": TEXT_SECONDARY,
            "xtick.major.size": 0,
            "ytick.major.size": 0,
            "lines.linewidth": 2,
            "legend.frameon": False,
        }
    )
