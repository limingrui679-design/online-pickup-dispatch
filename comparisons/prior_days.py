"""Choose a routing rule from the same city's earlier archived episodes."""

import argparse
import csv
import io
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "promise-guard"
ORDER = ("due", "service_guard", "distance_choice", "rolling")


def choose(history):
    if len(history) < 7:
        return "due"
    late = {p: sum(day[p][0] for day in history) for p in ORDER}
    eligible = [p for p in ORDER if late[p] <= late["due"]]
    return min(eligible, key=lambda p: sum(day[p][1] for day in history))


def replay(rows):
    city_days = defaultdict(dict)
    for r in rows:
        key = r["city"], int(r["speed"]), r["episode"], r["panel"]
        if r["policy"] in city_days[key]:
            raise ValueError("duplicate route")
        city_days[key][r["policy"]] = (int(r["late_jobs"]), int(r["metres"]))
    if len({key[:3] for key in city_days}) != len(city_days):
        raise ValueError("evaluation date also appears in the reference panel")
    history = defaultdict(list)
    out = []
    for (city, speed, episode, panel), routes in sorted(city_days.items()):
        previous = history[city, speed]
        if previous and previous[-1][0] >= episode:
            raise ValueError("overlapping city-day")
        if set(routes) != set(ORDER):
            raise ValueError("incomplete policy panel")
        if panel == "original":
            previous.append((episode, routes))
            continue
        if panel != "additional":
            raise ValueError("unknown panel")
        picked = choose([day for _, day in previous])
        out.append(
            {
                "city": city,
                "speed": speed,
                "episode": episode,
                "prior_days": len(previous),
                "selected": picked,
                "late": routes[picked][0],
                "metres": routes[picked][1],
                "edf_late": routes["due"][0],
                "edf_metres": routes["due"][1],
                "guard_late": routes["service_guard"][0],
                "guard_metres": routes["service_guard"][1],
            }
        )
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    with (ROOT / "by-day.csv").open() as stream:
        rows = replay(csv.DictReader(stream))
    if len(rows) != 180 * 3:
        raise ValueError("evaluation count changed")
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    target = ROOT / "prior-city-rule.csv"
    if args.write:
        target.write_text(buf.getvalue())
    elif target.read_text() != buf.getvalue():
        raise ValueError("pre-dispatch selection changed")


if __name__ == "__main__":
    main()
