"""Audit the archived RxInfer trajectory, or explicitly redraw five manuscript pages."""

from __future__ import annotations

import argparse
import csv
import hashlib
import math
import re
import statistics
from pathlib import Path

from normal_reference import checked_reference, rate_parts

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "docs/manuscript"
DATA = PAPER / "figures"
SPEC = ROOT / "specs/normal_vmp.gnn.md"
PAGES = ("cover", "model", "sample", "variance", "trajectory")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit(p, data, rows):
    n = len(data)
    if n != p["n_observations"] or not n or len(rows) != p["vmp_iterations"] or not rows:
        raise ValueError("Sample or trajectory length differs from GNN")
    v0, mu0 = p["m_prior_variance"], p["m_prior_mean"]
    shape = p["w_prior_shape"] + n / 2
    for k, row in enumerate(rows):
        step, mu, v, w, _ = row
        if not all(map(math.isfinite, row)) or step != k + 1 or min(w, v) <= 0:
            raise ValueError(f"Invalid iteration {k + 1}")
        target = 1 / (1 / v0 + n * w)
        expected = target * (mu0 / v0 + w * math.fsum(data))
        if not math.isclose(v, target) or not math.isclose(mu, expected):
            raise ValueError(f"Mean update mismatch at {k + 1}")
        if k:
            parts = rate_parts(data, rows[k - 1][1], rows[k - 1][2], p["w_prior_rate"])
            if not math.isclose(w, shape / sum(parts)):
                raise ValueError(f"Precision update mismatch at {k + 1}")


def evidence():
    if f"GNN SHA256 {digest(SPEC)}" not in (DATA / "source.txt").read_text().splitlines():
        raise ValueError("GNN source changed. Rerun scripts/capture_normal.jl")
    p = {
        key: float(value)
        for key, value in re.findall(r"^(\w+)=\{\(([^)]+)\)\}$", SPEC.read_text(), flags=re.MULTILINE)
    }
    with (DATA / "sample.csv").open() as f:
        data = [float(row["observation"]) for row in csv.DictReader(f)]
    with (DATA / "iterations.csv").open() as f:
        rows = [tuple(map(float, row.values())) for row in csv.DictReader(f)]
    audit(p, data, rows)
    return p, data, rows


def manifest():
    paths = [
        Path(__file__),
        ROOT / "scripts/normal_reference.py",
        ROOT / "scripts/capture_normal.jl",
        SPEC,
        *(DATA / name for name in ("source.txt", "sample.csv", "iterations.csv")),
        *(DATA / f"{name}.png" for name in PAGES),
    ]
    return "".join(f"{digest(path)}  {path.relative_to(ROOT)}\n" for path in paths)


def render(p, data, rows):
    # Keep the verification path usable without any plotting dependencies.
    import matplotlib as mpl

    mpl.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib import patheffects

    ink, accent, muted = "#101010", "#ae1313", "#535353"
    paper, highlight = "#ffffff", "#ff7777"
    mpl.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 12,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.edgecolor": "#999999",
            "axes.facecolor": "none",
            "xtick.color": ink,
            "ytick.color": ink,
            "mathtext.fontset": "dejavusans",
        }
    )
    n, k = len(data), len(rows)
    _, mu, _, w, f = rows[-1]
    ybar = statistics.fmean(data)

    def label(x, y, text, size=13, color=ink, weight="normal", align="left"):
        fig.text(x, y, text, ha=align, va="center", fontsize=size, color=color, weight=weight)

    def page(number, title):
        nonlocal fig
        fig = plt.figure(figsize=(7, 7.75), facecolor=paper)
        label(0.065, 0.941, f"0{number}   /   NORMAL INFERENCE", 11, accent, "bold")
        label(0.935, 0.941, f"SEED   {p['seed']:g}", 11, accent, "bold", "right")
        fig.add_artist(plt.Line2D([0.065, 0.935], [0.912, 0.912], color=accent, lw=1.2))
        label(0.065, 0.856, title, 21, ink, "bold")

    def save(name):
        fig.savefig(DATA / f"{name}.png", dpi=250, metadata={"Software": "normal_figures.py"})
        plt.close(fig)

    # Equal peak heights show the change in width on a shared m scale.
    fig = plt.figure(figsize=(7, 6.7), facecolor=ink)
    label(0.063, 0.93, "RXINFER    /    VARIATIONAL MESSAGE PASSING", 12, highlight, "bold")
    label(0.063, 0.825, "Learning a mean", 27, "white", "bold")
    label(0.935, 0.93, f"n = {n}", 12, "white", "bold", "right")
    label(0.063, 0.746, f"Final mean   {mu:.4f}", 14, "white")
    width = f"SD   {math.sqrt(rows[0][2]):.3f}   →   {math.sqrt(rows[-1][2]):.3f}"
    label(0.935, 0.746, width, 14, highlight, "bold", "right")
    ax = fig.add_axes([0.12, 0.15, 0.815, 0.53])
    x = np.linspace(-10, 10, 1601)
    for t, center, variance, *_ in rows:
        height = 0.85 * np.exp(-0.5 * (x - center) ** 2 / variance)
        c = paper if t == 1 else highlight
        ax.fill_between(x, t, t - height, color=c, alpha=0.68)
        ax.plot(x, t - height, color=c, lw=1.5)
    ax.set(xlim=(-10, 10), ylim=(k + 0.3, 0), yticks=range(1, k + 1), xticks=range(-10, 11, 2))
    ax.tick_params(colors="white", length=0, pad=8)
    ax.spines[:].set_visible(False)
    label(0.065, 0.046, "Step", 11, "white", "bold")
    label(0.54, 0.046, "Mean parameter m  •  each peak scaled to one", 11, "white", align="center")
    save("cover")

    page(1, "Two independent priors")
    graph = fig.add_axes([0, 0, 1, 1])
    graph.set(xlim=(0, 1), ylim=(0, 1))
    graph.axis("off")
    for x, name, symbol, text, color in (
        (
            0.268,
            "MEAN",
            "m",
            f"Normal  •  mean {p['m_prior_mean']:g}\nvariance {p['m_prior_variance']:g}",
            ink,
        ),
        (
            0.732,
            "PRECISION",
            "w",
            f"Gamma  •  shape {p['w_prior_shape']:g}\nrate {p['w_prior_rate']:g}",
            accent,
        ),
    ):
        graph.annotate(
            "",
            (0.5, 0.376),
            (x, 0.54),
            arrowprops={
                "arrowstyle": "-|>",
                "lw": 2.5,
                "color": color,
                "shrinkA": 25,
                "shrinkB": 25,
                "mutation_scale": 19,
            },
        )
        graph.scatter(x, 0.54, s=2180, color=color)
        label(x, 0.54, symbol, 22, "white", "bold", "center")
        label(x, 0.737, name, 12, color, "bold", "center")
        label(x, 0.665, text, 14, align="center")
    graph.scatter(0.50, 0.376, s=2300, color=ink)
    label(0.5, 0.376, r"$y_i$", 21, "white", "bold", "center")
    label(0.5, 0.268, f"{n} CONDITIONALLY INDEPENDENT READINGS", 12, ink, "bold", "center")
    label(0.5, 0.196, "Normal  •  mean m  •  variance 1 / w", 15, align="center")
    label(0.5, 0.08, "Mean field approximation     q(m, w) = q(m) q(w)", 13, accent, "bold", "center")
    save("model")

    page(2, "One draw of the sample")
    ax = fig.add_axes([0.135, 0.31, 0.81, 0.40])
    bins = range(math.floor(min(data)), math.ceil(max(data)) + 1)
    counts, *_ = ax.hist(data, bins=bins, color=ink, rwidth=0.91)
    ax.plot(data, [-1.4] * n, "|", markersize=10, color=ink, clip_on=False)
    for value, color, style in ((p["data_mean"], muted, "--"), (ybar, accent, "-")):
        marker = ax.axvline(value, color=color, lw=2.5, ls=style)
        marker.set_path_effects([patheffects.withStroke(linewidth=4.7, foreground="white")])
    ax.set(
        xlabel="Observation",
        ylabel="Count per unit bin",
        ylim=(-2.6, max(counts) * 1.09),
        yticks=range(0, int(max(counts)) + 1, 5),
    )
    for x, name, mean, precision, color in (
        (0.066, "GENERATOR   /   DASHED", p["data_mean"], p["data_precision"], muted),
        (0.55, "SAMPLE   /   SOLID", ybar, 1 / statistics.variance(data), accent),
    ):
        label(x, 0.178, name, 11, color, "bold")
        label(x, 0.12, f"Mean   {mean:.4f}", 14)
        label(x, 0.073, f"Precision   {precision:.4f}", 14)
    save("sample")

    page(3, "What a point estimate misses")
    # Hold the incoming mean factor fixed. The earliest update has a visible effect.
    _, center, variance, *_ = rows[0]
    plugin, extra = rate_parts(data, center, variance, p["w_prior_rate"])
    shape = p["w_prior_shape"] + n / 2
    label(0.065, 0.762, "Step 1 mean factor  →  step 2 precision", 15)
    label(0.065, 0.684, f"Gamma shape {shape:g}    /    rate contributions", 12, ink, "bold")
    ax = fig.add_axes([0.067, 0.53, 0.865, 0.105])
    for width, left, color in ((plugin, 0, ink), (extra, plugin, muted)):
        ax.barh([0], [width], left=[left], color=color)
        ax.text(
            left + width / 2,
            0,
            f"{width:.2f}",
            color="white",
            ha="center",
            va="center",
            weight="bold",
            size=15,
        )
    ax.set_xlim(0, plugin + extra)
    ax.axis("off")
    label(0.065, 0.475, "Prior rate + half squared residuals", 12, ink, "bold")
    label(0.933, 0.475, "n × v / 2", 13, muted, "bold", "right")
    for y, text, value, color in (
        (0.36, "Drop mean uncertainty", shape / plugin, ink),
        (0.27, "Include mean uncertainty", shape / (plugin + extra), accent),
    ):
        label(0.065, y, text, 15, color, "bold")
        label(0.933, y, f"E[w]  {value:.6f}", 15, color, "bold", "right")
    label(0.065, 0.151, f"Omitting variance raises this precision by {100 * extra / plugin:.1f}%.", 14)
    label(0.065, 0.085, "Only this update changes. The input mean stays fixed.", 12)
    save("variance")

    page(4, "Following both messages")
    steps = list(range(1, k + 1))
    for y, col, name, color, end in ((0.551, 1, "MEAN", ink, mu), (0.275, 3, "PRECISION", accent, w)):
        label(0.065, y + 0.186, f"{name}    /    final {end:.6f}", 12, color, "bold")
        ax = fig.add_axes([0.15, y, 0.78, 0.139])
        ax.plot(steps, [row[col] for row in rows], "o-", lw=2.3, ms=6, color=color)
        ax.set(xticks=steps, xlim=(0.7, k + 0.3))
        ax.set_yticks([-4, -2, 0] if col == 1 else [0, 0.05, 0.10, 0.15])
        ax.margins(y=0.15)
    label(0.54, 0.192, "Recorded iteration", 12, align="center")
    label(0.065, 0.121, f"Variational free energy    {rows[0][-1]:.3f}   →   {f:.3f}", 16, ink, "bold")
    ref, _ = checked_reference(p, data)
    deficit = 100 * (1 - rows[-1][2] / ref.variance)
    label(0.065, 0.057, f"Final mean variance is {deficit:.3f}% below the numerical reference.", 12)
    save("trajectory")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true")
    action.add_argument("--write", action="store_true")
    args = parser.parse_args()
    inputs = evidence()
    p, data, rows = inputs
    reference, _ = checked_reference(p, data)
    print(reference)
    print(f"Relative variance shortfall {(1 - rows[-1][2] / reference.variance):.6%}")
    receipt = DATA / "SHA256SUMS"
    if args.write:
        render(*inputs)
        receipt.write_text(manifest())
    elif receipt.read_text() != manifest():
        raise SystemExit("Stale figure inputs or outputs. Review the capture and regenerate.")
    print("Verified Normal coordinates and five manuscript graphics")


if __name__ == "__main__":
    main()
