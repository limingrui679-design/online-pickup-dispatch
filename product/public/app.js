import {
  start,
  $,
  all,
  e,
  f,
  pct,
  delta,
  sum,
  clamp,
  valid,
  num,
  b,
  sel,
  inp,
  seg,
  stats,
  table,
  bar,
  svg,
  chart,
  intro,
  get,
  toast,
  download,
} from "./studio.js";

import {
  loadPanel,
  replay,
  compare,
  step,
  insert,
  position,
  alerts,
  CITIES,
  POLICIES,
} from "./pickup.js";
const pan = await loadPanel(),
  colors = ["#006968", "#9d411c"],
  names = {
    service_guard: "Service guard",
    due: "Deadline first",
    rolling: "Rolling route",
    distance_choice: "Shorter route",
  };
const startRun = {
    count: 8,
    speed: 18,
    policy: "service_guard",
    owners: {},
    extras: [],
    finish: false,
  },
  ep = (s) => pan.find((x) => x.id === s.ep),
  clock = (r, t) => {
    let v = r.start + Math.floor(t),
      n = (i) => String(i).padStart(2, "0");
    return (
      n(Math.floor(v / 3600) % 24) + ":" + n(Math.floor(v / 60) % 60) + (v >= 86400 ? " +1d" : "")
    );
  };
function projection(r) {
  const x = Object.values(r.points).map((p) => p[0]),
    y = Object.values(r.points).map((p) => p[1]),
    xm = (Math.max(...x) + Math.min(...x)) / 2,
    ym = (Math.max(...y) + Math.min(...y)) / 2,
    z = Math.min(
      600 / Math.max(4000, Math.max(...x) - Math.min(...x)),
      310 / Math.max(2800, Math.max(...y) - Math.min(...y)),
    );
  return {
    pos: ([u, v]) => [340 + (u - xm) * z, 192 - (v - ym) * z],
    invert: (a, b) => [Math.round((a - 340) / z + xm), Math.round((192 - b) / z + ym)],
  };
}
// Route geometry is immutable. Only the callouts move, with leaders back to the true stops.
function placeLabel(used, x, y) {
  let best,
    distance = Infinity;
  const valid = (u, v) =>
    u >= 22 &&
    u <= 658 &&
    v >= 22 &&
    v <= 362 &&
    used.every(([a, b]) => Math.hypot(a - u, b - v) >= 38);
  if (valid(x, y)) best = [x, y];
  else
    for (let v = 24; v <= 360; v += 12)
      for (let u = 24; u <= 656; u += 12) {
        const d = (u - x) ** 2 + (v - y) ** 2;
        if (d < distance && valid(u, v)) {
          best = [u, v];
          distance = d;
        }
      }
  used.push(best || [x, y]);
  return used[used.length - 1];
}
function stopLabels(r) {
  const { pos } = projection(r);
  const [a, b] = pos(r.points[0]);
  const used = [
    [a, b],
    [a, b + 24],
  ];
  const stops = r.legs.map((l) => {
    const [x, y] = pos(r.points[l.id]),
      [u, v] = placeLabel(used, x, y);
    return { l, x, y, u, v };
  });
  return { used, stops };
}
function leader(x, y, u, v, color) {
  return x === u && y === v
    ? ""
    : `<path d="M${x} ${y}L${u} ${v}" stroke="${color}" stroke-width="1.8" fill="none"/><circle cx="${x}" cy="${y}" r="4" fill="${color}"/>`;
}
const cursor = (r, t) => {
  const { used } = stopLabels(r),
    { pos } = projection(r);
  return [0, 1]
    .map((i) => {
      const p = position(r, i, t),
        [x, y] = pos([p.x, p.y]),
        [u, v] = placeLabel(used, x, y);
      return `<g pointer-events="none">${leader(x, y, u, v, colors[i])}<g transform="translate(${u} ${v})"><rect x="-16" y="-16" width="32" height="32" rx="6" fill="${colors[i]}"/><text y="7" style="fill:white">${"AB"[i]}</text><title>${p.status}</title></g></g>`;
    })
    .join("");
};

function map(r) {
  const { stops } = stopLabels(r);
  const { pos } = projection(r),
    point = (i) => pos(r.points[i]).join(","),
    depot = pos(r.points[0]);
  return svg(
    680,
    384,
    `<defs><pattern id="grid" width="28" height="28" patternUnits="userSpaceOnUse"><path d="M0 28V0H28" fill="none" stroke="#d8dbcb"/></pattern></defs><rect width="680" height="384" fill="url(#grid)"/>` +
      r.legs
        .map(
          (l) =>
            `<polyline points="${point(l.from)} ${l.viaDepot ? point(0) : ""} ${point(l.id)}" fill="none" stroke="${colors[l.courier]}" stroke-width="3.1" stroke-dasharray="${l.committed ? "none" : "6 5"}" opacity=".74"/>`,
        )
        .join("") +
      `<rect x="${depot[0] - 8}" y="${depot[1] - 8}" width="16" height="16" fill="#162f31"/><text x="${depot[0]}" y="${depot[1] + 25}">Hub</text>` +
      stops.map(({ l, x, y, u, v }) => leader(x, y, u, v, colors[l.courier])).join("") +
      stops
        .map(({ l, u: x, v: y }) => {
          return `<g data-stop-id="${l.id}" transform="translate(${x} ${y})"><circle r="16" fill="${l.late ? "#f9c2b2" : "#fff"}" stroke="${colors[l.courier]}" stroke-width="2.2"/><text y="7">${l.id}</text><title>Stop ${l.id} · ${clock(r, l.finish)} · ${l.late ? "late" : "on time"}</title></g>`;
        })
        .join("") +
      '<g id="moving">' +
      cursor(r, r.now) +
      "</g>",
    "Reconstructed coordinates, straight segments show route order. Courier A in teal and B in brown.",
  );
}
function controls(s) {
  return `<div class="filters">${sel("City", "city", ep(s).city, Object.entries(CITIES))}${sel(
    "Archive day",
    "ep",
    s.ep,
    pan.filter((t) => t.city === ep(s).city).map((x) => [x.id, x.day]),
  )}${sel("Dispatch rule", "policy", s.policy, Object.entries(names))}${seg("Speed · km/h", "speed", s.speed, [12, 18, 24])}</div>`;
}
function desk(s) {
  const r = replay(ep(s), s),
    m = r.metrics,
    full = s.finish;
  return {
    html: `<div class="apart"><div><span class="eyebrow">${CITIES[r.city]} · ${r.day} · ${full ? "Day complete" : "Arrival " + r.count + " / 24"}</span><h1>Pickup dispatch</h1></div><div class="row">${b("Restart day", "restart") + (!full ? b("Finish day", "finish", "", "primary") : b("Compare routes", "_tab", "compare", "primary"))}</div></div>${controls(s)}
 <div class="layout"><section class="panel scene"><div class="apart"><strong id="watch">${clock(r, r.now)}</strong><div class="row"><b>● A</b><b>● B</b>${b("Replay travel", "animate")}</div></div>
 <div id="route">${map(r)}</div>
 <div class="stop-key"><label>Inspect a stop<select id="inspect-stop"><option value="">All stops</option>${r.routes
   .flat()
   .map(
     (l) =>
       `<option value="${l.id}">${"AB"[l.courier]} · Stop ${l.id} · ${clock(r, l.finish)}</option>`,
   )
   .join("")}</select></label>
 <p role="status" id="stop-note">Choose a stop to see its courier, deadline and time left.</p></div><small>Relative coordinates · solid commitments, dashed plans. ${full ? "" : "Select an empty spot to add a stop."} Leader lines connect displaced labels to their true positions.</small>
 ${stats([
   ["Planned distance", f(m.metres / 1000, 2) + " km"],
   ["Late finishes", m.late + " / " + m.jobs],
   ["Completed", m.completed],
   ["Route changes", m.changes],
 ])}</section>
 <aside class="panel stack"><span class="eyebrow">${full ? "Simulation ended" : "Two couriers · six parcels each"}</span><h2>${full ? "Check the trade-off" : "Who takes the next job?"}</h2>
 ${
   full
     ? `<p>${m.onTime} pickups finished within their service windows. Cross-check the same arrivals with four unassisted policies.</p>${b("See alternatives", "_tab", "compare", "primary")}`
     : `<p>Lock a courier or let the planner choose. Each arrival can change future stops. A dispatched leg stays fixed.</p>
 ${seg("Assignment", "owner", s.owner, [
   ["auto", "Planner"],
   ["0", "A"],
   ["1", "B"],
 ])}${b(r.count === 24 ? "All orders received" : "Accept next order", "next", "", "primary", r.count === 24 ? "disabled" : "")}
 ${r.batchOpen ? "<small>Simultaneous arrivals are still coming in. The next assignments are provisional.</small>" : ""}
 <form id="insert" class="stack"><h3>Add a what-if stop</h3><div class="two">${[
   ["x", "X metres", s.x],
   ["y", "Y metres", s.y],
   ["opens", "Opens in min", 0],
   ["due", "Due in min", 30],
 ]
   .map(
     ([k, t, v], i) =>
       `<label>${t}<input type="number" id="${k}" value="${v}" min="${i < 2 ? -50000 : i === 2 ? 0 : 1}" max="${i < 2 ? 50000 : 10080}" required></label>`,
   )
   .join("")}</div><button type="submit">Insert stop · ${s.extras.length} added</button></form>`
 }</aside></div>
 <section class="panel stack"><h2>Stop sequence</h2>${table(
   ["Courier", "Stop", "From", "Travel", "Window closes", "Completion", "Slack min", "Status"],
   r.routes
     .flat()
     .map((l) => [
       "AB"[l.courier],
       l.id + (l.id > 24 ? " · inserted" : ""),
       l.viaDepot ? "Via hub" : l.from || "Hub",
       f(l.metres) + " m",
       clock(r, l.due),
       clock(r, l.finish),
       delta(l.slack / 60, 1),
       l.status + (l.manual ? " · assigned" : ""),
     ]),
 )}<small>Every pickup takes four minutes. Unloading after six pickups takes three minutes. Only stops added on the schematic use straight-line distances.</small></section>`,
    label: r.id + " / " + s.policy,
    metrics: {
      Day: r.id,
      Rule: s.policy,
      Arrivals: r.count,
      Inserted: s.extras.length,
      "Distance km": f(m.metres / 1000, 3),
      Late: m.late,
      Done: m.completed,
    },
    report: r,
  };
}
function comparison(s) {
  const c = compare(ep(s), s),
    keys = ["user", ...POLICIES],
    m = c.user.metrics,
    d = c.due.metrics;
  return {
    html:
      intro(
        CITIES[ep(s).city] + " · " + ep(s).day,
        "How much distance buys one more on-time pickup?",
        "Compare the same arrivals, inserted stops and vehicle speed. Only your plan carries manual assignments. Edit a rule to branch the replay.",
      ) +
      controls(s) +
      `<div class="stack"><div class="panel stack">
 <div class="apart"><h2>${s.finish ? "Full day" : s.count + " of 24 orders in view"}</h2>${s.finish ? b("Start over", "restart") : b("Finish day", "finish", "", "primary")}</div>
 ${keys.map((k) => bar(names[k] || "Your plan", c[k].metrics.metres, Math.max(...keys.map((k) => c[k].metrics.metres)), f(c[k].metrics.metres / 1000, 3) + " km", k === "user" ? "#a94622" : "#006968")).join("")}
 <p>Against deadline-first, your plan changes distance by <b>${delta((m.metres - d.metres) / 1000, 3)} km</b> and late finishes by <b>${delta(m.late - d.late)}</b>. ${m.late !== d.late ? "That is " + f(Math.abs((m.metres - d.metres) / 1000 / (m.late - d.late)), 2) + " km per changed late count." : ""}</p>
 ${table(
   ["Policy", "On time", "Late", "Late minutes", "Changes", "Penalty score"],
   keys.map((k) => {
     const x = c[k].metrics;
     return [names[k] || "Your plan", x.onTime, x.late, f(x.tardy / 60, 1), x.changes, f(x.score)];
   }),
 )}<small>Penalty score = drive seconds + 4 × late seconds + 1,800 per late pickup. Lower is better.</small></div>
 <section class="panel stack"><h2>Decision log</h2>${table(
   ["At", "Visible", "Deadline km", "Rolling km", "Selected", "Reason"],
   c.user.decisions.map((x) => [
     clock(c.user, x.now),
     x.visible.length,
     f(x.dueMetres / 1000, 2),
     f(x.rollingMetres / 1000, 2),
     x.selected,
     e(x.reason).replaceAll("_", " "),
   ]),
   "tall",
 )}</section></div>`,
    label: c.user.id + " · " + s.speed,
    metrics: {
      Day: c.user.id,
      Rule: s.policy,
      Late: m.late,
      "Deadline late": d.late,
      "Distance Δ km": delta((m.metres - d.metres) / 1000, 3),
    },
    report: c,
  };
}
function field(s) {
  const a = alerts(pan, s.place, s.alert),
    subset = a.rows.filter((x) =>
      s.flag === "miss"
        ? x.late && !x.flag
        : s.flag === "false"
          ? x.flag && !x.late
          : x.flag && x.late,
    );
  return {
    html:
      intro(
        "Field audit · 180 days · five cities",
        "Which risks were real?",
        "Treat simulated late finishes as flags and compare them against recorded completions. This archive uses 18 km/h throughout and excludes your changes.",
      ) +
      `<div class="stack panel">
 <div class="apart">${
   sel("Archive", "place", s.place, [["all", "All cities"], ...Object.entries(CITIES)]) +
   sel("Flag rule", "alert", s.alert, [
     ["service_guard", "Service guard"],
     ["due", "Deadline first"],
     ["window", "Window rule"],
     ["none", "Flag none"],
   ])
 }</div>
 ${stats([
   ["Recorded late", f(a.observed), "of " + f(a.jobs)],
   ["Flagged", f(a.flagged), a.hits + " correct"],
   ["Precision", a.precision == null ? "—" : pct(a.precision, 2)],
   ["Recall", a.observed ? pct(a.recall, 2) : "—"],
 ])}
 ${seg("Inspect individual stops", "flag", s.flag, [
   ["miss", a.misses + " missed"],
   ["false", a.falseAlerts + " false alerts"],
   ["hit", a.hits + " hits"],
 ])}
 ${table(
   ["Day", "Stop", "Due", "Recorded finish", "Flagged?", "Late?"],
   subset.map((x) => [
     b(x.episode, "open", x.episode, "quiet"),
     x.id,
     clock(x, x.due),
     clock(x, x.recorded),
     x.flag ? "Yes" : "No",
     x.late ? "Yes" : "No",
   ]),
   "tall",
 )}
 <small>Select a day to replay it using the dispatch rule. Window-only and no-flag checks open with the service guard.</small></div>`,
    label: s.place + " / " + s.alert,
    metrics: {
      City: s.place,
      Flagged: a.flagged,
      Observed: a.observed,
      Hits: a.hits,
      Missed: a.misses,
    },
    report: a,
  };
}
let timer;
const defaults = {
  tab: "dispatch",
  ep: "cq-09-23",
  owner: "auto",
  x: 950,
  y: 900,
  place: "all",
  alert: "service_guard",
  flag: "miss",
  ...startRun,
};
// Validate the complete public scenario before restoring a link.
function canRestore(s, int, object) {
  if (
    !pan.some((t) => t.id === s.ep) ||
    !["auto", "0", "1"].includes(s.owner) ||
    !int(s.x, -50000, 50000) ||
    !int(s.y, -50000, 50000) ||
    !["all", ...Object.keys(CITIES)].includes(s.place) ||
    !["service_guard", "due", "window", "none"].includes(s.alert) ||
    !["miss", "false", "hit"].includes(s.flag)
  )
    return false;
  if (
    !int(s.count, 8, 24) ||
    ![12, 18, 24].includes(s.speed) ||
    !Object.hasOwn(names, s.policy) ||
    typeof s.finish !== "boolean" ||
    !object(s.owners) ||
    !Array.isArray(s.extras) ||
    s.extras.length !== 0
  )
    return false;
  replay(ep(s), s);
  return true;
}
start({
  canRestore,
  brand: "Pickup Dispatch",
  icon: svg(
    34,
    34,
    '<path d="M6 8H27V25H9" stroke="#006968" stroke-width="4" fill="none"/><circle cx="6" cy="8" r="5" fill="#a94622"/><circle cx="8" cy="25" r="5" fill="#006968"/>',
    "Paths",
  ),
  tabs: [
    ["dispatch", "Dispatch"],
    ["compare", "Trade-offs"],
    ["field", "Field audit"],
  ],
  defaults,
  sources:
    '<p>LaDe historical orders, five cities and 180 day sequences. Map coordinates are reconstructed in metres and have no geographic bearing. Recorded pairs use the supplied distance matrix. Travel, courier behavior and additional jobs are simulated.</p><div class="row"><a href="pickup-source.json">Source versions</a><a href="pickup-notice.txt">Data notes</a><a href="pickup-data-license.txt">Data terms</a><a href="pickup-license.txt">Code license</a></div>',
  method:
    "Online replay using arrival prefixes, historic matrices and two simulated couriers. Field labels are a separate archived validation.",
  render(s) {
    clearTimeout(timer);
    return s.tab === "dispatch" ? desk(s) : s.tab === "compare" ? comparison(s) : field(s);
  },
  ready(s, go) {
    const picker = $("#inspect-stop");
    if (!picker) return;
    const legs = replay(ep(s), s);
    const read = () => {
      const l = legs.legs.find((t) => String(t.id) === picker.value);
      for (const mark of all("[data-stop-id]"))
        mark.classList.toggle("stop-selected", Boolean(l) && mark.dataset.stopId === picker.value);
      $("#stop-note").textContent = l
        ? `Courier ${"AB"[l.courier]} · Stop ${l.id}. Due ${clock(legs, l.due)}. Finish ${clock(legs, l.finish)} · ${f(Math.abs(l.slack) / 60, 1)} min ${l.late ? "late" : "to spare"}.`
        : "Choose a stop to see its courier, deadline and time left.";
    };
    picker.onchange = read;
    $("#route svg").onclick = (ev) => {
      const mark = ev.target.closest("[data-stop-id]");
      if (mark) {
        picker.value = mark.dataset.stopId;
        read();
        return;
      }
      if (!$("#insert")) return;

      let p = new DOMPoint(ev.clientX, ev.clientY).matrixTransform(
          ev.currentTarget.getScreenCTM().inverse(),
        ),
        [x, y] = projection(replay(ep(s), s)).invert(p.x, p.y);
      $("#x").value = x;
      $("#y").value = y;
      toast("New location ready. Choose a deadline and insert the stop.");
    };
    if (!$("#insert")) return;
    $("#insert").onsubmit = (ev) => {
      ev.preventDefault();
      go("add", {
        x: +$("#x").value,
        y: +$("#y").value,
        dueIn: +$("#due").value,
        opensIn: +$("#opens").value,
      });
    };
  },
  act(s, k, v) {
    let newOpts,
      t = ep(s),
      o = s.owner === "auto" ? undefined : +s.owner;
    if (k === "animate") {
      let r = replay(t, s),
        i = 0;
      clearTimeout(timer);
      const animate = () => {
        if (!$("#moving")) return;
        let time = (r.now * i) / 120;
        $("#moving").innerHTML = cursor(r, time);
        $("#watch").textContent = clock(r, time);
        if (++i <= 120) timer = setTimeout(animate, 42);
      };
      animate();
      return false;
    }
    if (k === "next") newOpts = step(t, s, o);
    else if (k === "add") {
      newOpts = insert(t, s, { ...v, owner: o });
      s.x = v.x;
      s.y = v.y;
    } else if (k === "finish") {
      s.finish = true;
      s.count = 24;
    } else if (["city", "ep", "restart", "open"].includes(k)) {
      Object.assign(s, { count: 8, extras: [], owners: {}, owner: "auto", finish: false });
      if (k !== "restart") s.ep = k === "city" ? pan.find((x) => x.city === v).id : v;
      if (k === "open") {
        s.speed = 18;
        s.policy = s.alert === "due" ? "due" : "service_guard";
        s.finish = true;
        s.count = 24;
        s.tab = "dispatch";
        return "top";
      }
    } else s[k] = k === "speed" ? +v : v;
    if (newOpts) Object.assign(s, newOpts);
  },
});
