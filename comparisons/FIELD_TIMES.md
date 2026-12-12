# Comparing historical late pickups with dispatcher replays

Use all 180 additional city-days. Link each original recorded pickup timestamp to its own order deadline and to each simulated visit. Exclude missing historical times from paired classification and report their number. A recorded or simulated completion strictly after the deadline counts as late. The primary comparison uses the original two-courier, 18 km/h assumption.

Compare the service guard and earliest-deadline replay with a time-window-only prediction. For each additional day, use only strictly earlier original-panel dates from that city to choose a cutoff on seconds from acceptance to deadline. Predict lateness at or below the cutoff giving the highest historical F1, favouring the smallest cutoff on ties. With no earlier positives predict all on time. Report the complete confusion matrix, precision and recall for each city and panel-wide, alongside the all-on-time reference. Historical couriers, routes and workload differ from the simulation; timing agreement measures descriptive transportability rather than the causal effect of replacing couriers.

## Results

The source recorded 46 late pickups among 4,320 matched orders. At 18 km/h the service guard flagged 285 orders, including 10 of the 46 recorded late pickups (3.51% precision, 21.74% recall). Deadline-first flagged 271, finding eight. The historical window-only rule found 13 while generating 1,035 false alerts. All-on-time classified 4,274 orders correctly but found zero late pickups. The field timestamps quantify the agreement of these flags; the original route comparisons continue to compare decisions under the two-courier assumptions.

[Compare all five cities and inspect an order block](https://limingrui679-design.github.io/online-pickup-dispatch/#new-evidence) · [Matched records](../showcase/field-times.json)
