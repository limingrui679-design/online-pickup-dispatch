"""Project LaDe-P to a compact sequence of slack categories and delayed labels."""
import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
PIN = "1f9f9c84d1185ab906cf5152045d8a5734d1e5364e58d472b0fbf1b0a13e1723"
COLUMNS = ["order_id", "accept_time", "time_window_end", "pickup_time"]
CODES = "abcdefghijklABCDEFGHIJKL0123456789XY"
BANDS = [15, 30, 45, 60, 90, 120, 150, 180, 240, 360, 480]


def sec(text):
    return datetime.strptime("2000-" + text, "%Y-%m-%d %H:%M:%S")


def city_rows(code, source):
    df = pq.read_table(source, columns=COLUMNS).to_pandas()
    assert df.order_id.is_unique and df.order_id.notna().all()
    part = df.loc[(df.accept_time >= "07-01") & (df.accept_time < "11-01")
                  & ((df.accept_time < "08-25") | (df.accept_time >= "09-01"))
                  & (df.time_window_end > df.accept_time)].copy()
    part["bucket"] = part.accept_time.str.slice(0, 8)
    part = part[part.bucket.str.slice(6).between("08", "17")]
    # The first 24 accepted requests for each city/hour, with fixed tie ordering.
    # Neither the selection nor the sequence depends on their pickup times.
    selected = part.sort_values(["accept_time", "order_id"]).groupby("bucket").head(24)
    for bucket, group in selected.groupby("bucket"):
        tokens = []
        for row in group.itertuples(index=False):
            accepted, due = sec(row.accept_time), sec(row.time_window_end)
            slack = int((due - accepted).total_seconds())
            assert slack > 0
            band = int(np.searchsorted(BANDS, slack / 60, side="left"))
            try:
                observed = sec(row.pickup_time)
            except (ValueError, TypeError):
                observed = None
            if observed is None or observed < accepted:
                label = 2
            elif accepted.month < 9 and observed >= datetime(2000, 9, 1):
                label = 2
            else:
                label = int(observed > due)
            tokens.append(CODES[band + 12 * label])
        yield f"{code},{bucket[:5]},{bucket[-2:]},{''.join(tokens)}"


def build(root, cache):
    sys.path.insert(0, str(root.resolve()))
    from tools.download import verified

    pins = (root / "data/sources.json").read_bytes()
    assert hashlib.sha256(pins).hexdigest() == PIN
    rows = ["city,day,hour,sequence"]
    for code, (_, _, size, sha) in sorted(json.loads(pins)["files"].items()):
        file = cache / f"{code}.parquet"
        if not verified(file, size, sha):
            raise ValueError(f"Unverified source for {code}")
        rows.extend(city_rows(code, file))
        print(code, len(rows) - 1, flush=True)
    return ("\n".join(rows) + "\n").encode()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, required=True)
    cli.add_argument("--cache", type=Path, required=True)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    data = build(args.root, args.cache)
    out = HERE / "arrival_bands.csv"
    if args.check:
        if out.read_bytes() != data:
            raise SystemExit("Derived releases differ")
    else:
        out.write_bytes(data)
    print(hashlib.sha256(data).hexdigest())
