import nextTest from "./extension.js";
// Read-only study. A link encodes only a slice and a reference row.
// Public study data is independent of any notes or live workspace inputs.
const spec = {
  title: "Should pickup alerts share a daily budget?",
  answer:
    "Across 69,719 arrivals, hourly risk alerts caught 95 of 781 late pickups. Pooling the same daily cap caught 89. The paired weekly resampling range for pooling was -19 to +7 hits, including zero.",
  metric: "Late pickups flagged (orders)",
  unit: "",
  digits: 0,
  method:
    "Fit on July 1–August 24, then replay September–October releases in five cities. At each arrival, compare its score to the estimated value of saving one review. Reserve two slots per hour or pool 20 per city-day. Full roster ranks all daily scores in hindsight, without outcomes.",
  boundary:
    "These are the first 24 eligible orders in each daytime hour. Alert counts vary under the same daily cap. A correct flag does not establish that a delay could have been prevented.",
  source: "Cainiao AI · LaDe-P · five published city files",
  sourceUrl: "https://huggingface.co/datasets/Cainiao-AI/LaDe-P",
  tag: "69,719 arrivals",
  teaser: "Did pooling the daily alert budget catch more late pickups?",
  action: "Replay limits",
  filter: "Capacity or cohort",
  accent: "#005749",
  tint: "#e1f2ec",
  reading:
    "A daily cap limits alerts. The number actually used can differ. The full roster sees the rest of the day and is only a retrospective comparator.",
  key: "pickup",
  code: "https://github.com/limingrui679-design/online-pickup-dispatch/tree/main/product/validation/replication",
  views: [
    {
      name: "20 per city-day",
      rows: [
        ["First two per hour", 63, "6,033 alerts · 1.04% precision"],
        ["Risk · two per hour", 95, "6,018 alerts · 1.58% precision"],
        ["Urgency · daily pool", 61, "6,038 alerts · 1.01% precision"],
        ["Risk · daily pool", 89, "6,050 alerts · 1.47% precision"],
        ["Full roster · risk", 89, "6,100 alerts · 1.46% precision"],
      ],
      note: "69,719 orders · 781 late · up to 20 alerts per city-day. A daily cap limits alerts. The number actually used can differ. The full roster sees the rest of the day and is only a retrospective comparator.",
    },
    {
      name: "10 per city-day",
      rows: [
        ["First one per hour", 27, "3,031 alerts · 0.89% precision"],
        ["Risk · one per hour", 50, "3,027 alerts · 1.65% precision"],
        ["Urgency · daily pool", 31, "3,028 alerts · 1.02% precision"],
        ["Risk · daily pool", 45, "3,026 alerts · 1.49% precision"],
        ["Full roster · risk", 43, "3,050 alerts · 1.41% precision"],
      ],
      note: "69,719 orders · 781 late · up to 10 alerts per city-day. A daily cap limits alerts. The number actually used can differ. The full roster sees the rest of the day and is only a retrospective comparator.",
    },
    {
      name: "30 per city-day",
      rows: [
        ["First three per hour", 99, "9,010 alerts · 1.10% precision"],
        ["Risk · three per hour", 134, "8,977 alerts · 1.49% precision"],
        ["Urgency · daily pool", 95, "9,083 alerts · 1.05% precision"],
        ["Risk · daily pool", 125, "9,077 alerts · 1.38% precision"],
        ["Full roster · risk", 132, "9,150 alerts · 1.44% precision"],
      ],
      note: "69,719 orders · 781 late · up to 30 alerts per city-day. A daily cap limits alerts. The number actually used can differ. The full roster sees the rest of the day and is only a retrospective comparator.",
    },
    {
      name: "City · CQ",
      rows: [
        ["First two per hour", 17, "1,220 alerts · 1.39% precision"],
        ["Risk · two per hour", 27, "1,217 alerts · 2.22% precision"],
        ["Urgency · daily pool", 11, "1,188 alerts · 0.93% precision"],
        ["Risk · daily pool", 28, "1,216 alerts · 2.30% precision"],
        ["Full roster · risk", 27, "1,220 alerts · 2.21% precision"],
      ],
      note: "14,512 orders · 237 late · up to 20 alerts per city-day. A daily cap limits alerts. The number actually used can differ. The full roster sees the rest of the day and is only a retrospective comparator.",
    },
    {
      name: "City · HZ",
      rows: [
        ["First two per hour", 17, "1,220 alerts · 1.39% precision"],
        ["Risk · two per hour", 34, "1,219 alerts · 2.79% precision"],
        ["Urgency · daily pool", 16, "1,218 alerts · 1.31% precision"],
        ["Risk · daily pool", 27, "1,215 alerts · 2.22% precision"],
        ["Full roster · risk", 25, "1,220 alerts · 2.05% precision"],
      ],
      note: "14,622 orders · 250 late · up to 20 alerts per city-day. A daily cap limits alerts. The number actually used can differ. The full roster sees the rest of the day and is only a retrospective comparator.",
    },
    {
      name: "City · JL",
      rows: [
        ["First two per hour", 1, "1,174 alerts · 0.09% precision"],
        ["Risk · two per hour", 5, "1,174 alerts · 0.43% precision"],
        ["Urgency · daily pool", 3, "1,220 alerts · 0.25% precision"],
        ["Risk · daily pool", 4, "1,220 alerts · 0.33% precision"],
        ["Full roster · risk", 4, "1,220 alerts · 0.33% precision"],
      ],
      note: "13,273 orders · 17 late · up to 20 alerts per city-day. A daily cap limits alerts. The number actually used can differ. The full roster sees the rest of the day and is only a retrospective comparator.",
    },
    {
      name: "City · SH",
      rows: [
        ["First two per hour", 22, "1,220 alerts · 1.80% precision"],
        ["Risk · two per hour", 20, "1,212 alerts · 1.65% precision"],
        ["Urgency · daily pool", 28, "1,204 alerts · 2.33% precision"],
        ["Risk · daily pool", 21, "1,204 alerts · 1.74% precision"],
        ["Full roster · risk", 22, "1,220 alerts · 1.80% precision"],
      ],
      note: "13,947 orders · 227 late · up to 20 alerts per city-day. A daily cap limits alerts. The number actually used can differ. The full roster sees the rest of the day and is only a retrospective comparator.",
    },
    {
      name: "City · YT",
      rows: [
        ["First two per hour", 6, "1,199 alerts · 0.50% precision"],
        ["Risk · two per hour", 9, "1,196 alerts · 0.75% precision"],
        ["Urgency · daily pool", 3, "1,208 alerts · 0.25% precision"],
        ["Risk · daily pool", 9, "1,195 alerts · 0.75% precision"],
        ["Full roster · risk", 11, "1,220 alerts · 0.90% precision"],
      ],
      note: "13,365 orders · 50 late · up to 20 alerts per city-day. A daily cap limits alerts. The number actually used can differ. The full roster sees the rest of the day and is only a retrospective comparator.",
    },
    {
      name: "September",
      rows: [
        ["First two per hour", 45, "2,968 alerts · 1.52% precision"],
        ["Risk · two per hour", 48, "2,957 alerts · 1.62% precision"],
        ["Urgency · daily pool", 37, "2,964 alerts · 1.25% precision"],
        ["Risk · daily pool", 46, "2,966 alerts · 1.55% precision"],
        ["Full roster · risk", 44, "3,000 alerts · 1.47% precision"],
      ],
      note: "34,174 orders · 406 late · up to 20 alerts per city-day. A daily cap limits alerts. The number actually used can differ. The full roster sees the rest of the day and is only a retrospective comparator.",
    },
    {
      name: "October",
      rows: [
        ["First two per hour", 18, "3,065 alerts · 0.59% precision"],
        ["Risk · two per hour", 47, "3,061 alerts · 1.53% precision"],
        ["Urgency · daily pool", 24, "3,074 alerts · 0.78% precision"],
        ["Risk · daily pool", 43, "3,084 alerts · 1.39% precision"],
        ["Full roster · risk", 45, "3,100 alerts · 1.45% precision"],
      ],
      note: "35,545 orders · 375 late · up to 20 alerts per city-day. A daily cap limits alerts. The number actually used can differ. The full roster sees the rest of the day and is only a retrospective comparator.",
    },
  ],
};
const guide = {
  label: "Compare equal daily limits",
  actions: [
    [1, 1, "10 alerts"],
    [0, 1, "20 alerts"],
    [2, 1, "30 alerts"],
    [8, 1, "September"],
    [9, 1, "October"],
  ],
  data: null,
  groups: [
    ["Daily limits", 0, 3],
    ["Cities", 3, 8],
    ["Months", 8, 10],
  ],
};

function explorer(spec, guide, route) {
  let digits = spec.digits;
  const enc = (s) =>
    String(s).replace(
      /[&<>"']/g,
      (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
    );
  const num = (v, d = digits) =>
    v
      .toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d })
      .replace(/^-/, "−");
  const signed = (x) => (x > 0 ? "+" : "") + num(x) + (unit === "%" ? " pp" : unit);
  let unit = spec.unit,
    metric = spec.metric;
  const value = (v) => num(v) + unit;
  const dom = (root, q) => root.querySelector(q);
  const viewUrl = (a, b) => {
    const u = new URL(location.pathname, location.origin);
    u.searchParams.set(route, a + "." + b);
    return u;
  };
  function chart(rows, reference, width, standalone = false, slice = "") {
    const narrow = width < 600,
      left = narrow ? 9 : Math.max(182, Math.min(245, width * 0.26));
    const right = narrow ? width - 10 : width - 108;
    const W = right - left;
    const spans = rows.some((r) => r[3]);
    const values = rows.flatMap((r) => [r[1], ...(r[3] || [])]);
    const lo = Math.min(0, ...values),
      hi = Math.max(0, ...values);
    const x = (v) => left + (W * (v - lo)) / (hi - lo || 1);
    const zero = x(0);
    const stack =
      narrow && rows.some(([label, n]) => (label.length + value(n).length) * 7.7 + 25 > width);
    const step = stack ? 95 : narrow ? 78 : 59,
      header = standalone ? 115 : 0;
    const H = header + step * rows.length + 29 + (standalone ? 70 : 0);
    const ink = "#122635",
      accent = spec.accent;
    const text = (x, y, s, sz, weight = 500, anchor = "start", color = ink) =>
      `<text x="${x}" y="${y}" font-size="${sz}" font-weight="${weight}" text-anchor="${anchor}" fill="${color}">${enc(s)}</text>`;
    const line = (a, b, c, d, color, stroke = 1, dash = "") =>
      `<line x1="${a}" y1="${b}" x2="${c}" y2="${d}" stroke="${color}" stroke-width="${stroke}" stroke-dasharray="${dash}"/>`;
    const pieces = [
      `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${H}" width="${width}" height="${H}" role="img" aria-label="${enc(metric + ". " + slice + ". " + rows.map((r) => r[0] + " " + value(r[1]) + (r[3] ? " interval " + r[3].map((v) => num(v)).join(" to ") : "")).join(". "))}" font-family="Arial, sans-serif"><rect width="100%" height="100%" fill="white"/>`,
    ];
    if (standalone)
      pieces.push(
        text(12, 32, spec.title, 23, 700),
        text(12, 63, metric + "   /   " + slice, 17, 600),
        text(
          12,
          90,
          (spans ? "Whiskers show 95% intervals. " : "") +
            "Diamond marks the reference. Bars start at zero.",
          15,
        ),
      );
    rows.forEach((row, i) => {
      const [name, v, , ci] = row;
      const top = header + i * step,
        y = top + (stack ? 64 : narrow ? 47 : 29),
        at = x(v);
      const col = i === reference ? ink : accent;
      if (i === reference)
        pieces.push(
          `<rect x="0" y="${top + 2}" width="100%" height="${step - 4}" rx="6" fill="#edf3f6"/>`,
        );
      const ty = narrow ? top + 23 : y + 5;
      pieces.push(
        text(9, ty, name, narrow ? 13 : 14, i === reference ? 700 : 500),
        text(width - 9, stack ? ty + 18 : ty, value(v), narrow ? 13 : 15, 700, "end", col),
        line(left, y, right, y, "#ced9dd", 2),
        line(zero, y - 15, zero, y + 15, "#5d6c76", 1.1),
        line(zero, y, at, y, col, ci ? 7 : 11),
      );
      if (ci)
        pieces.push(
          line(x(ci[0]), y, x(ci[1]), y, ink, 1.7),
          ...ci.map((v) => line(x(v), y - 7, x(v), y + 7, ink, 1.8)),
        );
      pieces.push(
        i === reference
          ? `<path d="M${at} ${y - 8} l8 8 -8 8 -8 -8Z" stroke="white" stroke-width="1.5" fill="${col}"/>`
          : `<circle cx="${at}" cy="${y}" r="5.8" stroke="white" stroke-width="1.6" fill="${col}"/>`,
      );
    });
    const lowEnd = H - (standalone ? 70 : 0);
    const ticks = [
      [lo, left, "start"],
      [hi, right, "end"],
    ];
    if (lo < 0 && hi > 0 && Math.min(zero - left, right - zero) > 80)
      ticks.push([0, zero, "middle"]);
    for (const [v, at, a] of ticks)
      pieces.push(text(at, lowEnd - 8, num(v, v === 0 ? 0 : digits), 12, 600, a, "#485866"));
    if (standalone)
      pieces.push(text(12, lowEnd + 24, spec.source, 15), text(12, lowEnd + 49, spec.code, 14));
    return pieces.join("") + "</svg>";
  }
  function download(name, type, data) {
    const u = URL.createObjectURL(new Blob([data], { type })),
      a = document.createElement("a");
    a.href = u;
    a.download = spec.key + (route === "test" ? "-test-" : "-") + name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(u), 2000);
  }
  function mount(origin, idx = 0, ref = 0) {
    if (document.querySelector("dialog[open]")) return;
    const d = document.createElement("dialog");
    d.id = "replica";
    d.dataset.studyRoute = route;
    d.setAttribute("aria-labelledby", "replica-title");
    d.style.setProperty("--rp", spec.accent);
    document.body.append(d);
    const options = (labels) =>
      labels.map((v, i) => `<option value="${i}">${enc(v)}</option>`).join("");
    const viewOptions = guide.groups.length
      ? guide.groups
          .map(
            ([label, from, to]) =>
              `<optgroup label="${enc(label)}">${spec.views
                .slice(from, to)
                .map((v, n) => `<option value="${n + from}">${enc(v.name)}</option>`)
                .join("")}</optgroup>`,
          )
          .join("")
      : options(spec.views.map((v) => v.name));
    d.innerHTML = `<div class="rp-head"><span>${enc(spec.tag)}</span><button type="button" data-rp="close" autofocus>Close <span aria-hidden="true">×</span></button></div>
 <div class="rp-body">
 <h2 id="replica-title">${enc(spec.title)}</h2><p class="rp-find">${enc(spec.answer)}</p>
 <div class="rp-jumps" role="group" aria-label="${enc(guide.label)}">
 <strong>${enc(guide.label)}</strong>
 ${guide.actions.map(([, , name], i) => `<button type="button" data-jump="${i}">${enc(name)}</button>`).join("")}</div>
 <div class="rp-tools">
 <label ${spec.views.length < 2 ? "hidden" : ""}>${enc(spec.filter)}<select data-rp="slice">${viewOptions}</select></label>
 <label>Compare against<select data-rp="ref"></select></label>
 <button data-rp="reset" type="button">Reset comparison</button>
 </div>
 <div class="rp-cue" role="status" aria-atomic="true"><strong></strong><span></span></div>
 <div class="rp-results">
 <section aria-labelledby="rp-caption"><h3 id="rp-caption">${enc(spec.metric)}</h3>
 <p class="rp-key"></p>
 <div data-rp="plot"></div><p class="rp-reading"></p><div class="rp-filings rp-links"></div></section>
 <section aria-labelledby="rp-caption2"><h3 id="rp-caption2">Difference from <span data-rp="base"></span></h3>
 <div data-rp="list"></div></section></div>
 <div class="rp-controls">
 <button type="button" data-rp="share">Copy comparison link</button>
 <button type="button" data-rp="image">Save chart (SVG)</button>
 <button type="button" data-rp="csv">Download CSV</button></div>
 <p role="status" class="rp-msg"></p>
 <div class="rp-context"><div><h3>How we tested it</h3><p>${enc(spec.method)}</p></div>
 <div><h3>Reading the result</h3><p>${enc(spec.boundary)}</p></div></div>
 <div class="rp-links"><a target="_blank" rel="noopener noreferrer" href="${enc(spec.sourceUrl)}">${enc(spec.source)} ↗</a>
 <a target="_blank" rel="noopener noreferrer" href="${enc(spec.code)}">Reproduce on GitHub ↗</a>
 <a href="${enc(new URL(route === "test" ? "extension.json" : "replication.json", import.meta.url).href)}" download="${spec.key}-results.json">Full results (JSON)</a></div></div>`;
    if (!guide.actions.length) {
      dom(d, ".rp-jumps").hidden = true;
      dom(d, ".rp-cue").hidden = true;
    }
    const el = (n) => dom(d, '[data-rp="' + n + '"]');
    const select = el("slice"),
      pick = el("ref"),
      plot = el("plot"),
      note = dom(d, ".rp-msg");
    let cur, rows;
    const draw = () => {
      if (plot.clientWidth > 0)
        plot.innerHTML = chart(rows, ref, plot.clientWidth, false, cur.name);
    };
    const fmt = (x, n) => (x > 0 ? "+" : "") + num(x, n);
    function describePair() {
      if (route === "test") return [cur.name, cur.note];

      const diff = rows[3][1] - rows[1][1],
        used = (i) => rows[i][2].split(" alerts")[0];
      return [
        cur.name + " · pooled minus hourly",
        fmt(diff, 0) +
          " late pickups flagged. Pooled used " +
          used(3) +
          " alerts, hourly used " +
          used(1) +
          ". Each uses only arrivals so far. The dispatch map is a separate simulation.",
      ];
    }
    const jumps = [...d.querySelectorAll("[data-jump]")];
    jumps.forEach(
      (b, i) =>
        (b.onclick = () => {
          const [slice, base] = guide.actions[i];
          update(slice, base);
        }),
    );
    function update(index, choice) {
      idx = index;
      cur = spec.views[idx];
      digits = cur.digits ?? spec.digits;
      rows = cur.rows;
      metric = cur.metric || spec.metric;
      unit = cur.unit ?? spec.unit;
      dom(d, "#rp-caption").textContent = metric;
      dom(d, ".rp-filings").innerHTML = (cur.filings || [])
        .map(
          ([name, url]) =>
            `<a href="${enc(url)}" target="_blank" rel="noopener noreferrer">${enc(name)} ↗</a>`,
        )
        .join(" ");

      ref = choice >= 0 && choice < rows.length ? choice : 0;
      select.value = String(idx);
      pick.innerHTML = options(rows.map((r) => r[0]));
      pick.value = String(ref);
      const [label, base] = rows[ref];
      const [headline, reading] = describePair();
      dom(d, ".rp-cue strong").textContent = headline;
      dom(d, ".rp-cue span").textContent = reading;
      jumps.forEach((b, i) => {
        const [slice, base] = guide.actions[i];
        b.setAttribute("aria-pressed", String(idx === slice && ref === base));
      });
      el("base").textContent = label;
      el("list").innerHTML = rows
        .map(
          ([name, v, hint], i) =>
            `<div class="rp-pair"><div><strong>${enc(name)}</strong><b>${i === ref ? "Reference" : enc(signed(v - base))}</b></div><span>${enc(hint)}</span></div>`,
        )
        .join("");
      dom(d, ".rp-key").textContent =
        cur.name +
        " · ◆ Reference" +
        (rows.some((r) => r[3]) ? " · Whiskers show 95% intervals" : "");
      dom(d, ".rp-reading").textContent = cur.note || spec.reading;
      note.textContent = "";
      draw();
      const u = new URL(location.href);
      u.searchParams.set(route, idx + "." + ref);
      history.replaceState(history.state, "", u);
      if (idx || ref) note.textContent = "Showing " + cur.name + " compared with " + label + ".";
    }
    function exportRows() {
      const csv = [
        [
          "Slice",
          "Measure",
          "Group",
          "Value",
          "Low 95%",
          "High 95%",
          "Reference",
          "Difference",
          "Difference unit",
          "Details",
          "Source",
        ],
        ...rows.map(([name, v, detail, ci]) => [
          cur.name,
          metric,
          name,
          v,
          ci?.[0],
          ci?.[1],
          rows[ref][0],
          +(v - rows[ref][1]).toFixed(9),
          unit === "%" ? "pp" : unit.trim(),
          detail,
          spec.sourceUrl,
        ]),
      ];
      return (
        csv
          .map((row) => row.map((v) => '"' + String(v ?? "").replaceAll('"', '""') + '"').join(","))
          .join("\r\n") + "\r\n"
      );
    }
    const prior = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    d.showModal();
    update(idx, ref);
    const observer = new ResizeObserver(draw);
    observer.observe(plot);
    select.onchange = () => update(Number(select.value), ref);
    pick.onchange = () => update(idx, Number(pick.value));
    el("reset").onclick = () => {
      update(0, 0);
      note.textContent = "Original comparison restored.";
    };
    el("close").onclick = () => d.close();
    d.onclose = () => {
      observer.disconnect();
      d.remove();
      document.body.style.overflow = prior;
      const u = new URL(location.href);
      u.searchParams.delete(route);
      history.replaceState(history.state, "", u);
      if (origin?.isConnected) origin.focus({ preventScroll: true });
    };
    el("share").onclick = async () => {
      const link = viewUrl(idx, ref).href;
      try {
        await navigator.clipboard.writeText(link);
        note.textContent = "Comparison link copied. Includes only this slice and reference.";
      } catch {
        note.textContent = "Copy this link · " + link;
      }
    };
    el("csv").onclick = () => {
      download("comparison.csv", "text/csv;charset=utf-8", exportRows());
      note.textContent = "Saved the comparison and its source.";
    };
    el("image").onclick = () => {
      download(
        "comparison.svg",
        "image/svg+xml;charset=utf-8",
        chart(rows, ref, 1160, true, cur.name),
      );
      note.textContent = "Saved the chart with labels and source.";
    };
  }

  return mount;
}
const emptyGuide = { groups: [], actions: [], label: "" };
function start() {
  const host = document.querySelector("#follow-up");
  if (!host || host.childElementCount) return;
  const latest = { ...nextTest, accent: spec.accent };
  host.style.setProperty("--rp", spec.accent);
  host.style.setProperty("--rp-bg", spec.tint);
  const group = document.createElement("div");
  group.className = "checks";
  group.setAttribute("role", "region");
  group.setAttribute("aria-label", "Explore the evidence");
  const tagline = document.createElement("span");
  tagline.className = "rp-tag";
  tagline.textContent = latest.tag;
  const claim = document.createElement("span");
  claim.className = "rp-topic";
  claim.textContent = latest.teaser;
  group.append(tagline, claim);
  const actions = document.createElement("div");
  actions.className = "check-actions";
  group.append(actions);
  host.append(group);
  function link(key, route, description, config) {
    const open = explorer(description, config, route);
    const button = document.createElement("button");
    button.type = "button";
    button.dataset[key] = "open";
    button.setAttribute("aria-haspopup", "dialog");
    button.textContent = description.action;
    button.title = description.title;
    button.onclick = () => open(button);
    actions.append(button);
    return () => {
      const m = new URL(location.href).searchParams.get(route)?.match(/^(\d{1,3})\.(\d{1,3})$/);
      if (!m || !description.views[Number(m[1])]?.rows[Number(m[2])]) return false;
      open(button, Number(m[1]), Number(m[2]));
      return true;
    };
  }
  const current = link("new", "test", latest, emptyGuide);
  const earlier = link("rp", "replica", spec, guide);
  function enter() {
    if (new URL(location.href).searchParams.has("study")) return;
    if (!current()) earlier();
  }
  if (document.readyState === "complete") enter();
  else window.addEventListener("load", enter, { once: true });
}
start();
