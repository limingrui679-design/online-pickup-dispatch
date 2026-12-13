# Equal reviews across the whole arrival stream

The original comparison sampled the first 24 requests in each daytime hour. This extension includes **all 2,212,845 recorded September–October arrivals** across five LaDe-P cities. It compares three live policies using the same 20 reviews per city per day, exactly 6,100 each. Earliest deadline caught 209 late pickups, the risk model 204 and oldest first 87. The model's median acceptance-to-review wait was 20 minutes, seven minutes shorter than earliest deadline.

| City | Oldest first hits | Earliest due hits | Risk hits | Risk false alerts | Risk wait, median / p95 minutes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Chongqing | 23 | 37 | 48 | 1,172 | 19 / 29 |
| Hangzhou | 26 | 48 | 40 | 1,180 | 23 / 30 |
| Jilin | 1 | 2 | 1 | 1,219 | 26 / 30 |
| Shanghai | 28 | 112 | 81 | 1,139 | 19 / 30 |
| Yantai | 9 | 10 | 34 | 1,186 | 10 / 30 |

The risk model gained 24 hits in Yantai but lost 31 in Shanghai against earliest deadline. Its 5,896 false alerts imply just 3.34% precision. [Full results](results.json) give each comparator's false alerts, wait distribution and daily hits, including a second replay that keeps reviewing throughout the day.

## Online commitment and accounting

* Start a fresh intake queue every 30 minutes, midnight to midnight. At its close, use one review on a request from that interval still waiting and strictly before its deadline. Requests leave triage after that decision. Completed orders and passed deadlines can be identified from information available at the close, assuming immediate status updates.
* Under the primary rule, spend a slot on each of the first 20 nonempty eligible queues and then stop for that city-day. Every day supplied at least 20 such queues. Each rule used the identical timestamps, and no cap limits the number of arrivals considered. This schedule can spend its budget early. The second replay uses every eligible window, including late arrivals, for **7,801 reviews per rule**.
* Of all arrivals, 118,009 had already completed and another 56 had reached their deadline before review, leaving 2,094,780 live candidates across all windows. A late pickup means actual pickup after its requested deadline. There were 40,923 late pickups, including 40,846 among live candidates. The measured wait is the simulated time from acceptance to the review slot. It does not measure courier delay or the time an analyst needs.
* Rank only live requests by age, deadline or frozen risk. Break ties by earlier acceptance, then the fixed order identifier. The checker replays a truncated prefix and verifies identical decisions, exact slot counts and chosen scores. A separate hindsight bound uses the actual outcomes to pick one late order wherever possible, yielding 3,954 hits at the primary cap. This bound cannot be deployed.

## Training and sensitivity

Use July 1–August 24 (1,812,874 arrivals) for fitting, with seven intervening days before evaluation. Of those, 1,717,790 open requests with labels available before September enter the risk model. Estimate each city's late fraction and shrink rates successively by remaining-time band, waiting-time band and four-hour clock interval using 100, 50 and 50 prior observations. The thresholds are explicit in the script. The source supplies month and day, and the code uses a neutral leap year.

At the primary cap, the risk-minus-deadline difference was −5 hits, with a 95% paired resampling range of −30 to +21. With all windows open, the ranking reversed to 284 against 275, with a range of −19 to +40. Each of 10,000 paired draws joins nine circular seven-day blocks and retains the first 61 dates, keeping all five cities together. These ranges condition on the trained scores. Neither establishes a dependable winner. An identified late request is not evidence of a delay prevented.

## Reproduce

From `product/validation/extension` in [online-pickup-dispatch](https://github.com/limingrui679-design/online-pickup-dispatch), run with Python 3.10+ (tested with NumPy 2.1.3 and PyArrow 19.0.0).

```sh
python3 -B experiment.py --root ../../.. --cache /path/to/lade-cache --check
```

The cache is optional. The checker uses the repository's downloader and curl for missing files, verifies all five raw SHA-256 digests against the pinned [manifest](../../../data/sources.json), refits the model and compares the complete JSON. Omit `--check` to regenerate the output. Only aggregate results are published.

[Cainiao AI's LaDe-P archive](https://huggingface.co/datasets/Cainiao-AI/LaDe-P/tree/f1ddd8dd163028dd5a8ab7d7c83b198ebd2f2167) supplies research data under its [Apache 2.0 terms](../../../data/LICENSE-Apache-2.0.txt). See the [source notice](../../../data/NOTICE.md) and [LaDe paper](https://arxiv.org/abs/2306.10675). Only acceptance, pickup, requested deadline and a local tie-break identifier are used.
