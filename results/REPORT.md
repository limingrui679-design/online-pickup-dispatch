# Dispatch decision memo

The working scenario has two couriers, six places in each bag and 18 km/h travel. On 180 region half-hours (4,320 actual accepted requests), earliest-due and rolling insertion finished 92.6% and 91.9% of simulated services on time. They travelled 1.73 and 1.45 modelled km per pickup.

Changing from earliest-due to insertion reduced the prespecified score by 57.3 minutes of score per sampled block on average (paired city-day bootstrap 95% interval -40.9 to 179.5). A positive reduction favours insertion. It won 140 blocks, tied 0 and lost 40. Shanghai was reserved for geographic replication. Its corresponding change was -85.6 [-288.0, 25.3].

## Main service and travel trade-offs

| Policy | On-time pickups | km / pickup | Late min / pickup | Tentative owner changes / block | Score min / block |
|---|---:|---:|---:|---:|---:|
| due | 92.6% | 1.727 | 5.44 | 34.3 | 713.1 |
| nearest | 47.8% | 1.183 | 305.88 | 18.1 | 29835.2 |
| rolling | 91.9% | 1.451 | 5.01 | 16.9 | 655.8 |
| locked | 91.6% | 1.540 | 5.22 | 0.0 | 684.8 |

The locked policy keeps existing tentative courier assignments and can still reorder each route. Its comparison with rolling insertion measures the cost or benefit of permitting a pending pickup to change hands. Dispatched legs are irrevocable in all replays.

## Five-city comparison at the primary speed

| City | Sampled days | Due / rolling on time | Due / rolling km per pickup | Mean score reduction and paired 95% interval (min/block) |
|---|---:|---:|---:|---:|
| Chongqing | 36 | 88.4% / 89.4% | 1.684 / 1.410 | 284.7 [-1.0, 795.7] |
| Hangzhou | 36 | 92.0% / 89.2% | 2.338 / 1.921 | -22.8 [-163.0, 113.3] |
| Jilin | 36 | 99.7% / 98.6% | 1.214 / 0.993 | -10.1 [-66.8, 23.4] |
| Shanghai (holdout) | 36 | 92.8% / 91.0% | 1.447 / 1.234 | -85.6 [-288.0, 25.3] |
| Yantai | 36 | 90.3% / 91.4% | 1.952 / 1.696 | 120.3 [-51.7, 379.6] |

## Information available to the dispatcher

For matched seven-job prefixes at 18 km/h, giving the same rolling exact solver ten minutes of additional notice reduced its score by 67.65 minutes per block [22.50, 126.28]. With knowledge of the complete seven-job instance, the verified optimum improved on zero-notice exact replanning by 67.66 minutes per block. Early notice allowed the planner to wait for a better sequence. Every departure still occurred after the recorded acceptance.

| Travel speed | Zero-notice exact score (min/block) | Hindsight optimum | Paired gap [95% interval] |
|---:|---:|---:|---:|
| 12 km/h | 116.28 | 42.39 | 73.89 [26.80, 134.33] |
| 18 km/h | 95.92 | 28.26 | 67.66 [22.50, 126.29] |
| 24 km/h | 85.75 | 21.22 | 64.54 [19.57, 122.12] |

## Sensitivity to sample timing and early service

The first seven acceptances fit inside ten minutes in **179/180** blocks. The ten-minute rule therefore sees the complete prefix at time zero in most of the primary information comparison. Taking the first, fifth, ninth, thirteenth, seventeenth, twenty-first and twenty-fourth accepted jobs reduced the corresponding count to **48/180**.

On these more widely spaced jobs, the mean gain from ten minutes of notice was 102.27 weighted minutes [46.83, 169.35]. The median paired gain was 4.30. Notice lowered the score on 146 days, raised it on 1, and tied on 33. The remaining mean gap to the exact hindsight optimum was 2.57. The two samples describe different arrival patterns.

In a separate sensitivity allowing service immediately after acceptance, earliest-due and insertion achieved 99.95% and 99.98% on time, with 1.75 and 1.18 km per pickup. The original records include early pickups, so the meaning of the opening time matters to the operational recommendation.

These two comparisons followed inspection of the primary sample. [Sensitivity results](sensitivity.csv) · [Additional route histories](sensitivity_routes.jsonl.gz)

## Original operations and a field decision

The sample contains 4,320 observed completions at or after acceptance out of 4,320 tasks. Of these, 4,244 completed by the recorded deadline and 1,179 finished before the window opened. Historical couriers could serve early. The replay requires service to begin at or after opening, uses a shared historical region-centre proxy and assumes fixed capacity and speed. Its measures apply to the sampled busy blocks.

A dispatcher who prioritises deadlines can compare the late-stop and distance columns, then inspect individual routes in the CLI. A field trial would record vehicle locations at availability, actual travel times, bag capacity and the operational cost of changing a tentative assignment. Those measurements would determine whether the replay's preferred policy transfers to an actual service area.

[All city and speed combinations](operating_points.csv) · [Paired differences](paired.csv) · [Episode scores](episode_scores.csv) · [Route decisions](routes.jsonl.gz) · [Sampling flow](../data/cohort.json) · [Source and methods](../PROTOCOL.md)
