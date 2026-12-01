"""Draw paired city outcomes and the value of notice under both sampling designs."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def draw(mapped, out):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.1), layout="constrained")
    codes = ("cq", "hz", "jl", "sh", "yt")
    labels = ("Chongqing", "Hangzhou", "Jilin", "Shanghai*", "Yantai")
    ax = axes[0]
    for p, mark, color, label in (
        ("due", "o", "#2e496e", "Earliest deadline"),
        ("rolling", "s", "#ac512c", "Rolling insertion"),
    ):
        a = [mapped[g, 18, 24, p]["on_time_pct"] for g in codes]
        ax.scatter(a, range(5), marker=mark, s=45, color=color, label=label, zorder=3)
    for i, g in enumerate(codes):
        ax.plot(
            [mapped[g, 18, 24, p]["on_time_pct"] for p in ("due", "rolling")],
            [i, i],
            color="#a3a6a8",
            lw=2,
            zorder=1,
        )
    ax.set_yticks(range(5), labels)
    ax.invert_yaxis()
    ax.set_xlabel("Pickups completed by the deadline (%)")
    ax.set_title("Simulated service by city at 18 km/h", loc="left", fontsize=12)
    ax.legend(
        frameon=False, fontsize=8, loc="lower left", bbox_to_anchor=(0, 1.1), ncol=2
    )
    ax = axes[1]
    xs = [12, 18, 24]
    for p, mark, color, label in (
        ("exact_visible", "o", "#2e496e", "Acceptance-time information"),
        ("hindsight", "s", "#168378", "Complete information"),
    ):
        ys = [mapped["all", s, 7, p]["score_min_per_episode"] for s in xs]
        ax.plot(xs, ys, marker=mark, color=color, label=label, lw=2)
    ax.scatter(
        [18],
        [mapped["all", 18, 7, "notice_10m"]["score_min_per_episode"]],
        marker="x",
        s=80,
        color="#ac512c",
        label="Ten-minute notice",
        zorder=5,
    )
    ax.set_xticks(xs)
    ax.set_xlabel("Assumed travel speed (km/h)")
    ax.set_ylabel("Weighted score (minutes per block)")
    ax.set_title("Exact seven-order comparison", loc="left", fontsize=12)
    ax.legend(frameon=False, fontsize=8)
    for a in axes:
        a.spines[["top", "right"]].set_visible(False)
        a.grid(axis="x", alpha=0.15)
    fig.text(
        0.005,
        -0.055,
        "* Shanghai was held out. Each city contributes 36 sampled operating days.",
        fontsize=8,
    )
    fig.savefig(out / "dispatch.png", dpi=160, bbox_inches="tight")
    plt.close(fig)
