# Online pickup scheduling

## Two operational questions

When pickup requests become known during a shift, how should two couriers divide them? How much would an extra ten minutes of information change the plan? The primary outcome is a fixed operational score in seconds: travel time + 4 × cumulative tardiness + 1,800 × the number of late jobs. Also report on-time service, distance, delay and changes to tentative courier assignments separately.

## Source and sampling

Use the five publisher-hashed LaDe-P city files in [the manifest](data/sources.json). Time zero for visibility is the courier's recorded acceptance. The dataset does not report when customers originally asked for service. The customer window governs pickup service. Recorded pickup time is reserved for descriptive context. Historical actor IDs only establish whether a sampled block contains work accepted by multiple couriers.

Within each city, reserve its first 30 observed acceptance dates for estimating a depot proxy, the coordinate-wise median of accepted stop locations in each region with at least 25 historical stops. Evaluate later dates. Within a region and a half-hour of daytime acceptances (08:00 through 17:59), sort by acceptance and original order ID. Keep the first 24 records when at least two historical couriers accepted them. Choose at most one eligible block per city-date by seeded SHA-256 order, then up to 36 days per city by a second seeded ordering. Retain missing historical completion times. Select on release information and valid coordinates/windows. Publish the selection flow. Shanghai is the preregistered geographic holdout. The same policy settings apply in all five cities.

## Dispatch model

All policies receive the same distance matrix, two initially empty couriers and the same starting depot. A courier can carry six pickups. Before the next job with a full bag, return to the depot for a three-minute unload. Each pickup takes four minutes. Count service as on time when completion falls by the end of the window. Great-circle distance multiplied by 1.25 provides a road-distance proxy. Primary speed is 18 km/h, with 12 and 24 km/h sensitivity runs. End each route at its last customer. Estimated distances, travel, reassignment and counterfactual service are replay outputs.

A dispatched leg remains committed through service completion. Pending jobs may be tentatively reassigned at acceptance or completion events. Compare earliest due, nearest stop, and rolling least-cost insertion over all eligible couriers and positions. Add a no-reassignment ablation for the insertion policy. Record a reassignment only when an already proposed owner for a pending job changes.

## Exact small instances and information

For the first seven accepted jobs of each episode, enumerate single-courier route orders and optimise their disjoint assignment to the two vehicles. Each fixed order starts every leg at the earliest feasible time, including its release, opening time and bag constraints. Nonnegative time penalties make this optimal for that order. A vehicle can wait for a later release. Validate the optimum against an independent exhaustive two-courier search on tiny cases.

Compare rolling exact optimisation of the currently visible jobs, ten minutes of look-ahead and a full-information optimal schedule at the primary speed. Advance notice never permits departure for a job before acceptance. The online-to-oracle difference is a policy-specific hindsight gap. The paired zero- and ten-minute scenarios isolate a change in notice for the same scheduling rule.

For congestion sensitivity, repeat both zero-notice exact planning and the full-information optimum on the seven-job prefixes at 12 and 24 km/h. Report the change in cost for the same blocks. The ten-minute notice experiment uses the primary speed.

## Publication checks

Record every source hash, sampled episode, simulated assignment and operating outcome. Compare each policy on the same orders at each speed. Calculate paired uncertainty intervals by resampling entire city-days within cities. Keep all five cities in disaggregated tables and report Shanghai separately. Include a dispatcher-facing replay CLI, unit tests for visibility and resource constraints, independent route/cost validation, a held-out-city decision memo and a fresh-checkout reproduction job. All outcomes remain open until actually measured.
