# Can shorter pickup routes protect the orders already expected on time?

Five-city retrospective simulation on public LaDe pickup requests. All runs use two couriers, identical capacity and service assumptions, released orders only and immutable legs in progress. At each event, compare complete tentative routes from earliest-due-first dispatch (EDF) and rolling insertion, starting from the same courier states. Choose insertion only if it travels strictly fewer metres, retains every order EDF predicts will finish on time, and adds no total late seconds. Otherwise keep EDF. Dispatch only the first leg of each available courier and reconsider at the next event. The promise applies to the current visible requests and states.

We compare four policies: EDF, unconditional rolling insertion, the shorter-distance candidate with EDF winning ties, and the full service guard. The distance-only version isolates the contribution of the two service tests. Log candidates, visible orders and selections. Separately count selections where at least one free courier would take a different first leg.

## Data and fixed comparisons

Reserve the latest 36 eligible dates per city after excluding every city-date in the published 180-episode benchmark. Retain the same historical depot, eligibility, daily block choice and request representation. The additional 180 city-days are the primary panel. They are previously unused dates in the same public release. Report chronological overlap in the panel manifest. The previously published panel serves as a second comparison.

Primary speed is 18 km/h. Repeat both panels at 12 and 24 km/h. Report on-time share, km per pickup, seconds late per pickup and weighted dispatch cost per pickup for the pooled panel and each city, including Shanghai. Show paired city-day counts for higher, equal and lower on-time service. For each primary-panel contrast with the guard at 18 km/h, resample paired whole city-days within each city 2,000 times with replacement, seed 371. Report the empirical 2.5th and 97.5th percentile differences in on-time percentage points and km per pickup. These intervals describe the sampled replay days under the chosen simulator.

The decision rule, panel selection and comparisons were fixed before scoring the new policies. The record concerns modeled routes and completion times on historical orders.

## What happened on the additional dates?

At the primary speed of 18 km/h, each policy served the same 4,320 historical requests. The replay scores below use simulated two-courier routes.

| Dispatch rule | On time | km / pickup | Seconds late / pickup | Weighted cost / pickup |
| --- | ---: | ---: | ---: | ---: |
| Earliest due first | 93.73% | 1.681 | 386.90 | 1,997.20 |
| Rolling insertion | 92.71% | 1.399 | 391.81 | 1,978.70 |
| Shorter of the two plans | 93.33% | 1.325 | 375.38 | 1,886.98 |
| Shorter plan with service guard | 93.40% | 1.332 | 373.43 | 1,879.24 |

Compared with deadline-first dispatch, the guard saved **0.350 km per pickup** (paired 95% interval for the difference, −0.401 to −0.304 km). On-time service changed by **−0.32 percentage points** (−1.32 to +0.76). Twelve city-days gained on-time pickups, 154 tied and 14 lost some. The mean journey shortened by 20.8%. At the slower 12 km/h setting, the on-time change was +0.46 points; at 24 km/h it was −0.12 points.

Compared with unconditional rolling insertion, the guard gained 0.69 on-time points (+0.19 to +1.25) and saved 0.067 km per pickup (−0.090 to −0.045). Compared with the distance-only selector, adding the service checks changed on-time service by just +0.07 points (−0.28 to +0.44) and distance by +0.007 km (−0.004 to +0.019). Most of the measured distance gain came from comparing two candidate routes. The incremental service effect of the checks is uncertain on these dates.

The guard chose insertion at 4,779 of 6,232 visible-order decisions. At 1,621 of those events at least one free courier's next leg changed. A concrete counterexample is Chongqing on 23 September, the first date in city/episode order where the guard lost on-time pickups relative to EDF. Distance fell from 72.161 km to 48.721 km across the 24 pickups, while late pickups rose from three to eleven. New orders arrive after the first leg is committed; protecting currently visible orders does not guarantee the same final punctuality.

On the additional Shanghai dates, the guard cut distance from 1.408 to 1.169 km per pickup relative to EDF, with on-time service changing from 96.30% to 95.72%. On the original five-city panel, the same pair achieved 1.727 vs 1.379 km per pickup and 92.64% vs 92.66% on time. Across the two panels, all three speeds and four methods, the replay checked **4,320 routes**. A separate implementation reconstructed both candidate planners and their selected actions at **73,763 decisions**.

[Per-city and speed results](promise-guard/summary.csv) · [Paired intervals and day counts](promise-guard/paired.csv) · [Per-day outcomes](promise-guard/by-day.csv) · [Sample, source hashes and date overlap](guard-panel/README.md)

## Inspect and reproduce

```sh
python -m pickup_dispatch --panel additional --episode cq-09-23 --policy service_guard --trace
python -m comparisons.guard_reference
make verify-guard
```

The first command exposes the order set, two candidate routes, available couriers, selected plan and executed visits. The second independently reconstructs a fixed five-city sample. The last rebuilds all three results tables, verifies the two cohorts, matches the original published baseline scores and checks every new-policy decision against the independent implementation.

## Choosing a city rule before dispatch

Before each additional city-day, use only strictly earlier original-panel days from that city at the same speed. Among the four rules, retain those with no more cumulative late pickups than EDF on those earlier days. Choose the shortest cumulative distance among eligible rules, favouring EDF on ties. Fall back to EDF until seven earlier days are available. On the 180 additional city-days compare realized late pickups and metres against fixed EDF and fixed service guard at each speed. Date selection and the simulation stay fixed. This tests whether a historical punctuality constraint carries forward to new dates in the same city.

At 18 km/h, the historical selector used EDF on 93 days, distance-only routing on 72 and service guard on 15. The resulting routes travelled 6,571.4 km, compared with 7,263.2 km under EDF and 5,753.3 km under the fixed guard. Late pickups numbered 287, 271 and 285 respectively. Enforcing historical punctuality still left 16 more late pickups than fixed EDF on these evaluation dates. [Per-city daily decisions at three speeds](promise-guard/prior-city-rule.csv) · [Selection rule](prior_days.py)
