(async () => {
  "use strict";

  const panel = document.getElementById("new-evidence");
  const get = (id) => panel.querySelector("#" + id);
  const asText = (id, value) => {
    get(id).textContent = value;
  };
  function options(id, values) {
    get(id).replaceChildren(
      ...values.map((value) => {
        const item = document.createElement("option");
        const pair = Array.isArray(value) ? value : [value, value];
        [item.value, item.textContent] = pair;
        return item;
      }),
    );
  }
  function table(id, labels, rows) {
    const node = document.createElement("table");
    const heading = node.createTHead().insertRow();
    for (const label of labels) {
      const cell = document.createElement("th");
      cell.scope = "col";
      cell.textContent = label;
      heading.append(cell);
    }
    const body = node.createTBody();
    for (const row of rows) {
      const line = body.insertRow();
      for (const value of row) line.insertCell().textContent = value;
    }
    get(id).replaceChildren(node);
  }
  function plot(title, entries) {
    const area = get("ev-plot");
    const heading = document.createElement("h3");
    heading.textContent = title;
    const max = Math.max(...entries.map((r) => Math.abs(r[1])), 1e-12);
    area.replaceChildren(heading);
    for (const [label, n] of entries) {
      const line = document.createElement("div");
      line.className = "ev-bar";
      const text = document.createElement("span");
      text.textContent = label;
      const track = document.createElement("span");
      track.className = "ev-track";
      const fill = document.createElement("i");
      fill.style.width = (Math.abs(n) / max) * 100 + "%";
      fill.style.background = n < 0 ? "#a14d32" : "var(--ev-ink)";
      const value = document.createElement("b");
      value.textContent = Number(n.toFixed(2)).toLocaleString("en-US");
      track.append(fill);
      line.append(text, track, value);
      area.append(line);
    }
  }
  const fixed = (value, digits = 2) => Number(value).toFixed(digits);

  const data = await (await fetch("field-times.json")).json();
  options("fcity", [
    ["all", "All five cities"],
    ["cq", "Chongqing"],
    ["hz", "Hangzhou"],
    ["jl", "Jilin"],
    ["sh", "Shanghai"],
    ["yt", "Yantai"],
  ]);
  const sources = [
    ["Time-window cutoff", 2],
    ["Deadline-first replay", 3],
    ["Service-guard replay", 4],
    ["Flag nobody", -1],
  ];
  const rate = (num, den) => (den ? fixed((100 * num) / den, 1) + "%" : "—");
  function renderDay() {
    const d = data.find((r) => r.day === get("fday").value);
    asText(
      "ev-note",
      d.day +
        " · " +
        d.couriers +
        " distinct recorded couriers in this block. The time-window rule used " +
        d.reference +
        " earlier labeled orders from this city. " +
        (d.cutoff === null
          ? "It issued no alerts."
          : "It flagged a window of " +
            d.cutoff +
            " seconds or less from acceptance to deadline."),
    );
    const status = (v) => (v === null ? "Unknown" : v ? "Late" : "On time");
    table(
      "ev-record",
      ["Order", "Recorded", "Window-only", "Deadline-first", "Service guard"],
      d.orders.map((r) => [r[0], ...r.slice(1).map(status)]),
    );
  }
  function renderCity() {
    const city = get("fcity").value;
    const days = data.filter((r) => city === "all" || r.city === city);
    options(
      "fday",
      days.map((d) => d.day),
    );
    const all = days.flatMap((d) => d.orders),
      rows = all.filter((r) => r[1] !== null);
    const late = rows.filter((r) => r[1]).length;
    const vals = sources.map(([name, idx]) => {
      let tp = 0,
        fp = 0;
      for (const r of rows)
        if (idx >= 0 && r[idx]) {
          if (r[1]) tp++;
          else fp++;
        }
      return [
        name,
        tp,
        fp,
        late - tp,
        rows.length - late - fp,
        rate(tp, tp + fp),
        rate(tp, late),
      ];
    });
    const guard = vals[2];
    const missing = all.length - rows.length;
    const count = rows.length.toLocaleString("en-US");
    asText(
      "ev-result",
      `${late} of ${count} matched pickups were recorded late. The service guard found ${guard[1]} and flagged ${guard[2]} on-time pickups.` +
        (missing ? ` ${missing} timestamps were unavailable.` : ""),
    );
    function renderMetric() {
      const column = Number(get("fmetric").value);
      const heading = get("fmetric").selectedOptions[0].textContent;
      plot(heading + " (count)", vals.map((r) => [r[0], r[column]]));
    }
    get("fmetric").onchange = renderMetric;
    renderMetric();
    table(
      "ev-comparison",
      [
        "Rule",
        "True alerts",
        "False alerts",
        "Missed late",
        "Correct on-time",
        "Precision",
        "Recall",
      ],
      vals,
    );
    renderDay();
  }
  get("fcity").onchange = renderCity;
  get("fday").onchange = renderDay;
  renderCity();
})().catch((error) => {
  document.getElementById("ev-result").textContent =
    "The evidence file could not be loaded. Use the linked records below.";
  console.error(error);
});
