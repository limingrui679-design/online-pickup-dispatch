# Release evidence

Each internal criterion is worth ten points. The evidence is available for independent inspection.

| Criterion | Check |
|---|---|
| Real records and provenance | Rebuild the five city sources against their publisher LFS hashes. Recreate every selected day, relative timestamp and distance matrix. [Sources](data/sources.json) |
| Sampling and chronology | Establish a starting-location proxy from the first 30 observed dates. An independent audit checks one episode per city-date, accepted-job order, 24 jobs per block and selection counts. [Cohort](data/cohort.json) |
| Operating rules | The event loop respects release times, opening and closing windows, bag capacity, unloads and irrevocable in-flight legs. A second implementation checks every realised movement and cost. [Audit](tools/audit.py) |
| Baselines | Compare deadline, nearest, insertion and fixed-owner insertion on the same two couriers and orders at three travel speeds. [Operating points](results/operating_points.csv) |
| Algorithmic contribution | Replan across vehicle sequences and solve small instances exactly using disjoint tour partitions. Independently enumerate orderings and vehicle splits in tests. [Tests](tests/test_dispatch.py) |
| Value of information | Compare zero notice, ten minutes of notice and complete information under a common operational objective. [Decision memo](results/REPORT.md) |
| Geographic replication | Reserve Shanghai, retain four additional city results, and report paired uncertainty for each city. [Matched comparisons](results/paired.csv) |
| Sensitivity and transfer | Examine widely spaced arrivals and the effect of serving before the stated opening time. Record when these follow-ups were introduced. [Sensitivity histories](results/sensitivity_routes.jsonl.gz) |
| Usable product | Query a city-day, policy, speed and route size from the dispatcher CLI. Retrieve timestamps and assignment changes. [Entry point](pickup_dispatch/__main__.py) |
| Reproduction | Two Python versions validate route feasibility. A clean GitHub runner repeats all decisions, intervals and written results. [Workflow](.github/workflows/verify.yml) |
