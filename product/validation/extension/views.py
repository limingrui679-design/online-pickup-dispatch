"""Generate the public comparison module directly from the verified results."""

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def build(data):
    core = {k: v for k, v in data.items() if k not in ("details", "rows")}
    d = data["details"]
    views = []

    def add(title, caption, rows=None, metric=None, unit=None, digits=None):
        active = rows if rows is not None else data["rows"]
        if len({r[0] for r in active}) != len(active) or len(active) < 2:
            raise ValueError(title)
        for r in active:
            if len(r) == 4 and not r[3][0] <= r[1] <= r[3][1]:
                raise ValueError(r)
        views.append(
            {
                "name": title,
                "note": caption,
                "rows": active,
                "metric": metric or data["metric"],
                "unit": data["unit"] if unit is None else unit,
                "digits": data["digits"] if digits is None else digits,
            }
        )

    tag, teaser, button = (
        "2.21 million orders",
        "At 6,100 checks each, the earliest deadline found five more late orders than the risk score.",
        "Compare queues",
    )
    add(
        "Risk hits by city",
        "The same hourly slots are available to all rules. Late means missed pickup deadline. A false alert uses a slot even when the order finishes on time.",
    )
    for summary, step in [("First 20", "first_20"), ("All windows", "all_windows")]:
        v = d[step]
        for field, label, title in [
            ("hits", "Hits", "Late orders identified"),
            ("median_minutes", "Wait", "Median minutes from arrival to review"),
        ]:
            lo, hi = v["risk_minus_deadline"]["paired_week_range"]
            vals = []
            for k, mode in [
                ("Oldest", "fifo"),
                ("Earliest due", "deadline"),
                ("Risk score", "risk"),
            ]:
                row = v[mode]
                vals.append(
                    [
                        k,
                        row[field],
                        f"{row['hits']} hits · {row['false_alerts']:,} false alerts · median wait {row['median_minutes']:g} min",
                    ]
                )
            add(
                summary + " · " + label,
                f"Each rule made {v['reviews']:,} reviews. The paired weekly resampling range for risk minus deadline hits is {lo:+} to {hi:+}.",
                vals,
                title,
            )
    for city, item in d["cities"].items():
        v = item["first_20"]
        add(
            city + " · first 20",
            f"{item['test']['accepted']:,} accepted orders. Compare the same {v['reviews']:,} checks against three different queue orders.",
            [
                [
                    k,
                    v[m]["hits"],
                    f"{v[m]['false_alerts']} false alerts · median {v[m]['median_minutes']:g} min",
                ]
                for k, m in [
                    ("Oldest", "fifo"),
                    ("Earliest due", "deadline"),
                    ("Risk score", "risk"),
                ]
            ],
            "Late orders identified",
        )
    core.update(
        {
            "key": "pickup",
            "tag": tag,
            "teaser": teaser,
            "action": button,
            "filter": "Measure",
            "code": "https://github.com/limingrui679-design/online-pickup-dispatch/tree/main/product/validation/extension",
            "views": views,
        }
    )
    return core


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument(
        "--public", type=Path, default=(HERE / "../../public").resolve()
    )
    a = parser.parse_args()
    src = HERE / "results.json"
    module = build(json.loads(src.read_text(encoding="utf-8")))
    text = (
        "// Generated from product/validation/extension/results.json by views.py.\nexport default "
        + json.dumps(module, ensure_ascii=False, indent=2, allow_nan=False)
        + ";\n"
    )
    js = a.public / "extension.js"
    raw = a.public / "extension.json"
    if a.check:
        if (
            js.read_text(encoding="utf-8") != text
            or raw.read_bytes() != src.read_bytes()
        ):
            raise SystemExit("The public views or the machine-readable results changed")
    else:
        js.write_text(text, encoding="utf-8")
        raw.write_bytes(src.read_bytes())
    print(
        len(module["views"]),
        "public views checked" if a.check else "public views generated",
    )


if __name__ == "__main__":
    main()
