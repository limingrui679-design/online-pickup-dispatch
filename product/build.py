"""Prepare a non-geographic, anonymous dispatch fixture from the frozen LaDe-P distance panel."""

import gzip
import hashlib
import json
import shutil
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE / "public"
ROOT = HERE / ".inputs" / "online-pickup-dispatch"
PIN = "b0d8379774d9afdcd28c9f24ad1832f1704c7d20"
EPISODES = ROOT / "comparisons/guard-panel/episodes.jsonl.gz"
HISTORICAL = ROOT / "showcase/field-times.json"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def project(m):
    # Classical multidimensional scaling. No latitude, longitude or bearing is used.
    center = np.eye(len(m)) - 1.0 / len(m)
    gram = -0.5 * center @ (m.astype(float) ** 2) @ center
    values, vectors = np.linalg.eigh(gram)
    xy = vectors[:, [-1, -2]] * np.sqrt(np.maximum(values[[-1, -2]], 0))
    xy -= xy[0].copy()
    for k in range(2):
        if xy[np.abs(xy[:, k]).argmax(), k] < 0:
            xy[:, k] *= -1
    xy = np.rint(xy / 5).astype(int) * 5
    errors = np.abs(np.linalg.norm(xy[:, None, :] - xy[None, :, :], axis=2) - m)
    return xy.tolist(), float(np.max(errors)), float(np.mean(errors))


def main():
    OUT.mkdir(exist_ok=True)
    raw = gzip.decompress(EPISODES.read_bytes())
    archive = {r["day"]: r for r in json.loads(HISTORICAL.read_text())}
    block = []
    errors = []
    for encoded in raw.splitlines():
        ep = json.loads(encoded)
        evidence = archive.pop(ep["id"])
        assert ep["id"] == ep["city"] + "-" + ep["day"]
        m = np.array(ep["metres"])
        assert (m.T == m).all() and not np.diag(m).any() and m.shape == (25, 25)
        points, maximum, mean = project(m)
        errors.append([maximum, mean])
        jobs = []
        for job, when, flags in zip(
            ep["jobs"], ep["observed_completion"], evidence["orders"], strict=True
        ):
            n, release, opens, due = job
            assert n == flags[0] and n == len(jobs) + 1 and flags[1] == (when > due)
            assert flags[2] == (
                evidence["cutoff"] is not None and due - release <= evidence["cutoff"]
            )
            jobs.append([release, opens, due, when, int(flags[3]) + 2 * int(flags[4])])
        assert len(jobs) == 24
        block.append(
            dict(
                id=ep["id"],
                start=ep["local_first_accept_second"],
                jobs=jobs,
                points=points,
                metres=m[np.triu_indices(25, k=1)].tolist(),
                cutoff=evidence["cutoff"],
                reference=evidence["reference"],
                couriers=ep["source_couriers"],
            )
        )
    assert not archive and Counter(e["id"][:2] for e in block) == {
        c: 36 for c in ["cq", "hz", "jl", "sh", "yt"]
    }
    data = OUT / "pickup-panel.json"
    data.write_text(json.dumps(block, separators=(",", ":"), allow_nan=False) + "\n")
    info = dict(
        source="Cainiao-AI LaDe-P, anonymous pickup research data",
        publisher="https://huggingface.co/datasets/Cainiao-AI/LaDe-P/tree/f1ddd8dd163028dd5a8ab7d7c83b198ebd2f2167",
        repository="https://github.com/limingrui679-design/online-pickup-dispatch/tree/" + PIN,
        study="https://arxiv.org/abs/2306.10675",
        license="Apache-2.0",
        publisher_files=json.loads((ROOT / "data/sources.json").read_text()),
        episodes=len(block),
        orders=sum(len(e["jobs"]) for e in block),
        fixture_uncompressed_sha256=digest(raw),
        field_flags_sha256=digest(HISTORICAL.read_bytes()),
        browser_fixture_sha256=digest(data.read_bytes()),
        projection_max_error_metres=round(np.max(errors, axis=0)[0], 4),
        projection_mean_error_metres=round(np.mean(errors, axis=0)[1], 4),
        transformations=[
            "36 additional city-days per city, 24 pickups per day. Local order numbers and relative times replace source identifiers.",
            "No customer, package, courier or region identifiers and no geographic coordinates. Each diagram uses an arbitrary local orientation derived from the published distance matrix via classical multidimensional scaling and rounded to 5 m.",
            "Historical-pair travel always uses exact integer matrix distances. New user-created stops use Euclidean distances in the diagram. Both represent travel proxies.",
            "Recorded pickup timestamps remain separate from the two-courier simulation. Flags compare the archived policies at 18 km/h with field completion times on the same orders.",
        ],
    )
    (OUT / "pickup-source.json").write_text(json.dumps(info, indent=2) + "\n")
    shutil.copyfile(ROOT / "data/LICENSE-Apache-2.0.txt", OUT / "pickup-data-license.txt")
    shutil.copyfile(ROOT / "LICENSE", OUT / "pickup-license.txt")
    (OUT / "pickup-notice.txt").write_text(
        (ROOT / "data/NOTICE.md").read_text()
        + "\nBrowser edition modifications\n\n"
        + "\n".join(info["transformations"])
        + "\n\nLaDe-P is distributed for research. See pickup-data-license.txt and pickup-source.json.\n"
    )
    print("Prepared", len(block), "days", info["orders"], "orders", data.stat().st_size, "bytes")
    print(
        "Projection discrepancy m (mean, max)",
        info["projection_mean_error_metres"],
        info["projection_max_error_metres"],
    )


if __name__ == "__main__":
    main()
