# Can four other cities supply a new city's pickup alert score?

Give one city no training history at all. Use the other four cities' July–August records to estimate the risk of a late pickup. Repeat for every city, then replay September and October at 20 reviews per city-day. **Equal city weights flagged 237 historically late orders, against 209 for earliest deadline.** That advantage came from Shanghai and Yantai. The deadline rule caught more in Chongqing and Hangzhou.

| Target | Earliest deadline | Local fit | Pooled counts from four cities | Mean score of four city models |
| --- | ---: | ---: | ---: | ---: |
| Chongqing | 37 | 48 | 35 | 32 |
| Hangzhou | 48 | 40 | 42 | 45 |
| Jilin | 2 | 1 | 2 | 2 |
| Shanghai | 112 | 81 | 120 | 127 |
| Yantai | 10 | 34 | 34 | 31 |
| Hits in 6,100 reviews | 209 | 204 | 233 | 237 |

At 3.89% precision the equal-city model still generated 5,863 false alerts. Excluding Shanghai from scoring turns its +33 advantage over the local fit into −13. Excluding Yantai removes the pooled fit's entire +24 edge over earliest deadline. These exclusions keep the original donor fits. Historical outcomes measure detection only. Identifying a late order does not establish that anyone could prevent the delay.

## What moves across cities

The same [risk table](../../product/validation/extension/experiment.py) pools 546 cells across deadline slack, waiting time and clock bands. For each prediction the target is excluded from both the source rate and all lower levels. One rule pools source counts before smoothing. Another fits separately and gives each donor one quarter of the weight. The local fit uses its own history as a benchmark. No method learns from September–October outcomes.

Training uses July 1 through August 24 acceptances, with pickup recorded before September 1. In the 2,212,845 subsequent arrivals, only still-open, unexpired jobs enter the first half-hour close after acceptance. The first 20 nonempty closes each day get one review apiece. When scores tie, earlier acceptance wins, then the original order key. Recompute the entire ranking for each fit. Resampling 61 whole dates in common seven-day circular blocks gives a central 95% range of +2 to +53 for the equal-city gain over earliest deadline and −3 to +65 over the local fit. The 10,000 draws hold donors fixed. Five cities in a single dataset give limited evidence about future cities.

[Daily evidence and exclusions](results.json) · [Source revision](../../data/sources.json) · [Cainiao AI LaDe-P data and terms](../../data/NOTICE.md)

```sh
python -m comparisons.city_transfer.audit
python -m unittest tests.test_city_transfer
python -m pip install -r requirements-source.txt
python -m comparisons.city_transfer.prepare --cache .cache/city-transfer
```

The first two commands use the standard library. The last one reads or downloads all five original files, checks their digests and replays all four policies against the full eligible records. It checks the chosen hit indicators slot by slot against the compact representation. The transformed extract retains training counts, the deadline pick's label and the first eligible candidate per score cell in acceptance order. No package or worker IDs, coordinates or exact timestamps are included.
