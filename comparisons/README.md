# Reference comparison

Google OR-Tools CP-SAT solves an independent route-column set-partitioning model on the same release times, road-distance proxy, time windows and two-courier objective as the project’s hindsight solver.

[Measured comparison](results.csv) · [Implementation](benchmark.py)

A separate five-city experiment compares two online routes whenever new pickups become visible, protecting each order expected to finish on time under deadline-first dispatch. [Promise guard and fresh-date replay](PROMISE_GUARD.md)

## Result

All 45 exact objective comparisons agree: three city-days in each of five cities at 12, 18 and 24 km/h. The benchmark takes the first five observed tasks per episode. The existing seven-task comparisons and the larger online replay remain separate experiments.

The external model independently enumerates feasible courier routes, derives travel and tardiness costs in integer seconds, then asks CP-SAT to select the combination. It certifies the hindsight ceiling used to interpret the value of earlier information.

## Reproduce

OR-Tools must report OPTIMAL for every instance. This five-job comparison stays below the six-parcel capacity, so it isolates assignment and timing from depot unloading.

Install the reference environment with `python -m pip install -r comparisons/requirements.txt`. From the repository root, run `python -m comparisons.check`. The command recomputes every row of the public comparison.

[Upstream project](https://github.com/google/or-tools) · [Upstream source snapshot inspected](https://github.com/google/or-tools/tree/b11de38f08fe25dbf7ecbecdaea900872b375e04)

### How much search does an exact route need?

Rebuild the [published results](search-budget.csv) from the repository root.

```sh
python -m comparisons.search_budget
```

### Exact re-planning with committed couriers

A second CP-SAT check starts from each courier’s last committed leg. Ten snapshots cover five cities on the archived rolling replay at 18 km/h. For each city, take the earliest eligible episode and departure within each full-bag stratum, with unequal courier states and four to seven visible jobs. Five snapshots have a courier at capacity. Independently priced route columns include separate starting locations and availability, the required depot return, and unloading. All ten native objectives match the certified optima. [Measured table](rolling-oracle.csv) · [Reproduction code](rolling_oracle.py)
