# Online Pickup Dispatch · Interactive edition

[Dispatch](https://pickup-dispatch.limingrui2.chatgpt.site/#dispatch)  ·  [Trade-offs](https://pickup-dispatch.limingrui2.chatgpt.site/#compare)  ·  [Field audit](https://pickup-dispatch.limingrui2.chatgpt.site/#field)

Route two couriers as orders arrive. Test a manual insertion and compare the resulting deadlines with the field audit.

[![Dispatch · desktop screenshot](screens/desktop.png)](https://pickup-dispatch.limingrui2.chatgpt.site/#dispatch)

## How much does a pickup alert depend on one donor city?

[Hold Hangzhou out of scoring](https://pickup-dispatch.limingrui2.chatgpt.site/?view=donors#dispatch) · [Use pooled counts instead](https://pickup-dispatch.limingrui2.chatgpt.site/?view=donors&target=network&donors=1&method=1&period=all#dispatch) · [Review the original training table](https://github.com/limingrui679-design/online-pickup-dispatch/tree/777f95fc545bbe778d75235f58b32edf6bcc7099/comparisons/city_transfer)

Leaving Hangzhou out of the **score** leaves 4,880 reviews in the other four cities. Averaging each target's four donor models finds 192 late pickups, ahead of earliest deadline at 161. Removing Hangzhou from **training too** changes 1,346 picks in those exact slots. The refit gains 35 hits and loses 90, leaving 137. Pooled counts retain 168.

| Review window | Deadline | Four donors, equal weights | Three donors, equal weights | Picks changed after refit | Hits gained / lost |
|---|---:|---:|---:|---:|---:|
| September | 54 | 72 | 65 | 564 | 17 / 24 |
| October | 107 | 120 | 72 | 782 | 18 / 66 |

The training change costs seven hits in September and 48 in October. The single-city view lets you isolate the effect of each of the 15 possible donor sets. Across all five targets with four donors, averaging city risks finds 237 late pickups, pooling counts finds 233, and dropping the highest city risk for each candidate before averaging finds 176. The last rule can hide a useful signal concentrated in one city. The original deadline rule finds 209.

**Design.** Every target stays out of the training counts and the smoothing prior. Fit 546 risk cells using the same three levels and the 100, 50 and 50 observation prior masses in the [original comparison](https://github.com/limingrui679-design/online-pickup-dispatch/tree/777f95fc545bbe778d75235f58b32edf6bcc7099/comparisons/city_transfer). The lower-envelope rule recomputes the mean after losing the highest contributor to each candidate, with a singleton kept intact. It can omit a different donor for each candidate. Identical scores keep the first eligible arrival. At each city, one review goes to each of the first 20 eligible half-hour queues a day. The historical deadline pick is available as a hit indicator, so pick changes are measured against the four-donor ranking only.

**Replay.** The LaDe-P panel includes 61 dates in five cities. The 274,500 paired ranking checks reuse 6,100 slots. A hit is a historically late pickup flagged for review. The data contain no intervention outcomes. [Panel preparation and provenance](https://github.com/limingrui679-design/online-pickup-dispatch/tree/777f95fc545bbe778d75235f58b32edf6bcc7099/comparisons/city_transfer/prepare.py).

**View rows** opens the comparison table. **Export CSV** downloads these values. **Share view** opens a link with the current choices. From `product/`, `python3 -I -B -S decisions/check.py` regenerates the data in memory. `node decisions/independent.mjs` repeats the calculation independently. `npm test` also runs the [boundary tests](decisions/edge_cases.py). Use Python 3.11+ and Node 22.

[![Comparison with the starting settings](screens/decisions.png)](https://pickup-dispatch.limingrui2.chatgpt.site/?view=donors#dispatch)

## Try it

Insert a pickup into an active route. Finish the day and compare distance and late stops. The field audit lets you check the warning rule against 4,320 orders. At 18 km/h the default rule flags 285 orders and identifies 10 of the 46 observed late pickups.

Counterfactual routes use assumed speeds and service times. The field audit compares flags against recorded pickup times. The displayed route coordinates come from distance projections.

<details>
<summary>Mobile view</summary>

<a href="https://pickup-dispatch.limingrui2.chatgpt.site/#dispatch"><img src="screens/mobile.png" alt="Dispatch on a phone" width="315"></a>

</details>

## Architecture

```mermaid
flowchart TD
  A["Dated pickup arrivals and service windows"] --> B["Lock travelled legs and insert new work"]
  B --> C["Replay route choices at three speeds"]
  C --> D["Compare deadlines and recorded outcomes"]
  D --> E["Save locally, compare runs or export JSON"]
```

| Component | Responsibility |
| --- | --- |
| [Release manifest](release.json) | Maps each experiment to its research revision and records SHA-256 for every publicly served file. |
| [Engine](public/pickup.js) | Runs the calculations used in the experiment. |
| [Screen logic](public/app.js) | Maps input and scenario selections to the results shown on screen. |
| [Browser controls](public/studio.js) | Handles navigation, reset, local run history, comparisons, source links and export. |
| [Interaction tests](exercise.cjs) | Exercises this product’s controls and checks exported values. |

Open the [entry view](https://pickup-dispatch.limingrui2.chatgpt.site/#dispatch) and change one setting. Use **Save** to keep a run in this browser, then **Compare** to inspect a second configuration. **Export report** downloads settings, results and research revisions. The header’s **GitHub** link follows the active experiment.

## Verification

Reconstruct 2,160 route comparisons and 51,840 legs. Check 4,320 arrival prefixes, then inject one extra stop on each of 180 days and rerun the feasibility checks.

[Algorithm checks](test.mjs) · [Technical notes](METHODS.md) · [Browser checks](browser.cjs) · [GitHub Actions](https://github.com/limingrui679-design/online-pickup-dispatch/actions/workflows/product.yml)

From the repository root, start the app with the Python standard library. Serve the public directory only.

```sh
python3 -m http.server 8080 --bind 127.0.0.1 --directory product/public
```

Open [the local experiment](http://127.0.0.1:8080/#dispatch). The static site runs without an application server. For verification use Node.js 22 or later and Chrome in a separate terminal.

```sh
cd product
npm test
npm ci --ignore-scripts --no-audit --no-fund
npm run test:browser
```

`npm test` works offline with the checked-in references. Browser tests launch a temporary loopback server, check five widths from 320 to 1,440 pixels and open each tab in a fresh 414-pixel context. They exercise exports, saved runs and repository links. The [workflow](../.github/workflows/product.yml) runs on pull requests and pushes to `main`. Run `npm run verify:live` after deployment to repeat the browser checks and compare every published file with this snapshot.

## Rebuild the research inputs

The full release is already in [public/](public/). To regenerate research data, run `python3 restore.py` from this directory in a clean working copy. It checks out the revisions below into the ignored `.inputs/` directory, using the local Git object store when possible. Additional repositories or missing revisions require access to GitHub.

- [online-pickup-dispatch at `b0d83797`](https://github.com/limingrui679-design/online-pickup-dispatch/tree/b0d8379774d9afdcd28c9f24ad1832f1704c7d20)

Run `python3 -B build.py` with Python 3.10+ and NumPy to rebuild the dispatch panel, coordinates and reference tables.

Review any regenerated data and reference changes before running `npm run record`. Rerun both local checks before publishing the contents of `public/`. The checksum file identifies the release under test. Updating it does not publish a site.

## How to compare runs

Save a baseline in the relevant view, change one input and open **Compare**. Each saved column shows current minus saved for eligible measurements. Percentages use percentage points. A change in the comparison scope suppresses the arithmetic while retaining both observations. The exported JSON includes the reading guide, the relevant input changes and the signed differences.

- **Did the shorter route miss more deadlines?** Pause after the same number of arrivals. Save the route and change the dispatch rule. Compare lateness, distance and completed jobs together. Travel speeds are assumptions.
- **How much detour bought a punctual pickup?** Compare a plan with deadline-first on the same orders. Read the change in distance alongside the change in late stops. A longer route can be worthwhile when a deadline binds.
- **Which alerts missed a recorded late pickup?** Hold the city fixed. Pick a second rule and compare hits with missed late pickups. Check the number flagged to see what the added coverage would cost in review work.

## What if the alerts go to the wrong days?

The route simulation flagged 285 pickups and caught 10 of 46 actual late completions. On 134 city-days it raised no alerts at all. That left 24 misses beyond the reach of any ranking within those days.

[Open the comparison](https://pickup-dispatch.limingrui2.chatgpt.site/?study=equal-slots) · [Data and method](validation/README.md) · [Recomputed results](validation/results.json)

## Should pickup alerts share a daily budget?

Across 69,719 arrivals, hourly risk alerts caught 95 of 781 late pickups. Pooling the same daily cap caught 89. The paired weekly resampling range for pooling was -19 to +7 hits, including zero.

Fit on July 1–August 24, then replay September–October releases in five cities. At each arrival, compare its score to the estimated value of saving one review. Reserve two slots per hour or pool 20 per city-day. Full roster ranks all daily scores in hindsight, without outcomes.

These are the first 24 eligible orders in each daytime hour. Alert counts vary under the same daily cap. A correct flag does not establish that a delay could have been prevented.

[Compare the results](https://pickup-dispatch.limingrui2.chatgpt.site/?replica=0.0) · [Reproduce the check](validation/replication/README.md) · [Aggregate results](validation/replication/results.json)

## Can every city spend the same 20 reviews on better alerts?

Among 2,212,845 arrivals, each policy used 6,100 reviews. The risk score caught 204 late pickups versus 209 for earliest deadline, with a shorter median wait (20 vs 27 minutes).

Keep the full September–October arrival stream. At each half-hour close, choose one still-open request from that interval if time remains before its deadline. Compare oldest first, earliest deadline and a frozen risk score on identical slots, with and without the 20-per-day limit.

Waiting time is the simulated delay from acceptance to review. The hindsight bound uses future outcomes. Alerts measure identification only. They do not establish prevention.

[Explore all 10 comparisons](https://pickup-dispatch.limingrui2.chatgpt.site/?test=0.0) · [Run the experiment](validation/extension/README.md) · [Inspect the results](validation/extension/results.json)

Run `python3 product/validation/extension/views.py --check` from the repository root with Python 3.11+ to compare every chart with the checked results. Omit `--check` to rebuild the views.

## Checking the published response

Run `npm run verify:live` in this directory. The browser report records both the source SHA-256 and the SHA-256 received over HTTPS for every file. Local checks always require exact bytes. The hosting service can add a script immediately before the final closing body tag of a live HTML page. The checker verifies both surrounding byte ranges and pins the 1,114-byte script template, allowing only its request identifier and timestamp to vary. A changed template, a shifted insertion or any other difference fails verification.
