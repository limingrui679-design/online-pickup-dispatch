"""Show distance and punctuality for the four rules on the additional panel."""

import csv
from pathlib import Path
import matplotlib.pyplot as plt

root = Path(__file__).parent
with (root / "promise-guard/summary.csv").open() as f:
    records = {
        r["policy"]: r
        for r in csv.DictReader(f)
        if r["panel"] == "additional" and r["speed"] == "18" and r["area"] == "all"
    }
order = ["due", "rolling", "distance_choice", "service_guard"]
names = ["Deadline first", "Rolling insertion", "Distance only", "Service guard"]
fig, axes = plt.subplots(1, 2, figsize=(8.2, 3.3), sharey=True, layout="constrained")
fig.set_facecolor("#f4f5f8")
for ax, field, label, limits in zip(
    axes,
    ["km_per_job", "on_time_pct"],
    ["km per pickup", "On-time pickups (%)"],
    [(1.28, 1.75), (92.4, 94.1)],
):
    ax.set_facecolor("#f4f5f8")
    values = [float(records[k][field]) for k in order]
    for i, v in enumerate(values):
        ax.hlines(i, limits[0], v, color="#afbdcc", lw=1.5)
        ax.plot(v, i, "o", color="#245389" if i == 3 else "#617485", ms=8)
        ax.annotate(
            f"{v:.2f}",
            (v, i),
            xytext=(0, 8),
            textcoords="offset points",
            ha="center",
            fontsize=9,
        )
    ax.set(xlim=limits, xlabel=label)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
axes[0].set_yticks(range(4), names)
axes[0].set_ylim(3.55, -0.60)
fig.suptitle(
    "Four dispatch rules on the same 4,320 pickups", ha="left", x=0.02, weight="bold"
)
fig.savefig(root / "promise-guard/comparison.png", dpi=170)
