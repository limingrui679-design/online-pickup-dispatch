# Can shorter pickup routes protect the orders already expected on time?

Five-city retrospective simulation on public LaDe pickup requests. All runs use two couriers, identical capacity and service assumptions, released orders only and immutable legs in progress. At each event, compare complete tentative routes from earliest-due-first dispatch (EDF) and rolling insertion, starting from the same courier states. Choose insertion only if it travels strictly fewer metres, retains every order EDF predicts will finish on time, and adds no total late seconds. Otherwise keep EDF. Dispatch only the first leg of each available courier and reconsider at the next event. The promise applies to the current visible requests and states.

We compare four policies: EDF, unconditional rolling insertion, the shorter-distance candidate with EDF winning ties, and the full service guard. The distance-only version isolates the contribution of the two service tests. Log candidates, visible orders and selections. Separately count selections where at least one free courier would take a different first leg.

## Data and fixed comparisons

Reserve the latest 36 eligible dates per city after excluding every city-date in the published 180-episode benchmark. Retain the same historical depot, eligibility, daily block choice and request representation. The additional 180 city-days are the primary panel. They are previously unused dates in the same public release. Report chronological overlap in the panel manifest. The previously published panel serves as a second comparison.

Primary speed is 18 km/h. Repeat both panels at 12 and 24 km/h. Report on-time share, km per pickup, seconds late per pickup and weighted dispatch cost per pickup for the pooled panel and each city, including Shanghai. Show paired city-day counts for higher, equal and lower on-time service. For each primary-panel contrast with the guard at 18 km/h, resample paired whole city-days within each city 2,000 times with replacement, seed 371. Report the empirical 2.5th and 97.5th percentile differences in on-time percentage points and km per pickup. These intervals describe the sampled replay days under the chosen simulator.

The decision rule, panel selection and comparisons were fixed before scoring the new policies. The record concerns modeled routes and completion times on historical orders.
