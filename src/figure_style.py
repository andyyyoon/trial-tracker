"""One house style for every chart, so they look like figures in a paper.

Call `apply_style()` once before drawing. The sizes below are for a figure
printed about 7 inches wide; the smallest text then lands near 7 pt, which is
the usual floor for print.
"""
import matplotlib as mpl
import matplotlib.pyplot as plt

BLUE, ORANGE, GREY, PALE, INK, META = (
    "#257de0", "#f47230", "#8c8a82", "#c9c7bf", "#1a1a1a", "#6b6b6b",
)
BASE, SMALL, TINY = 10, 9, 8  # titles and labels, legends and notes, tick labels


def apply_style():
    """Set the look of every chart drawn after this call."""
    plt.rcdefaults()
    mpl.rcParams.update({
        "font.size": BASE,
        "axes.titlesize": BASE,
        "axes.labelsize": BASE,
        "legend.fontsize": SMALL,
        "xtick.labelsize": TINY,
        "ytick.labelsize": TINY,
        "axes.titlelocation": "left",
        "axes.titleweight": "regular",
        "axes.titlepad": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": META,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": META,
        "ytick.color": META,
        "xtick.direction": "out",
        "ytick.direction": "out",
        "legend.frameon": False,
        "figure.dpi": 150,
        "savefig.dpi": 400,          # print quality
        "savefig.bbox": "tight",
        "pdf.fonttype": 42,          # real text in a PDF, not outlines
        "ps.fonttype": 42,
    })


def save(fig, path):
    """Write the figure and close it, so a long script does not fill memory."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)
    return path
