# Online Pickup Dispatch

**[Live Demo · Dispatch](https://pickup-dispatch.limingrui2.chatgpt.site/#dispatch)**  ·  [Source](product/public/)  ·  [Architecture & walkthrough](product/README.md)  ·  [Test runs](https://github.com/limingrui679-design/online-pickup-dispatch/actions/workflows/product.yml)

Route two couriers as orders arrive. Test a manual insertion and compare the resulting deadlines with the field audit.

[Remove Hangzhou from training](https://pickup-dispatch.limingrui2.chatgpt.site/?view=donors#dispatch). Among the same 4,880 reviews in the other four cities, the equal-city model drops from 192 verified late pickups to 137. Earliest deadline finds 161.

<details>
<summary>Preview on desktop and mobile</summary>

[![Online Pickup Dispatch · Dispatch on desktop](product/screens/desktop.png)](https://pickup-dispatch.limingrui2.chatgpt.site/#dispatch)

[Mobile view](product/screens/mobile.png) · [Reproduce these results](product/README.md#verification)

</details>

Can two couriers take a shorter route without turning a currently on-time pickup into a late one? The dispatcher compares two candidate schedules whenever work arrives. Only the next leg is committed. Public LaDe-P records provide the incoming orders, locations and promised windows.

[**Replay both courier timelines and inspect each deadline →**](https://limingrui679-design.github.io/online-pickup-dispatch/) · [Dispatch rule](comparisons/PROMISE_GUARD.md) · [Source and sampling](comparisons/guard-panel/README.md)

![Distance and on-time service for four dispatch rules on 4,320 additional historical pickups in five cities.](comparisons/promise-guard/comparison.png)

At 18 km/h the service guard used **1.332 km per pickup**, against **1.681 km** under deadline-first dispatch. Simulated punctuality was **93.40% vs 93.73%**. Choosing each city's rule from earlier dates produced 287 late pickups across the additional panel, against 271 under fixed deadline-first dispatch. [Paired differences](comparisons/promise-guard/paired.csv) · [Daily rule choices](comparisons/promise-guard/prior-city-rule.csv)

<a id="how-much-search-does-an-exact-route-need"></a>
<a id="what-the-comparison-measures"></a>

| Investigate | Evidence |
| --- | --- |
| How well do review scores travel to a city with no history? | [Hold out each of five cities, with 6,100 review slots per rule](comparisons/city_transfer/) |
| Which simulated alerts match recorded late pickups? | [True alerts, misses and false alarms by city](comparisons/FIELD_TIMES.md) |
| How dispatch behaves when new pickups arrive mid-route | [Original study](STUDY.md) |
| Why protecting visible jobs can still lead to missed deadlines | [City comparisons and a Chongqing counterexample](comparisons/PROMISE_GUARD.md) |
| When exact routing agrees with an independent solver | [Google OR-Tools comparison](comparisons/README.md) |

## Measured pickup times

The source recorded 46 late pickups among 4,320 matched orders. At 18 km/h the service guard flagged 285 orders, including 10 of the 46 recorded late pickups (3.51% precision, 21.74% recall). Deadline-first flagged 271, finding eight. The historical window-only rule found 13 while generating 1,035 false alerts. All-on-time classified 4,274 orders correctly but found zero late pickups. The field timestamps quantify the agreement of these flags; the original route comparisons continue to compare decisions under the two-courier assumptions.

[Compare all five cities and inspect an order block](https://limingrui679-design.github.io/online-pickup-dispatch/#new-evidence) · [Protocol and calculations](comparisons/FIELD_TIMES.md)

## Use the dispatcher

```sh
python -m pickup_dispatch --panel additional --episode cq-09-23 --policy service_guard --trace
```

<a id="reproduce"></a>
[Reproduce all comparisons](Makefile) · [Sampling protocol](PROTOCOL.md) · [Licence](LICENSE)
