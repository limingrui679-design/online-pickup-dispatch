"""Translate checked study outputs into public comparison views."""

import json
import math
import sys
from pathlib import Path


def row(name, val, note, ci=None):
    return [name, val, *(ci or [None, None]), note]


def chart(
    label,
    axis,
    unit,
    note,
    question,
    read,
    rows,
    goal=0,
    step=0.1,
    precision=2,
    lower=False,
):
    assert rows and len({r[0] for r in rows}) == len(rows)
    assert all(math.isfinite(r[1]) and (r[2] is None or r[3] >= r[2]) for r in rows)
    return dict(
        id=label.lower().replace(" ", "-"),
        label=label,
        axis=axis,
        unit=unit,
        note=note,
        question=question,
        read=read,
        rows=rows,
        goal=goal,
        step=step,
        precision=precision,
        direction="le" if lower else "ge",
    )


def story(tag, title, lead, source, method, scope, views):
    return dict(
        tag=tag,
        title=title,
        lead=lead,
        source=source,
        method=method,
        scope=scope,
        views=views,
    )


def build(x):
    t = x["total"]
    assert (
        t["budget"] == 285 and t["late"] == 46 and t["late_on_zero_budget_days"] == 24
    )
    city = {
        "cq": "Chongqing",
        "hz": "Hangzhou",
        "jl": "Jilin",
        "sh": "Shanghai",
        "yt": "Yantai",
    }
    rows = [(city[k], z) for k, z in x["by_city"].items()]
    prob = x["uniform_probability_at_least_guard_hits"]
    return story(
        "Five cities · 4,320 pickup records",
        "What if the alerts go to the wrong days?",
        "The route simulation flagged 285 pickups and caught 10 of 46 actual late completions. On 134 city-days it raised no alerts at all. That left 24 misses beyond the reach of any ranking within those days.",
        "LaDe-P · 180 held-out city-days · 24 orders per city-day",
        "Each method gets the same number of flags in each city-day. The risk score uses earlier records from other cities with a gap of at least seven days. The random reference uses exact sampling without replacement in every block.",
        "These are retrospective checks against recorded completion times. The simulation does not use the original dispatch choices. With so few late orders, prospective use would require a larger evaluation.",
        [
            chart(
                "Equal slots",
                "Late orders inside 285 alerts",
                "late orders found",
                "The random row is an expectation. All other rows are observed counts.",
                "Can the ranking beat chance?",
                f"At these quotas, random selection has a {prob * 100:.1f}% chance of catching ten or more. The guard caught just one more than the shortest-window rule. There is little evidence to rely on the ranking.",
                [
                    row(k, t[m], note)
                    for k, m, note in [
                        ("Route guard", "guard", "18 km/h route simulation"),
                        ("Short window", "window", "Rank shortest windows first"),
                        ("Risk score", "risk", "Earlier dates, other cities"),
                        ("Random mean", "uniform_mean", "Exact expectation"),
                    ]
                ],
                10,
                1,
                2,
            ),
            chart(
                "Missed days",
                "Late orders on days without any flags",
                "missed late orders",
                "Each count is a lower bound on the misses under the original daily quotas.",
                "Where should the next slot go?",
                "Inspect cities where no ranking within a day could have caught these cases. Select any new allocation before looking at the outcomes.",
                [
                    row(
                        name,
                        v["late_on_zero_budget_days"],
                        f"{v['zero_budget_days']} city-days without flags · {v['late']} late orders in all",
                    )
                    for name, v in rows
                ],
                0,
                1,
                0,
                True,
            ),
            chart(
                "Two per day",
                "Late orders inside 360 alerts",
                "late orders found",
                "Each of 180 city-days receives two slots. The total budget changes here.",
                "Does a floor help on its own?",
                "A uniform floor restores coverage on quiet days but takes slots away from busy ones. Compare within this budget. A comparison across budgets would mix two changes.",
                [
                    row(k, t[m], "360 slots")
                    for k, m in [
                        ("Short window", "window_fixed"),
                        ("Risk score", "risk_fixed"),
                        ("Seeded draw", "shuffle_fixed"),
                    ]
                ],
                8,
                1,
                0,
            ),
            chart(
                "By city",
                "Route guard precision by city",
                "hits per 100 flags",
                "The number of confirmed late pickups divided by all flags in the city.",
                "How much depends on Chongqing?",
                "Seven of ten hits come from one city. The number of observed events is too small to treat these city-level rates as stable forecasts.",
                [
                    row(
                        name,
                        100 * v["guard"] / v["budget"],
                        f"{v['guard']} matches / {v['budget']} flags",
                    )
                    for name, v in rows
                    if v["budget"]
                ],
                5,
                0.5,
            ),
        ],
    )


HERE = Path(__file__).resolve().parent
MODEL = {
    "name": "Pickup Dispatch",
    "key": "pickup",
    "ink": "#075b53",
    "pale": "#e3f2ee",
    "bg": "#153732",
    "accent": "#aff1ce",
    "headline": "Which delays are out of reach?",
    "context": "5 cities  /  46 late orders",
    "cap": "What happened to 46 late pickups?",
    "nav": "Missed pickups",
    "repo": "https://github.com/limingrui679-design/online-pickup-dispatch/tree/main/product/validation",
}


def payload():
    base = json.loads((HERE / "results.json").read_text())
    return dict(**MODEL, **build(base))


if __name__ == "__main__":
    data = payload()
    out = HERE / "evidence.json"
    if "--check" in sys.argv:
        if data != json.loads(out.read_text()):
            raise SystemExit("Public view differs from the study")
    else:
        out.write_text(
            json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        )
    print(data["key"], len(data["views"]), "comparisons")
