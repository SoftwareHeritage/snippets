#!/usr/bin/env python3
"""
Plot cumulative content space by percentile, as extracted from our contents tables.
"""

import csv
import math
from pathlib import Path

import matplotlib.pyplot as plt

HERE = Path(__file__).parent
INPUT = HERE / "contents_cumulative_percentile_size.csv"
OUTPUT = HERE / "contents_cumulative_percentile_size.png"

COLOR = "#1d5fa8"
UNITS = ("B", "KB", "MB", "GB", "TB", "PB", "EB")
LABELED = (10, 30, 50, 70, 90, 99, 99.9, 99.99)
ANNOTATED = {50: (-10, 12), 90: (-10, 12), 99: (-10, 12),
             99.9: (-10, -14), 99.99: (-10, -14)}


def human_bytes(value: float) -> str:
    exponent = min(int(math.log10(value) // 3), len(UNITS) - 1)
    return f"{value / 1000 ** exponent:.3g} {UNITS[exponent]}"


def position(p: float) -> float:
    """log-odds position; 100 % is at +inf, hence the total uses a line."""
    return math.log10(p / (100 - p))


points = []
total = 0
with INPUT.open(newline="") as fobj:
    for row in csv.DictReader(fobj):
        label = row["percentile"]
        if label == "p01":  # unclear sample, drop it
            continue
        value = int(row["total_cumulative_space"])
        if label == "total":
            total = value
        else:
            digits = label[1:]
            points.append((int(digits) / 10 ** max(len(digits) - 2, 0), value))
points.sort()

xs = [position(p) for p, _ in points]
ys = [v for _, v in points]
ymin = 10 ** math.floor(math.log10(min(ys)))
ymax = 10 ** math.ceil(math.log10(total))

fig, ax = plt.subplots(figsize=(10.5, 6.4))
ax.plot(xs, ys, color=COLOR, lw=1.9, marker="o", ms=5,
        mfc=COLOR, mec="white", mew=0.8, zorder=3)
ax.fill_between(xs, ys, ymin, color=COLOR, alpha=0.07, lw=0, zorder=1)

ax.set_yscale("log")
ax.set_ylim(ymin, ymax)
ax.set_xlim(min(xs) - 0.3, max(xs) + 0.3)

ax.set_xticks([position(p) for p in LABELED], [f"{p:g}%" for p in LABELED])
ax.tick_params(axis="x", labelsize=9)
ax.set_yticks([10.0 ** e for e in range(
    math.floor(math.log10(ymin)), math.ceil(math.log10(ymax)) + 1)])
ax.set_yticklabels([human_bytes(t) for t in ax.get_yticks()])

ax.grid(True, which="major", alpha=0.28)
ax.grid(True, which="minor", axis="y", alpha=0.10)
ax.set_axisbelow(True)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)

for p, value in points:
    offset = ANNOTATED.get(p)
    if offset is None:
        continue
    ax.annotate(human_bytes(value), (position(p), value),
                textcoords="offset points", xytext=offset, ha="right",
                va="bottom" if offset[1] > 0 else "top",
                fontsize=8.5, fontweight="bold", color="#2a2a2a",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.75),
                zorder=4)

ax.axhline(total, color="#777", ls="--", lw=1, zorder=2)
ax.text(xs[0], total, f" total {human_bytes(total)}", va="bottom", fontsize=8.5, color="#666")

ax.set_xlabel("Percentile of content's lengths", fontsize=10)
ax.set_ylabel("Cumulated lengths", fontsize=10)
ax.set_title("Cumulative contents' size by percentile - from the 2026-11-12 exported graph",
             loc="left", fontsize=14, fontweight="bold", pad=10)

fig.tight_layout()
fig.savefig(OUTPUT, dpi=200)
print(f"wrote {OUTPUT}")
