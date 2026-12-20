// Recompute the picks without the Python fit, ranking or comparison functions.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { measurements as data } from "../public/decision-data.js";
const src = JSON.parse(
  gunzipSync(readFileSync(new URL("../../comparisons/city_transfer/cells.json.gz", import.meta.url))),
);
const cities = Object.keys(src).sort();
assert.deepEqual(cities, data.cities);
const ids = cities.map((_, i) => i);
const sum = (ns) => ns.reduce((a, b) => a + b, 0);
function fit(indices) {
  const pool = (field) =>
    Array.from({ length: 546 }, (_, j) => sum(indices.map((i) => src[cities[i]][field][j])));
  const counts = pool("trials"),
    hits = pool("late");
  let levels = [sum(hits) / sum(counts)];
  for (const [children, prior] of [
    [13, 100],
    [7, 50],
    [6, 50],
  ]) {
    const size = counts.length / (levels.length * children);
    const total = (v, k) => sum(v.slice(k * size, (k + 1) * size));
    levels = levels.flatMap((p, i) =>
      Array.from({ length: children }, (_, j) => {
        const k = i * children + j;
        return (total(hits, k) + prior * p) / (total(counts, k) + prior);
      }),
    );
  }
  return levels;
}
const singles = ids.map((j) => fit([j]));
function estimate(set) {
  const combine = (f) => singles[0].map((_, j) => f(set.map((i) => singles[i][j])));
  return [
    combine((x) => sum(x) / x.length),
    fit(set),
    combine((x) => {
      if (x.length === 1) return x[0];
      x.splice(x.indexOf(Math.max(...x)), 1);
      return sum(x.sort((a, b) => a - b)) / x.length;
    }),
  ];
}
function win(scores, cells) {
  let best = 0;
  for (let i = 1; i < cells.length; i++) if (scores[cells[i]] > scores[cells[best]]) best = i;
  return best;
}
let checked = 0;
for (const i of ids) {
  const full = ids.filter((j) => j !== i);
  const controls = estimate(full);
  const days = src[cities[i]].days;
  const ledger = data.panel[i];
  assert.equal(ledger.full, full.join(""));
  assert.equal(Object.keys(ledger.results).length, 15);
  assert.deepEqual(
    ledger.deadline,
    [days.slice(0, 30), days.slice(30)].map((m) => sum(m.flat().map((x) => x[0]))),
  );
  for (let mask = 1; mask < 16; mask++) {
    const keep = full.filter((_, j) => mask & (1 << j));
    const actual = estimate(keep);
    const res = Array.from({ length: 2 }, () => actual.map(() => [0, 0, 0, 0, 0, 0]));
    for (const [day, records] of days.entries())
      for (const [deadline, cells, y] of records) {
        const stats = res[Number(day >= 30)];
        for (let j = 0; j < 3; j++) {
          const prior = win(controls[j], cells),
            now = win(actual[j], cells);
          const r = stats[j];
          r[0] += y[now];
          if (now !== prior) r[1]++;
          if (y[now] !== y[prior]) r[y[now] ? 2 : 3]++;
          if (y[now] !== deadline) r[y[now] ? 4 : 5]++;
          checked++;
        }
      }
    assert.deepEqual(res, ledger.results[keep.join("")]);
  }
}
assert.equal(checked, 274500);
console.log(checked, "review outcomes checked by an independent hierarchical fit.");
