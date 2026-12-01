"""Recompute every control and compare the result with the released data."""

import argparse
import csv
import gzip
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(*command):
    subprocess.run(command, cwd=ROOT, check=True)


def compare_csv(a, b):
    def load(path):
        with path.open() as f:
            return list(csv.reader(f))

    x, y = load(a), load(b)
    if len(x) != len(y) or x[0] != y[0]:
        raise ValueError(f"schema or sample changed: {a.name}")
    for i, (left, right) in enumerate(zip(x, y)):
        if len(left) != len(right):
            raise ValueError(f"row width {a.name}:{i}")
        for s, t in zip(left, right):
            if s == t:
                continue
            try:
                close = math.isclose(float(s), float(t), abs_tol=1e-9, rel_tol=1e-10)
            except ValueError:
                close = False
            if not close:
                raise ValueError(f"{a.name} row {i + 1}: {s!r} versus {t!r}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workers", type=int, default=3)
    p.add_argument(
        "--raw",
        type=Path,
        help="verify all five original Parquet files and reproduce the cohort too",
    )
    a = p.parse_args()
    with tempfile.TemporaryDirectory() as temporary:
        new = Path(temporary)
        if a.raw:
            run(sys.executable, "tools/download.py", "--cache", a.raw.resolve())
            run(
                sys.executable,
                "tools/prepare.py",
                "--raw",
                a.raw.resolve(),
                "--out",
                new / "data",
            )
            if gzip.decompress(
                (new / "data/episodes.jsonl.gz").read_bytes()
            ) != gzip.decompress((ROOT / "data/episodes.jsonl.gz").read_bytes()):
                raise ValueError("cohort from public records changed")
            if json.loads((new / "data/cohort.json").read_text()) != json.loads(
                (ROOT / "data/cohort.json").read_text()
            ):
                raise ValueError("cohort selection flow changed")
        for name in ("experiment", "sensitivity"):
            run(
                sys.executable,
                "-m",
                "tools." + name,
                "--workers",
                str(a.workers),
                "--out",
                new,
            )
        run(sys.executable, "-m", "tools.audit", new)
        run(sys.executable, "-m", "tools.report", new)
        for f in (
            "episode_scores.csv",
            "operating_points.csv",
            "paired.csv",
            "sensitivity.csv",
        ):
            compare_csv(new / f, ROOT / "results" / f)
        for f in ("routes.jsonl.gz", "sensitivity_routes.jsonl.gz"):
            if gzip.decompress((new / f).read_bytes()) != gzip.decompress(
                (ROOT / "results" / f).read_bytes()
            ):
                raise ValueError(f"route actions differ: {f}")
        if (new / "REPORT.md").read_text() != (ROOT / "results/REPORT.md").read_text():
            raise ValueError("decision memo differs")
    print(
        "Reproduced all primary and sensitivity scores, intervals, report and route histories."
    )


if __name__ == "__main__":
    main()
