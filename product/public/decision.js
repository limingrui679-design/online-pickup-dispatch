import { measurements } from "./decision-data.js";

const signed = (n, d = 0) => (n > 0 ? "+" : n < 0 ? "−" : "") + Math.abs(n).toFixed(d);
const month = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ");
const day = (x) => month[Number(x.slice(5, 7)) - 1] + " " + Number(x.slice(8));
function node(tag, attr = {}, value = "") {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attr)) e.setAttribute(k, v);
  e.textContent = value;
  return e;
}
const source =
  "https://github.com/limingrui679-design/online-pickup-dispatch/tree/777f95fc545bbe778d75235f58b32edf6bcc7099/comparisons/city_transfer";
const { cities, panel } = measurements;
const cityNames = (key) => [...key].map((i) => cities[i]).join(" + ");
const choices = ({ target }) =>
  target === "network"
    ? [["all", "Keep all cities"], ...cities.map((city, i) => [i, "Omit " + city])]
    : Object.keys(panel[target].results)
        .sort((a, b) => b.length - a.length || a.localeCompare(b))
        .map((key) => [
          key,
          key.length === 4
            ? "All four donors"
            : key.length === 3
              ? "Without " + cities[[...panel[target].full].find((i) => !key.includes(i))]
              : cityNames(key),
        ]);
const methodLabels = ["Mean city risk", "Pooled counts", "Drop top score"];
const study = {
  name: "donors",
  tab: "dispatch",
  tabs: ["dispatch", "compare", "field"],
  title: "What changes when a city stops sharing its pickup history?",
  cta: "Remove a city",
  icon: '<path d="M4 6L20 12L42 4M4 18L20 12L42 20"/><circle cx="20" cy="12" r="4"/>',
  fields: [
    [
      "target",
      "Where to score",
      [["network", "City network"], ...cities.map((z, i) => [i, z])],
      "network",
    ],
    ["donors", "Training cities", choices, "1"],
    ["method", "Risk estimate", methodLabels.map((z, i) => [i, z]), 0],
    [
      "period",
      "Review dates",
      [
        ["all", "Sep and Oct"],
        ["0", "September"],
        ["1", "October"],
      ],
      "all",
    ],
  ],
  update(f, field) {
    const opts = choices({ target: f.target.value });
    if (field === "target" || !opts.some((x) => String(x[0]) === f.donors.value)) {
      f.donors.replaceChildren(...opts.map(([id, t]) => new Option(t, String(id))));
      f.donors.value = String(opts[0][0]);
    }
  },
  inspect({ target, donors, period, method }) {
    const network = target === "network";
    const omit = network && donors !== "all";
    const dates = period === "all" ? [0, 1] : [+period];
    const targets = network
      ? cities.map((_, i) => i).filter((i) => !omit || i !== +donors)
      : [+target];
    const rows = [];
    for (const i of targets) {
      const entry = panel[i],
        key = network ? entry.full.replace(donors, "") : donors;
      for (const m of dates) {
        const [hits, changes, gained, lost, up, down] = entry.results[key][m][method];
        const slots = m === 0 ? 600 : 620;
        rows.push([
          cities[i],
          m === 0 ? "Sep" : "Oct",
          methodLabels[method],
          cityNames(key),
          slots,
          entry.deadline[m],
          entry.results[entry.full][m][method][0],
          hits,
          changes,
          gained,
          lost,
          up,
          down,
          slots - hits,
        ]);
      }
    }
    const total = (j) => rows.reduce((a, r) => a + r[j], 0);
    const slots = total(4),
      deadline = total(5),
      full = total(6),
      now = total(7);
    const scope = network
      ? omit
        ? cities[donors] +
          " is excluded from scoring in all three rows. The last row also removes it from training."
        : "Each target borrows only from the other four cities."
      : cities[target] + " borrows from " + cityNames(donors) + ".";
    const monthly =
      dates.length === 2
        ? " Versus deadline, the differences are " +
          signed(rows.filter((r) => r[1] === "Sep").reduce((s, r) => s + r[7] - r[5], 0)) +
          " in September and " +
          signed(rows.filter((r) => r[1] === "Oct").reduce((s, r) => s + r[7] - r[5], 0)) +
          " in October."
        : "";
    const technique = [
      "Average the separately fitted donor risks.",
      "Pool training counts before fitting.",
      "Omit the largest donor estimate per candidate. A single donor stands alone.",
    ][method];
    return {
      legend: "Late pickups flagged in " + slots.toLocaleString("en-US") + " reviews",
      bars: [
        ["Deadline", deadline, deadline],
        ["Four donors", full, full],
        ["Selected", now, now],
      ],
      caption: scope + " Same review slots in each row." + monthly,
      headline: signed(now - deadline) + " vs deadline, " + signed(now - full) + " vs four donors.",
      note:
        technique +
        " The chosen donor set changes " +
        total(8).toLocaleString("en-US") +
        " picks. It adds " +
        total(9) +
        " hits and loses " +
        total(10) +
        " relative to four donors. " +
        total(13).toLocaleString("en-US") +
        " alerts flagged on-time pickups. Outcomes measure detection only.",
      csv: [
        [
          "target",
          "month",
          "rule",
          "selected_donors",
          "reviews",
          "deadline_hits",
          "four_city_hits",
          "selected_hits",
          "changed_picks",
          "wins_vs_four",
          "losses_vs_four",
          "wins_vs_deadline",
          "losses_vs_deadline",
          "false_alerts",
        ],
        ...rows,
      ],
    };
  },
};
function populate(box, card) {
  const q = new URLSearchParams(location.search);
  const linked = q.get("view") === study.name;
  const form = node("form", { "aria-label": study.title });
  form.addEventListener("submit", (e) => e.preventDefault());
  const plot = node("div", { class: "decision-plot" });
  const result = node("div", { class: "decision-result" });
  const text = node("div", { role: "status", "aria-atomic": "true" });
  const headline = node("strong");
  const note = node("p");
  const links = node("div", { class: "decision-links" });
  const more = node("details", { class: "decision-table" });
  const label = node("summary", {}, "View rows");
  const inner = node("div", {
    class: "decision-scroller",
    role: "region",
    tabindex: "0",
    "aria-label": "Table of results",
  });
  more.append(label, inner);
  const download = node("a", {}, "Export CSV");
  const link = node(
    "a",
    { target: "_blank", rel: "noopener", "aria-label": "Share view in a new tab" },
    "Share view ↗",
  );
  const files = node(
    "a",
    {
      href: source,
      target: "_blank",
      rel: "noopener",
      "aria-label": "Study files on GitHub in a new tab",
    },
    "Study files ↗",
  );
  links.append(download, link, files);
  text.append(headline, note);
  result.append(text, links);
  const fields = {};
  const values = () => Object.fromEntries(new FormData(form));
  for (const [key, label, choices, initial] of study.fields) {
    const wrap = node("label", {}, label);
    const select = node("select", { name: key });
    const options = typeof choices === "function" ? choices(values()) : choices;
    for (const [v, title] of options) select.add(new Option(title, String(v)));
    const value = linked ? q.get(key) : null;
    select.value =
      value != null && [...select.options].some((o) => o.value === value) ? value : String(initial);
    fields[key] = select;
    wrap.append(select);
    form.append(wrap);
  }
  function draw(event) {
    if (study.update) study.update(fields, event?.target?.name);
    const selection = values();
    const v = study.inspect(selection);
    const chart = node("div", { class: "decision-bars" });
    const scale = Math.max(...v.bars.map((row) => Math.abs(row[1]))) || 1;
    for (const [name, x, label] of v.bars) {
      const row = node("div", { class: "decision-row" });
      const track = node("span", {
        "aria-hidden": "true",
        class: "decision-track" + (v.symmetric ? " split" : ""),
      });
      const bar = node("i", { class: x < 0 ? "loss" : "" });
      bar.style.width = (Math.abs(x) / scale) * (v.symmetric ? 50 : 100) + "%";
      track.append(bar);
      row.append(node("span", {}, name), track, node("b", {}, label));
      chart.append(row);
    }
    plot.replaceChildren(node("strong", {}, v.legend), chart, node("small", {}, v.caption));
    if (v.series?.length) {
      const trace = node("div", { class: "decision-trace", "aria-hidden": "true" });
      const largest = Math.max(...v.series.map((x) => Math.abs(x))) || 1;
      for (const [i, value] of v.series.entries()) {
        const bar = node("i", {
          class: (value < 0 ? "loss " : value === 0 ? "tie " : "") + (i === v.active ? "active" : ""),
        });
        bar.style.height = Math.max(1, (Math.abs(value) * 25) / largest) + "px";
        trace.append(bar);
      }
      plot.append(trace, node("small", {}, v.explain));
    }
    more.hidden = !v.csv?.length;
    inner.replaceChildren();
    function fill() {
      if (!more.open || !v.csv?.length || inner.childElementCount) return;
      const table = node("table");
      const header = table.createTHead().insertRow();
      for (const text of v.csv[0])
        header.append(node("th", { scope: "col" }, text.replaceAll("_", " ")));
      const body = table.createTBody();
      for (const row of v.csv.slice(1)) {
        const tr = body.insertRow();
        for (const value of row) tr.insertCell().textContent = String(value);
      }
      inner.append(table);
    }
    more.ontoggle = fill;
    fill();
    headline.textContent = v.headline;
    note.textContent = v.note;
    const dest = new URL(location.pathname, location.origin);
    dest.search = new URLSearchParams({ view: study.name, ...selection });
    dest.hash = study.tab;
    link.href = dest.href;
    // All CSV fields come from the checked ledger or a closed list of choices.
    download.hidden = !v.csv?.length;
    if (v.csv?.length) {
      download.download = [study.name, ...Object.values(selection)].join("-") + ".csv";
      download.href =
        "data:text/csv;charset=utf-8," +
        encodeURIComponent(v.csv.map((r) => r.join(",")).join("\r\n") + "\r\n");
    } else {
      download.removeAttribute("href");
      download.removeAttribute("download");
    }
  }
  form.addEventListener("change", draw);
  box.append(form, plot, result, more);
  draw();
  if (linked) card.open = true;
}
export function showDecision(tab) {
  const host = document.getElementById("decision");
  const related = document.getElementById("follow-up");
  if (!host || !related) return;
  // Preserve the chosen settings while exploring other tabs.
  const active = study.tabs.includes(tab);
  const position = active ? document.getElementById("work") : host;
  if (related.previousElementSibling !== position) position.after(related);
  host.hidden = !active;
  if (!active || host.childElementCount) return;
  const card = node("details", { class: "decision-card" });
  const summary = node("summary");
  const glyph = node("span", { class: "decision-glyph", "aria-hidden": "true" });
  glyph.innerHTML =
    '<svg viewBox="0 0 46 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round">' +
    study.icon +
    "</svg>";
  summary.append(
    glyph,
    node("span", { class: "decision-question" }, study.title),
    node("span", { class: "decision-open" }, study.cta),
    node("span", { class: "decision-close" }, "Close"),
  );
  const box = node("div", { class: "decision-body" });
  card.append(summary, box);
  host.append(card);
  populate(box, card);
}
