# Could reordering the same alerts fix low precision?

Only partly. The historical replay raises 285 alerts and matches 10 of 46 late pickups. Under a matched daily budget, shortest acceptance-to-deadline windows catch nine and a risk score trained on earlier records from other cities catches eight. Uniform sampling within the same city-days averages 8.33. A draw catches at least ten with probability 0.2413. That probability describes a specified random ranking conditional on these blocks, with no claim of equivalence or prospective validation.

The budget itself rules out 24 late pickups across 134 zero-alert days. Even perfect within-block ordering could recover at most 22 of 46 at that allocation. Seven of the guard's ten matches come from Chongqing. A separate fixed allocation of two slots per city-day increases the total to 360, but the risk score catches only four and the shortest-window ranking eight.

## Design and scope

Use the standard library. Inputs are both tracked LaDe-P panels and the repository's service-guard flag export at 18 km/h. Classification is completion strictly after the order deadline. Each day's 24 timestamps are read for evaluation after ranking and checked against the field export. No order outcomes, historical courier counts or actor identifiers enter the rankings.

For each test city, exclude it entirely from fitting, then use original-panel days strictly before September 7. A seven-day embargo precedes the September 14 test start and the code checks that training completions predate testing. The ranking multiplies five binned rates, each smoothed toward the training event rate with weight 100. Inputs are slack, window width, local acceptance hour, distance to the nearest earlier acceptance in that block, and depot-proxy distance. This exploratory score has no calibration claim. Bins and tie-breaks are explicit in the script.

Each matched comparison ranks the whole accepted batch using the guard's realized alert count for that city-day. This is a retrospective allocation diagnostic. The fixed-two comparison removes dependence on simulated counts but still requires the full accepted roster. Neither simulates interventions. The exact random reference convolves independent hypergeometric distributions across city-days. One deterministic hash shuffle is reported separately. Paired count intervals use 10,000 city-stratified whole-block bootstrap draws, conditional on the fitted scores. Few positives, shared dates and clustering limit extrapolation.

## Reproduction

Use a local checkout of [limingrui679-design/online-pickup-dispatch at 088c630b](https://github.com/limingrui679-design/online-pickup-dispatch/tree/088c630b605352cc851544fcc3d5945abddf7f8f) as the input directory. From this study's directory, run the following commands with Python 3.9 or later.

```sh
python3 run.py /path/to/online-pickup-dispatch --write
python3 run.py /path/to/online-pickup-dispatch
```

The first command regenerates `results.json` alongside the script. The second checks the calculations against the saved results without writing. The script pins every input with SHA-256. The checkout may be newer if its input bytes match.

### Inspect the published figures

[Open the interactive study](https://pickup-dispatch.limingrui2.chatgpt.site/?study=equal-slots). The target control changes the decision threshold on a fixed comparison. The values in the table and downloaded chart use the same rows. From this directory, run `python3 figures.py --check` to compare computed results with the published panels. Run `node cover.mjs preview.png` with Chrome installed after installing the product’s pinned Playwright dependency to render the social preview. The readout uses the same numeric data as the study. The main experiment retains its own settings when the study closes.
