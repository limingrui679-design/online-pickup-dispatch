// Exact event rules ported from online-pickup-dispatch. See pickup-license.txt and pickup-notice.txt.
export const CITIES = Object.freeze({
  cq: "Chongqing",
  hz: "Hangzhou",
  jl: "Jilin",
  sh: "Shanghai",
  yt: "Yantai",
});
export const POLICIES = Object.freeze(["service_guard", "due", "rolling", "distance_choice"]);
const check = (ok, message) => {
  if (!ok) throw new RangeError(message);
};
const ownerOK = (v) => v === 0 || v === 1;
const num = (v, lo, hi) => Number.isFinite(v) && v >= lo && v <= hi;
const lexLess = (a, b) => {
  for (let j = 0; j < a.length; j++) if (a[j] !== b[j]) return a[j] < b[j];
  return false;
};
const add = (list, key) => list.reduce((sum, x) => sum + x[key], 0);

async function fetchPanel() {
  const response = await fetch(new URL("./pickup-panel.json", import.meta.url));
  if (!response.ok) throw new Error("Could not read the LaDe-P panel");
  return response.json();
}

export async function loadPanel(loader = fetchPanel) {
  const records = await loader();
  check(
    records.length === 180 && new Set(records.map((r) => r.id)).size === 180,
    "Incomplete city-day panel",
  );
  return records.map((e) => {
    const city = e.id.slice(0, 2),
      day = e.id.slice(3);
    check(
      CITIES[city] && e.metres.length === 300 && e.jobs.length === 24 && e.points.length === 25,
      "Invalid day " + e.id,
    );
    const metres = Array.from({ length: 25 }, () => new Int32Array(25));
    let n = 0;
    for (let i = 0; i < 25; i++)
      for (let j = i + 1; j < 25; j++) metres[i][j] = metres[j][i] = e.metres[n++];
    const jobs = e.jobs.map(([release, opens, due], i) => {
      check(release >= (i ? e.jobs[i - 1][0] : 0) && opens <= due, "Invalid time window");
      return {
        id: i + 1,
        release,
        opens,
        due,
        x: e.points[i + 1][0],
        y: e.points[i + 1][1],
        synthetic: false,
      };
    });
    const archive = e.jobs.map(([release, , due, recorded, flags]) => ({
      recorded,
      due: !!(flags & 1),
      service_guard: !!(flags & 2),
      window: e.cutoff != null && due - release <= e.cutoff,
    }));
    return {
      id: e.id,
      city,
      day,
      start: e.start,
      jobs,
      points: e.points,
      metres,
      archive,
      reference: e.reference,
      cutoff: e.cutoff,
      couriers: e.couriers,
    };
  });
}

function prepare(ep, options) {
  const {
    count = ep.jobs.length,
    finish = false,
    speed = 18,
    policy = "service_guard",
    owners = {},
    extras = [],
  } = options;
  check(Number.isInteger(count) && num(count, 0, ep.jobs.length), "Invalid arrival count");
  check(typeof finish === "boolean" && POLICIES.includes(policy), "Invalid replay settings");
  check(Number.isInteger(speed) && num(speed, 1, 100), "Speed must be 1 to 100 whole km/h");
  check(Array.isArray(extras) && extras.length <= 24, "Limit of 24 inserted stops per replay");
  check(
    owners &&
      typeof owners === "object" &&
      !Array.isArray(owners) &&
      Object.entries(owners).every(
        ([id, owner]) =>
          String(Number(id)) === id &&
          Number.isInteger(Number(id)) &&
          num(Number(id), 1, 24 + extras.length) &&
          ownerOK(owner),
      ),
    "Courier must be 0 or 1, keyed by a valid local order number",
  );
  const jobs = ep.jobs
    .slice(0, count)
    .map((j) => ({ ...j, recorded: finish ? ep.archive[j.id - 1].recorded : null }));
  const points = { 0: [0, 0] };
  const distances = ep.metres.map((row) => Array.from(row));
  for (const j of jobs) points[j.id] = [j.x, j.y];
  for (let i = 0; i < extras.length; i++) {
    const { id, x, y, after, release, opens, due } = extras[i];
    check(
      id === 25 + i &&
        Number.isInteger(after) &&
        num(after, 0, 24) &&
        num(x, -50000, 50000) &&
        num(y, -50000, 50000) &&
        [release, opens, due].every(Number.isSafeInteger) &&
        release >= 0 &&
        opens >= release &&
        due > opens &&
        due <= release + 7 * 86400,
      "Invalid inserted order",
    );
    check(
      release >= (ep.jobs[after - 1]?.release ?? 0) &&
        (after === 24 || release <= ep.jobs[after].release),
      "Inserted order outside arrival interval",
    );
    if (after > count) continue;
    points[id] = [x, y];
    distances[id] = [];
    for (const key of Object.keys(points)) {
      const [a, b] = points[key];
      distances[id][key] = distances[key][id] = Math.round(Math.hypot(x - a, y - b));
    }
    jobs.push({ id, x, y, release, opens, due, synthetic: true, recorded: null });
  }
  jobs.sort((a, b) => a.release - b.release || a.id - b.id);
  const horizon = jobs.at(-1)?.release ?? 0;
  // A same-second group is a single dispatch event. Until its last member is revealed
  // all new assignments are previews. This preserves the archived batch semantics.
  const batchOpen = !finish && count < 24 && ep.jobs[count].release === horizon;
  const seconds = distances.map((row) => row.map((m) => Math.ceil((18 * m) / (5 * speed))));
  return {
    jobs,
    points,
    distances,
    seconds,
    horizon,
    batchOpen,
    count,
    finish,
    speed,
    policy,
    owners,
  };
}

const depot = () => ({ id: 0, finish: 0, load: 0 });

function serve(ctx, prior, job, now, courier) {
  const depart = Math.max(prior.finish, now, job.release),
    from = prior.id,
    id = job.id;
  const viaDepot = prior.load === 6;
  const first = viaDepot ? ctx.seconds[from][0] : 0;
  const unload = viaDepot ? 180 : 0;
  const metres = viaDepot ? ctx.distances[from][0] + ctx.distances[0][id] : ctx.distances[from][id];
  const drive = first + ctx.seconds[viaDepot ? 0 : from][id];
  const arrive = depart + drive + unload;
  const start = Math.max(arrive, job.opens),
    finish = start + 240,
    slack = job.due - finish;
  const late = Math.max(0, -slack);
  return {
    id,
    courier,
    from,
    depart,
    arrive,
    start,
    finish,
    opens: job.opens,
    due: job.due,
    release: job.release,
    viaDepot,
    unload,
    depotAt: viaDepot ? depart + first : null,
    metres,
    drive,
    slack,
    late,
    load: viaDepot ? 1 : prior.load + 1,
    score: drive + 4 * late + (late > 0 ? 1800 : 0),
  };
}

function earliest(ctx, visible, vehicles, now) {
  const pending = visible.slice(),
    routes = [[], []],
    states = vehicles.slice();
  while (pending.length) {
    const open = [0, 1].filter((i) =>
      pending.some((j) => ctx.owners[j.id] == null || ctx.owners[j.id] === i),
    );
    const courier = open.sort(
      (a, b) =>
        Math.max(now, states[a].finish) - Math.max(now, states[b].finish) ||
        routes[a].length - routes[b].length ||
        a - b,
    )[0];
    const state = states[courier],
      d = ctx.distances[state.load === 6 ? 0 : state.id];
    let best = null,
      index = -1;
    for (let i = 0; i < pending.length; i++) {
      const j = pending[i];
      if (ctx.owners[j.id] != null && ctx.owners[j.id] !== courier) continue;
      const key = [j.due, d[j.id], j.id];
      if (!best || lexLess(key, best)) {
        best = key;
        index = i;
      }
    }
    const [job] = pending.splice(index, 1);
    states[courier] = serve(ctx, state, job, now, courier);
    routes[courier].push(job);
  }
  return routes;
}

// Fast scalar route cost for the insertion inner loop, including depot unload and window waiting.
function quote(ctx, prior, route, now) {
  let t = Math.max(now, prior.finish),
    cost = 0,
    load = prior.load,
    from = prior.id;
  for (const j of route) {
    let drive = ctx.seconds[from][j.id];
    if (load === 6) {
      drive = ctx.seconds[from][0] + ctx.seconds[0][j.id];
      load = 0;
      t += 180;
    }
    t = Math.max(j.opens, t + drive) + 240;
    const late = Math.max(0, t - j.due);
    cost += drive + 4 * late + (late ? 1800 : 0);
    from = j.id;
    load++;
  }
  return [cost, t];
}

function insertion(ctx, visible, vehicles, now) {
  const routes = [[], []],
    costs = [0, 0],
    ends = vehicles.map((v) => Math.max(now, v.finish));
  const order = visible
    .slice()
    .sort((a, b) => a.due - b.due || a.release - b.release || a.id - b.id);
  for (const job of order) {
    let best = null,
      choice;
    for (let i = 0; i < 2; i++) {
      if (ctx.owners[job.id] != null && ctx.owners[job.id] !== i) continue;
      for (let p = 0; p <= routes[i].length; p++) {
        const trial = routes[i].slice();
        trial.splice(p, 0, job);
        const [cost, end] = quote(ctx, vehicles[i], trial, now);
        const key = [cost - costs[i], Math.max(end, ends[1 - i]), end, i, p];
        if (!best || lexLess(key, best)) {
          best = key;
          choice = { i, trial, cost, end };
        }
      }
    }
    const { i, trial, cost, end } = choice;
    routes[i] = trial;
    costs[i] = cost;
    ends[i] = end;
  }
  return routes;
}

function forecast(ctx, routes, vehicles, now) {
  const paths = routes.map((route, courier) => {
    let state = vehicles[courier];
    return route.map((job) => (state = serve(ctx, state, job, now, courier)));
  });
  const legs = paths.flat();
  return {
    paths,
    metres: add(legs, "metres"),
    tardy: add(legs, "late"),
    late: legs.filter((l) => l.late > 0).map((l) => l.id),
  };
}

function decide(ctx, visible, vehicles, now) {
  const due = forecast(ctx, earliest(ctx, visible, vehicles, now), vehicles, now);
  const rolling = forecast(ctx, insertion(ctx, visible, vehicles, now), vehicles, now);
  const newlyLate = rolling.late.filter((id) => !due.late.includes(id));
  const shorter = rolling.metres < due.metres;
  const safe = !newlyLate.length && rolling.tardy <= due.tardy;
  const use =
    ctx.policy === "rolling" ||
    (shorter && (ctx.policy === "distance_choice" || (ctx.policy === "service_guard" && safe)));
  const rules = ctx.policy === "service_guard" || ctx.policy === "distance_choice";
  const reason = !rules
    ? "fixed"
    : !shorter
      ? "no_savings"
      : use
        ? "shorter"
        : newlyLate.length
          ? "new_late"
          : "more_tardiness";
  const ids = (plan) => plan.paths.map((route) => route.map((l) => l.id));
  const decision = {
    now,
    visible: visible.map((j) => j.id).sort((a, b) => a - b),
    free: [0, 1].filter((i) => vehicles[i].finish <= now),
    due: ids(due),
    rolling: ids(rolling),
    dueMetres: due.metres,
    rollingMetres: rolling.metres,
    dueLate: due.late,
    rollingLate: rolling.late,
    dueTardy: due.tardy,
    rollingTardy: rolling.tardy,
    newlyLate,
    selected: use ? "rolling" : "due",
    reason,
    locked: [],
  };
  return { paths: use ? rolling.paths : due.paths, decision };
}

function metrics(legs, changes) {
  const late = legs.filter((l) => l.late > 0).length;
  const completed = legs.filter((l) => l.status === "done").length;
  return {
    jobs: legs.length,
    late,
    onTime: legs.length - late,
    metres: add(legs, "metres"),
    drive: add(legs, "drive"),
    tardy: add(legs, "late"),
    score: add(legs, "score"),
    changes: changes.length,
    completed,
    committed: legs.filter((l) => l.committed).length,
    last: Math.max(0, ...legs.map((l) => l.finish)),
  };
}

// Replay is a pure function of settings and the revealed prefix. An event locks only
// the first leg of each idle courier. Later arrivals can alter tentative suffixes.
export function replay(ep, options = {}) {
  const ctx = prepare(ep, options);
  const { jobs, points, horizon, batchOpen, count, finish, speed, policy } = ctx;
  const waiting = new Map(jobs.map((j) => [j.id, j])),
    vehicles = [depot(), depot()];
  const assignments = new Map(),
    decisions = [],
    changes = [],
    routes = [[], []];
  let now = 0;
  while (waiting.size) {
    const visible = [...waiting.values()].filter((j) => j.release <= now);
    const stop = !finish && now === horizon;
    if (visible.length) {
      const { paths, decision } = decide(ctx, visible, vehicles, now);
      decision.preview = stop && batchOpen;
      decisions.push(decision);
      for (let i = 0; i < 2; i++) {
        const path = paths[i];
        for (const leg of path) {
          const prev = assignments.get(leg.id);
          if (prev != null && prev !== i && !decision.preview)
            changes.push({ now, id: leg.id, from: prev, to: i });
          assignments.set(leg.id, i);
        }
        if (path.length && vehicles[i].finish <= now && !decision.preview) {
          const next = path.shift();
          vehicles[i] = next;
          routes[i].push({ ...next, committed: true });
          decision.locked.push(next.id);
          waiting.delete(next.id);
          assignments.delete(next.id);
        }
        if (stop) routes[i].push(...path.map((leg) => ({ ...leg, committed: false })));
      }
    }
    if (stop || !waiting.size) break;
    const future = [
      ...vehicles.map((v) => v.finish),
      ...[...waiting.values()].map((j) => j.release),
    ].filter((t) => t > now);
    check(future.length > 0, "No future event while orders remain pending");
    now = Math.min(...future);
  }
  now = finish ? Math.max(0, ...vehicles.map((v) => v.finish)) : horizon;
  const legs = routes
    .flat()
    .sort((a, b) => a.depart - b.depart || a.courier - b.courier || a.id - b.id);
  for (const leg of legs) {
    leg.status = leg.committed ? (leg.finish <= now ? "done" : "active") : "planned";
    leg.manual = ownerOK(ctx.owners[leg.id]);
  }
  check(
    legs.length === jobs.length && new Set(legs.map((l) => l.id)).size === jobs.length,
    "Invalid route coverage",
  );
  return {
    id: ep.id,
    city: ep.city,
    day: ep.day,
    start: ep.start,
    policy,
    count,
    speed,
    now,
    jobs,
    points,
    routes,
    legs,
    finish,
    batchOpen,
    changes,
    decisions,
    metrics: metrics(legs, changes),
  };
}

export function step(ep, options = {}, owner) {
  const count = options.count ?? 0;
  check(
    !options.finish && Number.isInteger(count) && num(count, 0, 23),
    "There are no remaining arrivals",
  );
  check(owner == null || ownerOK(owner), "Choose courier 0 or 1");
  const owners = { ...options.owners };
  if (owner != null) owners[count + 1] = owner;
  else delete owners[count + 1];
  return { ...options, count: count + 1, owners, finish: false };
}

// Add a hypothetical order at the current point in the replay. Waiting one second
// after a closed batch prevents a new order from undoing a just-dispatched leg.
export function insert(ep, options = {}, spec = {}) {
  const { x, y, dueIn = 30, opensIn = 0, owner } = spec;
  const ctx = prepare(ep, options);
  check(!ctx.finish, "Start another replay before inserting a stop");
  check(owner == null || ownerOK(owner), "Choose courier 0 or 1");
  check(
    num(x, -50000, 50000) &&
      num(y, -50000, 50000) &&
      num(opensIn, 0, 10080) &&
      num(dueIn, 1, 10080) &&
      Math.round(dueIn * 60) > Math.round(opensIn * 60),
    "Invalid stop position or pickup window",
  );
  const extras = (options.extras ?? []).slice();
  check(
    extras.length < 24 && extras.every((j) => j.after <= ctx.count),
    "Discard later inserts before branching",
  );
  const id = 25 + extras.length;
  const release = ctx.horizon + Number(!ctx.batchOpen);
  const extra = {
    id,
    x,
    y,
    after: ctx.count,
    release,
    opens: release + Math.round(opensIn * 60),
    due: release + Math.round(dueIn * 60),
  };
  const owners = { ...options.owners };
  if (owner != null) owners[id] = owner;
  const next = { ...options, owners, extras: [...extras, extra] };
  prepare(ep, next);
  return next;
}

function difference(a, b, service = false) {
  const ref = new Map(b.legs.map((l) => [l.id, l]));
  const candidates = [];
  for (const leg of a.legs) {
    const other = ref.get(leg.id);
    if (
      service
        ? leg.late > 0 !== other.late > 0
        : leg.depart !== other.depart || leg.courier !== other.courier || leg.from !== other.from
    ) {
      candidates.push({
        id: leg.id,
        now: Math.min(leg.depart, other.depart),
        user: leg,
        reference: other,
      });
    }
  }
  return candidates.sort((x, y) => x.now - y.now || x.id - y.id)[0] ?? null;
}

export function compare(ep, options = {}) {
  const user = replay(ep, options);
  const result = { user, differences: {} };
  for (const policy of POLICIES) {
    const benchmark = replay(ep, { ...options, owners: {}, policy });
    result[policy] = benchmark;
    result.differences[policy] = {
      firstDifference: difference(user, benchmark),
      firstServiceDifference: difference(user, benchmark, true),
    };
  }
  return { ...result, ...result.differences.service_guard };
}

// Position along the schematic path. Waiting, unloading and pickup service consume real simulated time.
export function position(result, courier, time = result.now) {
  check(ownerOK(courier) && Number.isFinite(time), "Invalid courier or time");
  const { points } = result;
  const here = (id, status, job = null) => ({
    x: points[id][0],
    y: points[id][1],
    status,
    id: job,
  });
  const along = (from, to, begin, end, job) => {
    const fraction = end === begin ? 1 : Math.min(1, Math.max(0, (time - begin) / (end - begin)));
    const [a, b] = points[from],
      [x, y] = points[to];
    return { x: a + (x - a) * fraction, y: b + (y - b) * fraction, status: "driving", id: job };
  };
  let at = 0;
  for (const leg of result.routes[courier]) {
    if (time < leg.depart || !leg.committed) return here(at, "idle");
    if (time >= leg.finish) {
      at = leg.id;
      continue;
    }
    if (leg.viaDepot) {
      if (time < leg.depotAt) return along(at, 0, leg.depart, leg.depotAt, leg.id);
      if (time < leg.depotAt + leg.unload) return here(0, "unloading", leg.id);
      at = 0;
    }
    if (time < leg.arrive)
      return along(
        at,
        leg.id,
        leg.arrive - (leg.viaDepot ? leg.drive - (leg.depotAt - leg.depart) : leg.drive),
        leg.arrive,
        leg.id,
      );
    return here(leg.id, time < leg.start ? "waiting" : "service", leg.id);
  }
  return here(at, "idle");
}

export function alerts(panel, city = "all", policy = "service_guard") {
  check(city === "all" || Object.hasOwn(CITIES, city), "Invalid city");
  check(["due", "service_guard", "window", "none"].includes(policy), "Invalid archived alert rule");
  const rows = [];
  for (const ep of panel) {
    if (city !== "all" && ep.city !== city) continue;
    for (const job of ep.jobs) {
      const a = ep.archive[job.id - 1];
      if (a.recorded === null) continue;
      const late = a.recorded > job.due,
        flag = policy === "none" ? false : a[policy];
      const outcome = late ? (flag ? "hit" : "miss") : flag ? "false_alert" : "correct";
      rows.push({
        episode: ep.id,
        city: ep.city,
        day: ep.day,
        id: job.id,
        start: ep.start,
        release: job.release,
        due: job.due,
        recorded: a.recorded,
        late,
        flag,
        outcome,
        cutoff: ep.cutoff,
        reference: ep.reference,
      });
    }
  }
  const jobs = rows.length,
    observed = rows.filter((r) => r.late).length,
    flagged = rows.filter((r) => r.flag).length;
  const hits = rows.filter((r) => r.late && r.flag).length,
    misses = observed - hits,
    falseAlerts = flagged - hits;
  return {
    city,
    policy,
    speed: 18,
    jobs,
    observed,
    flagged,
    hits,
    falseAlerts,
    misses,
    correct: jobs - hits - misses - falseAlerts,
    precision: flagged ? hits / flagged : null,
    recall: observed ? hits / observed : null,
    rows,
  };
}
