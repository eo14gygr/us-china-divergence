# src/theme_gta2040.py
"""
Neon plotting theme used across the U.S.–China charts.

- Background: deep navy with soft grid lines.
- Accent palette: cyan, magenta, purple, yellow, teal.
- Typography: sans-serif (falls back to DejaVu) with larger titles.
- Utilities: `glow` adds an outer glow to line plots, `title`/`caption` provide
  consistent placement and colour.

Import via `utils.configure_theme()` which ensures the theme is applied once
and returns the callable helpers.
"""

import matplotlib as mpl
import matplotlib.pyplot as plt

NEON = {
    "bg":      "#0b0f1a",  # deep navy/ink
    "panel":   "#0f1629",
    "grid":    "#27314a",
    "text":    "#e4e8ff",
    "cyan":    "#43f2ff",
    "magenta": "#ff3cc7",
    "purple":  "#9b6bff",
    "yellow":  "#ffe14d",
    "teal":    "#29ffc6",
}

def use():
    # Try a futuristic sans; fall back to DejaVu Sans
    mpl.rcParams.update({
        "figure.facecolor": NEON["bg"],
        "axes.facecolor": NEON["panel"],
        "savefig.facecolor": NEON["bg"],
        "text.color": NEON["text"],
        "axes.labelcolor": NEON["text"],
        "axes.edgecolor": NEON["grid"],
        "axes.titlecolor": NEON["text"],
        "xtick.color": NEON["text"],
        "ytick.color": NEON["text"],
        "grid.color": NEON["grid"],
        "grid.linestyle": "-",
        "grid.linewidth": 0.6,
        "axes.grid": True,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.spines.bottom": False,
        "legend.frameon": False,
        "font.size": 11,
        "axes.titlesize": 15,
        "axes.titlepad": 10,
        "axes.labelsize": 12,
        "figure.autolayout": False,
        "lines.linewidth": 2.6,
        "axes.prop_cycle": mpl.cycler(color=[NEON["cyan"], NEON["magenta"], NEON["purple"], NEON["yellow"], NEON["teal"]]),
    })

def glow(ax, lw_add=4, alpha=0.20):
    """
    Add a soft neon glow to each line on an axes by overplotting.
    Call AFTER plotting lines.
    """
    for line in ax.lines:
        x, y = line.get_xdata(orig=False), line.get_ydata(orig=False)
        glow_line, = ax.plot(x, y,
                             linewidth=line.get_linewidth()+lw_add,
                             color=line.get_color(),
                             alpha=alpha,
                             zorder=line.get_zorder()-1)
        glow_line.set_solid_capstyle("round")

def caption(fig, text, x=0.01, y=0.01):
    fig.text(x, y, text, color=NEON["text"], alpha=0.75, fontsize=9)

def title(ax, main, sub=None, *, subtitle_loc: str = "above"):
    """
    Set a stylized title with an optional subtitle placed above or below.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
    main : str
        Primary title text.
    sub : str | None
        Subtitle text.
    subtitle_loc : {"above", "below"}
        Where to position the subtitle relative to the main title.
    """
    ax.set_title(main, loc="left", pad=20)

    if not sub:
        return

    subtitle_loc = subtitle_loc.lower()
    if subtitle_loc == "below":
        ax.text(
            0,
            1.02,
            sub,
            transform=ax.transAxes,
            ha="left",
            va="bottom",
            color=NEON["text"],
            alpha=0.75,
            fontsize=10,
        )
    else:
        ax.text(
            0,
            1.18,
            sub,
            transform=ax.transAxes,
            ha="left",
            va="top",
            color=NEON["text"],
            alpha=0.75,
            fontsize=10,
        )
