"""Chart style for plain PDFs: monospace, grayscale, no decoration. Import it before drawing.

    import sys; sys.path.insert(0, "<skill>/scripts")
    from chartstyle import plt, GREYS, figure, bars, save

    fig, ax = figure("Exact matches per round. x = rejected")
    ax.plot(range(9), ys, color=GREYS[0], marker="o", markersize=4, label="strategy")
    save(fig, "c1.png")

    fig, ax = figure("Flips per scorer, same rubric scored twice")
    bars(ax, ["sol", "luna", "haiku"], {"strategy": [4, 9, 18], "practices": [1, 2, 8]})
    save(fig, "c3.png")
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams.update({
    "font.family": "monospace", "font.size": 9,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.titlelocation": "left", "axes.titlesize": 9,
    "legend.frameon": False, "legend.fontsize": 7,
})
GREYS = ["#111111", "#666666", "#aaaaaa", "#d0d0d0"]


def figure(title, size=(6.4, 2.9)):
    fig, ax = plt.subplots(figsize=size)
    ax.set_title(title)
    return fig, ax


def bars(ax, categories, series, labels=True):
    """Grouped bars: one group per category, one bar per series (dict name -> values)."""
    n = len(series)
    w = 0.8 / n
    for j, (name, vals) in enumerate(series.items()):
        xs = [i + (j - (n - 1) / 2) * w for i in range(len(categories))]
        ax.bar(xs, vals, w, color=GREYS[j % len(GREYS)], edgecolor="#444444" if j >= 3 else None, label=name)
        if labels:
            for x, v in zip(xs, vals):
                ax.text(x, v + max(vals + [1]) * 0.015, str(v), ha="center", fontsize=7)
    ax.set_xticks(range(len(categories)))
    ax.set_xticklabels(categories)
    ax.legend()


def save(fig, path):
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    print(path)
