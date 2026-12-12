import "./check-comparison.mjs";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import {
  loadPanel,
  replay,
  compare,
  insert,
  step,
  position,
  alerts,
  POLICIES,
  CITIES,
} from "./public/pickup.js";
const read = (p) => readFileSync(new URL(p, import.meta.url), "utf8");
const raw = read("./public/pickup-panel.json");
assert.equal(
  createHash("sha256").update(raw).digest("hex"),
  JSON.parse(read("./public/pickup-source.json")).browser_fixture_sha256,
);
const panel = await loadPanel(() => JSON.parse(raw));
const byID = new Map(panel.map((e) => [e.id, e]));
const col = read("./checks/by-day.csv").trim().split(/\r?\n/);
const hdr = col.shift().split(",");
const readRow = (line) => Object.fromEntries(line.split(",").map((v, i) => [hdr[i], v]));
assert.equal(col.length, 2160);
assert.equal(panel.length, 180);
const projections = new Map();
let guards = 0,
  legs = 0,
  events = 0;
for (const line of col) {
  const v = readRow(line),
    ep = byID.get(v.episode);
  const r = replay(ep, { count: 24, finish: true, speed: +v.speed, policy: v.policy }),
    m = r.metrics;
  for (const [field, expected] of Object.entries({
    jobs: "jobs",
    late: "late_jobs",
    tardy: "tardy_seconds",
    metres: "metres",
    drive: "drive_seconds",
    score: "score",
    changes: "reassignments",
    last: "last_completion",
  }))
    assert.equal(m[field], +v[expected], v.episode + " " + v.policy + " " + v.speed + " " + field);
  if (v.decisions) {
    assert.equal(r.decisions.length, +v.decisions);
    const inserted = r.decisions.filter((d) => d.selected === "rolling");
    assert.equal(inserted.length, +v.insertion_selected);
    assert.equal(
      inserted.filter((d) => d.free.some((i) => d.rolling[i][0] !== d.due[i][0])).length,
      +v.insertion_changed_next_leg,
    );
    events += r.decisions.length;
  }
  for (const d of r.decisions) {
    for (const id of d.visible) assert.ok(ep.jobs[id - 1].release <= d.now);
    if (v.policy === "service_guard" && d.selected === "rolling") {
      assert.ok(
        d.rollingMetres < d.dueMetres && d.rollingTardy <= d.dueTardy && !d.newlyLate.length,
      );
      guards++;
    }
  }
  for (const path of r.routes) {
    let prev = 0,
      free = 0,
      bag = 0;
    for (const l of path) {
      const j = ep.jobs[l.id - 1],
        lengths = bag === 6 ? [ep.metres[prev][0], ep.metres[0][l.id]] : [ep.metres[prev][l.id]];
      assert.equal(
        l.metres,
        lengths.reduce((a, b) => a + b, 0),
      );
      assert.ok(l.depart >= free && l.depart >= j.release && l.committed);
      const drive = lengths.reduce((a, b) => a + Math.ceil((18 * b) / (5 * Number(v.speed))), 0);
      assert.equal(l.drive, drive);
      const finish = Math.max(l.depart + drive + 180 * (bag === 6), j.opens) + 240;
      assert.equal(l.finish, finish);
      assert.equal(l.late, Math.max(0, finish - j.due));
      assert.equal(l.score, drive + 4 * l.late + 1800 * (l.late > 0));
      prev = l.id;
      free = l.finish;
      bag = bag === 6 ? 1 : bag + 1;
      assert.equal(l.load, bag);
      assert.equal(l.from, path[path.indexOf(l) - 1]?.id ?? 0);
      if (v.speed === "18" && ["due", "service_guard"].includes(v.policy))
        assert.equal(l.late > 0, ep.archive[l.id - 1][v.policy]);
      legs++;
    }
  }
  if (v.speed === "18" && v.policy === "service_guard") projections.set(ep.id, r);
}
for (const city of Object.keys(CITIES))
  assert.equal(panel.filter((e) => e.city === city).length, 36);
const checkPrefix = (prev, next) => {
  for (const prior of prev.legs.filter((l) => l.committed)) {
    const leg = next.legs.find((l) => l.id === prior.id);
    assert.ok(leg?.committed);
    for (const key of [
      "courier",
      "id",
      "depart",
      "start",
      "finish",
      "metres",
      "late",
      "load",
      "drive",
      "from",
    ])
      assert.equal(leg[key], prior[key], prev.id + " committed " + key);
  }
};
let prefixes = 0;
for (const ep of panel) {
  let opt = { count: 0 },
    prev = replay(ep, opt);
  for (let i = 1; i <= 24; i++) {
    opt = step(ep, opt);
    const current = replay(ep, opt);
    assert.equal(current.jobs.length, i);
    assert.ok(current.jobs.every((j) => j.id <= i && j.recorded === null));
    checkPrefix(prev, current);
    checkPrefix(current, projections.get(ep.id));
    prev = current;
    prefixes++;
    if (i === 8) {
      const changed = insert(ep, opt, { x: 181, y: -365, dueIn: 8, owner: 1 });
      const now = replay(ep, changed),
        next = replay(ep, step(ep, changed, 0));
      checkPrefix(prev, now);
      checkPrefix(now, next);
      assert.equal(next.legs.find((l) => l.id === 25).courier, 1);
      assert.equal(next.legs.find((l) => l.id === 9).courier, 0);
      for (const p of [position(next, 0), position(next, 1)])
        assert.ok(Number.isFinite(p.x) && Number.isFinite(p.y));
      const end = compare(ep, { ...changed, count: 24, finish: true });
      checkPrefix(now, end.user);
      for (const k of ["user", ...POLICIES]) {
        assert.equal(end[k].metrics.jobs, 25);
        assert.deepEqual(end[k].jobs, end.user.jobs);
      }
    }
  }
}
const example = byID.get("cq-09-23");
const c = compare(example, { count: 24, finish: true });
assert.deepEqual(
  [c.due.metrics.metres, c.due.metrics.late, c.user.metrics.metres, c.user.metrics.late],
  [72161, 3, 48721, 11],
);
assert.ok(c.differences.due.firstServiceDifference);
for (const [policy, hits, falseAlerts] of [
  ["service_guard", 10, 275],
  ["due", 8, 263],
  ["window", 13, 1035],
  ["none", 0, 0],
]) {
  const v = alerts(panel, "all", policy);
  assert.deepEqual([v.jobs, v.observed, v.hits, v.falseAlerts], [4320, 46, hits, falseAlerts]);
}
for (const opt of [
  { count: 25 },
  { count: 0.2 },
  { speed: 0 },
  { speed: NaN },
  { policy: "unknown" },
  { owners: { 3: 2 } },
  { owners: { 26: 1 } },
])
  assert.throws(() => replay(example, opt));
assert.throws(() => step(example, { count: 24 }));
assert.throws(() => insert(example, { count: 5 }, { x: NaN, y: 0 }));
assert.throws(() => insert(example, { count: 5 }, { x: 0, y: 0, dueIn: 1, opensIn: 2 }));
console.log({
  publishedCityDayRoutes: col.length,
  verifiedLegs: legs,
  pairedPlannerDecisions: events,
  acceptedGuardInsertions: guards,
  arrivalPrefixes: prefixes,
  manualInserts: panel.length,
  fieldChecks: 4,
  status: "PASS",
});
