# Additional pickup dates

This release adds 180 city-days and 4,320 pickup requests from five cities. It provides previously unused dates for a retrospective comparison on the same LaDe-P release as the original benchmark.

## Where the records come from

The publisher’s five Parquet files contain 6,136,147 rows. The build checks each file’s byte count and SHA-256 against the [pinned source manifest](../../data/sources.json) and reconstructs the original 180 episodes from those files. The complete uncompressed reconstruction matches the original fixture byte for byte. [Publisher’s source revision](https://huggingface.co/datasets/Cainiao-AI/LaDe-P/tree/f1ddd8dd163028dd5a8ab7d7c83b198ebd2f2167) · [Authors and data terms](../../data/NOTICE.md) · [Data licence](../../data/LICENSE-Apache-2.0.txt)

## Which dates enter the comparison?

The [original preparation code](../../tools/prepare.py) determines eligible dates and the representative half-hour on each date. The first 30 observed dates in each city establish region-specific depot proxies. For later dates, the first 24 accepted jobs in each eligible daytime region/half-hour block must represent at least two couriers. When several blocks qualify on one date, the original deterministic hash rule picks one.

The [additional-date selector](../guard_panel.py) removes all previously sampled dates within each city, orders the remaining eligible dates by calendar date, and takes the latest 36. Its inputs are dates and original sample membership. Every city supplies 36 days. Among them, 17 city-days fall strictly after the last originally sampled date in their own city; the other 163 are different dates inside the original calendar span. The shared geography, depot calibration and study period matter when interpreting this retrospective check. Dates below use the publisher’s month-day representation.

| City | Eligible dates before exclusion | Original last date | New date range | New dates | After original last date |
| --- | ---: | --- | --- | ---: | ---: |
| Chongqing | 159 | 10-30 | 09-17 to 10-31 | 36 | 1 |
| Hangzhou | 160 | 10-30 | 09-15 to 10-31 | 36 | 1 |
| Jilin | 154 | 10-30 | 09-16 to 10-31 | 36 | 1 |
| Shanghai | 147 | 10-25 | 09-14 to 10-31 | 36 | 6 |
| Yantai | 159 | 10-23 | 09-19 to 10-31 | 36 | 8 |

The [manifest](manifest.json) lists every eligible and selected date, records the original and new fixture hashes, and reports overlap and task counts. The [episode file](episodes.jsonl.gz) uses the original replay schema. Job IDs are local to each block. Both releases omit original package and courier identifiers and coordinates.

## Reproduce

Run these commands from the repository root. The first line verifies the published fixture, dates, per-city counts and zero city-day overlap using Python’s standard library.

```sh
python -m comparisons.guard_panel
python -m pip install -r requirements-source.txt
python tools/download.py --cache .cache/raw
python -m comparisons.guard_panel --raw .cache/raw --out .cache/guard-panel
python -m comparisons.guard_panel --out .cache/guard-panel
```

For a raw-data rebuild, compare the new manifest with the published one; its panel SHA-256 identifies the uncompressed JSON lines across gzip implementations.

```sh
diff comparisons/guard-panel/manifest.json .cache/guard-panel/manifest.json
```
