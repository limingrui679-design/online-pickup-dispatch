"""Retrieve the publisher's exact five city files and verify their LFS SHA-256 IDs."""

import argparse
import concurrent.futures
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "data/sources.json").read_text())


def verified(path, size, expected):
    if not path.is_file() or path.stat().st_size != size:
        return False
    with path.open("rb") as f:
        h = hashlib.sha256()
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest() == expected


def fetch(code, directory):
    full, filename, size, sha = MANIFEST["files"][code]
    output = directory / f"{code}.parquet"
    if not verified(output, size, sha):
        url = f"https://huggingface.co/datasets/{MANIFEST['repository']}/resolve/{MANIFEST['revision']}/data/{filename}?download=true"
        tmp = output.with_suffix(".part")
        for i in range(3):
            subprocess.run(
                [
                    "curl",
                    "--fail",
                    "--location",
                    "--silent",
                    "--show-error",
                    "--connect-timeout",
                    "20",
                    "--max-time",
                    "360",
                    "--retry",
                    "2",
                    "--output",
                    str(tmp),
                    url + f"&source_round={i}",
                ],
                check=False,
            )
            if verified(tmp, size, sha):
                tmp.replace(output)
                break
        else:
            raise OSError(
                f"Incomplete or unverified source for {full}. See data/sources.json."
            )
    print(f"{full}: {size:,} bytes verified", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache", type=Path, default=ROOT / ".cache/raw")
    p.add_argument(
        "--cities",
        nargs="+",
        choices=sorted(MANIFEST["files"]),
        default=sorted(MANIFEST["files"]),
    )
    a = p.parse_args()
    a.cache.mkdir(parents=True, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda code: fetch(code, a.cache), a.cities))
