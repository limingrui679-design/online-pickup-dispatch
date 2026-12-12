# When should a dispatcher spend the next alert?

With 20 reviews available per city-day, a score-based policy reserving two for each hour caught **95 of 781 late pickups**. Pooling reviews across hours caught 89. The first-two baseline caught 63. Counting correctly flagged orders cannot establish how many delays a dispatcher would prevent.

| Policy | Alerts used | Late pickups flagged | Precision |
| --- | ---: | ---: | ---: |
| First two arrivals each hour | 6,033 | 63 | 1.04% |
| Two per hour, learned risk | 6,018 | 95 | 1.58% |
| Daily pool, closest deadline bands | 6,038 | 61 | 1.01% |
| Daily pool, learned risk | 6,050 | 89 | 1.47% |
| Full daily roster, learned risk | 6,100 | 89 | 1.46% |

The first four policies make irrevocable choices as requests arrive. Only the last can inspect all arrivals before ranking. It maximizes the **estimated** score for available reviews. Its realized hits can fall below another rule's.

## Chronology and information

Rebuild the cohort directly from five [LaDe-P city files](https://huggingface.co/datasets/Cainiao-AI/LaDe-P/tree/f1ddd8dd163028dd5a8ab7d7c83b198ebd2f2167). For each city and hour from 08:00 through 17:59, take the first 24 accepted orders whose deadline is still ahead. Resolve ties by order ID, then discard IDs. Short hours stay short. This city-wide review task differs from routing one regional batch. Its totals cannot be compared directly with the earlier 4,320-order replay. The panels can overlap.

* Fit on 62,518 requests from July 1–August 24. Exclude later training outcomes unavailable by September 1. Freeze the policies across **all 61 calendar days** of September and October, covering 69,719 arrivals and 305 city-days. No test outcome enters training or any decision rule. The source gives month and day without a year.
* A late order has a recorded pickup after its deadline. The extraction separately encodes missing or inconsistent labels. The checked projection contains none. Its compact sequences use a–l for on-time and A–L for late. Letters represent increasing time-to-deadline bands with upper bounds of 15, 30, 45, 60, 90, 120, 150, 180, 240, 360 and 480 minutes, then longer. The urgency score is the reciprocal of the one-based band number.
* Estimate a city risk rate, then shrink each slack band's rate toward it with weight 100. Shrink hour-by-band rates toward their band with weight 50. These are fixed smoothing assumptions.
* Work backward over 24 possible arrivals per hour or 240 per day. At each position the marginal value of another slot is the difference between continuation values with and without that slot. Accept if the current score reaches that value. The recursion averages positive excess scores over historical position frequencies, assigning zero benefit to missing arrivals. It uses an approximate independent-position model. Actual evaluations replay the original order and cannot revoke alerts.

## Stress tests

The hourly policy led the pooled risk policy at all three caps (50–45 at 10, 95–89 at 20, 134–125 at 30). On the **223 city-days where every policy used all 20 slots**, the comparison was 78–73 with 4,460 alerts each. This matched-use subset is selected after replay. The primary comparison retains unused capacity.

For the 20-slot test, repeat 10,000 paired resamples of seven consecutive calendar days, wrapping at the end and keeping all five cities together. The middle 95% range is −19 to +7 hits for pooling relative to hourly risk and +4 to +64 for hourly risk relative to first arrivals. These descriptive ranges condition on a fixed training set. Hangzhou alone contributed seven extra hourly hits. Refitting both score and arrival probabilities entirely outside each test city yielded 98 hourly and 93 pooled hits under the same cap. [Detailed outputs](results.json) include use, precision, recall, city, month, daily paired differences and a uniform city-day reference at each policy's actual count.

## Reproduce

Use Python 3.10+ and NumPy 1.22+. Run from this directory in [online-pickup-dispatch](https://github.com/limingrui679-design/online-pickup-dispatch).

```sh
python3 -B experiment.py --root /path/to/online-pickup-dispatch --check
```

The checker pins the source manifest and derived CSV, verifies online choices on truncated prefixes, checks each budget and score bound, then recomputes the entire report. For an independent rebuild of the compact projection, also install pandas and PyArrow and run

```sh
python3 -B /path/to/online-pickup-dispatch/tools/download.py --cache /path/to/lade-cache
python3 -B prepare.py --root /path/to/online-pickup-dispatch --cache /path/to/lade-cache --check
```

The source loader checks the SHA-256 of all five publisher files. Omit `--check` to regenerate outputs. [Cainiao AI's LaDe-P](https://huggingface.co/datasets/Cainiao-AI/LaDe-P) provides the source data for research under its [Apache 2.0 terms](../../../data/LICENSE-Apache-2.0.txt). See the [source notice](../../../data/NOTICE.md) and [LaDe paper](https://arxiv.org/abs/2306.10675). This adaptation retains order within each city, day and hour plus coarsened slack bands and completion labels. It omits precise timestamps, locations, order IDs and courier identifiers.
