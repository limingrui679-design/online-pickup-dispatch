<h1 align="center">Online Pickup Dispatch</h1>

<p align="center"><a href="https://limingrui679-design.github.io/online-pickup-dispatch/"><strong>Open the results explorer</strong></a> · <a href="comparisons/README.md">Reference comparison</a> · <a href=".github/workflows/verify.yml">Verification</a></p>

Set a speed and a dispatch rule to replay both couriers, inspect individual deadlines and compare all four routes.

![Distance and on-time service for four dispatch rules on 4,320 additional pickups in five cities.](comparisons/promise-guard/comparison.png)

A pickup dispatcher has promised time windows, two couriers and a stream of newly accepted jobs. This project compares immediate assignment with rolling route planning and solves small instances exactly to measure what earlier notice buys. Five real city archives supply acceptance times, windows and stop locations. A release-time simulator supplies the alternative routes.

**On 4,320 accepted pickups, rolling insertion shortened modelled travel from 1.73 to 1.45 km per job while on-time service moved from 92.6% to 91.9%.** The Shanghai holdout also favoured earliest-deadline dispatch on the weighted score, although its uncertainty interval crosses zero. Those results distinguish a distance-saving rule from the choice a dispatcher would make when deadlines carry more weight. [Five-city decision memo](results/REPORT.md) · [Source records and sampling](data/NOTICE.md) · [Registered experiment](PROTOCOL.md)

**Can a courier take a shorter route and still honour existing promises?** A dispatch rule checks each visible order before changing the route. On 4,320 additional pickups in five cities at 18 km/h, it cut modelled distance from 1.681 to 1.332 km per pickup versus earliest-deadline dispatch. On-time service was 93.40% versus 93.73%. Against unconditional rolling insertion, it shortened trips and raised punctuality by 0.69 percentage points. The comparison includes a distance-only variant, paired uncertainty intervals and a city-day where the guard saved 23 km but eight more pickups finished late. [Decisions, trade-offs and reproduction](comparisons/PROMISE_GUARD.md)

![Simulated deadline performance by city and exact scheduling scores by travel speed](results/dispatch.png)

A second CP-SAT check starts from each courier’s last committed leg. Ten snapshots cover five cities on the archived rolling replay at 18 km/h. For each city, take the earliest eligible episode and departure within each full-bag stratum, with unequal courier states and four to seven visible jobs. Five snapshots have a courier at capacity. Independently priced route columns include separate starting locations and availability, the required depot return, and unloading. All ten native objectives match the certified optima. [Exact re-planning with committed couriers](comparisons/rolling-oracle.csv)

## How much search does an exact route need?

The exact two-vehicle dispatcher groups partial routes by completed jobs, last stop and bag load. It prunes a prefix when another can complete every remaining suffix at least as cheaply and preserve the deterministic tie-break. This keeps the earliest arrival, cost and route order needed for exact decisions with deadlines and depot returns.

For the first eight orders in the first archived episode of each of five LaDe cities, independent enumeration and the new solver returned identical objectives and ordered routes for both vehicles. Enumeration evaluated 109,600 transitions per city. The new solver evaluated 3,786–5,792, depending on the episode. These are candidate transitions on frozen instances. [City results](comparisons/search-budget.csv) · [Enumeration and solver replay](comparisons/search_budget.py)

## Use the dispatcher

Python 3.11 or newer runs the replay and audits using the standard library. List the available city-days, inspect a route, or compare it with a seven-job hindsight schedule.

```sh
python -m pickup_dispatch --list
python -m pickup_dispatch --episode cq-05-28 --policy rolling --speed 18 --jobs 24
python -m pickup_dispatch --episode cq-05-28 --policy hindsight --speed 18 --jobs 7
make verify
```

A visit records the courier, pickup, departure and completion times, bag load, distance, driving seconds, tardiness and weighted score. The separate change list identifies proposed assignments that moved before dispatch. Each courier must finish its committed leg before moving again.

## What the comparison measures

* **Online control.** Earliest deadline, nearest stop and rolling least-cost insertion use only accepted jobs. Another insertion controller holds previously proposed courier assignments fixed. The fleet, service times, bag capacity and depot are identical.
* **Value of notice.** Exact single-courier tours are combined over disjoint job sets. The seven-job benchmark compares exact rolling plans at zero and ten minutes of notice with the fully informed optimal schedule. An independent permutation-and-split enumerator verifies the optimum on small cases with different starting states.
* **Geographic replication.** The first 30 observed dates per city supply each area's starting-location proxy. The five city files yield 36 sampled later operating days each. Shanghai was designated as the geographic holdout. Uncertainty is paired by service day within each city.
* **Operational assumptions.** The standard replay enforces both ends of each window. A follow-up allows early service, which occurred in 1,179 of the 4,320 source records. A second follow-up spreads seven tasks across each block to examine ten-minute notice under different arrival patterns. [Primary operating points](results/operating_points.csv) · [Sensitivity comparisons](results/sensitivity.csv)

## Reproduce

```sh
python -m tools.reproduce --workers 3
```

This reproduces all 4,500 prespecified and 1,260 follow-up policy runs, compares each logged route, and recreates the published numeric tables. To rebuild the fixtures from the five original city files and redraw the figure, install the source and plotting packages first.

```sh
python -m pip install -r requirements-source.txt
python -m tools.reproduce --workers 3 --raw .cache/raw
python -m tools.report --plot
```

The implementation and experiments were developed with Codex assistance. [Engineering and research checks](REVIEW.md) · [LaDe study](https://arxiv.org/abs/2306.10675) · [Pinned publisher archive](https://huggingface.co/datasets/Cainiao-AI/LaDe-P/tree/f1ddd8dd163028dd5a8ab7d7c83b198ebd2f2167).
