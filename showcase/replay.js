"use strict";
const get = (id) => document.getElementById(id);
function options(id, pairs, selected) {
  get(id).replaceChildren(
    ...pairs.map(
      ([value, label]) => new Option(label, value, false, value === selected),
    ),
  );
}
function table(id, rows, headings) {
  const node = get(id);
  node.replaceChildren();
  if (headings) {
    const tr = node.createTHead().insertRow();
    for (const h of headings) {
      const th = document.createElement("th");
      th.textContent = h;
      tr.append(th);
    }
  }
  const body = headings ? node.createTBody() : node;
  for (const values of rows) {
    const tr = body.insertRow();
    for (const value of values) {
      tr.insertCell().textContent = value;
    }
  }
}
function surface() {
  const canvas = get("plot"),
    w = canvas.clientWidth,
    h = canvas.clientHeight,
    ratio = devicePixelRatio || 1;
  canvas.width = Math.round(w * ratio);
  canvas.height = Math.round(h * ratio);
  const c = canvas.getContext("2d");
  c.scale(ratio, ratio);
  c.font = "12px system-ui";
  return { c, w, h };
}
async function loadStudy(setup) {
  try {
    const res = await fetch("days.json");
    if (!res.ok) throw Error(res.status);
    const draw = setup(await res.json());
    draw();
    for (const select of document.querySelectorAll("select"))
      select.addEventListener("change", draw);
    new ResizeObserver(draw).observe(get("plot"));
  } catch (error) {
    get("comparison").textContent =
      "Could not load the data. The study design links to the published results.";
  }
}
const names = {
  due: "Deadline first",
  rolling: "Rolling insertion",
  distance_choice: "Distance only",
  service_guard: "Service guard",
};
const cities = {
  cq: "Chongqing",
  jl: "Jilin",
  sh: "Shanghai",
  hz: "Hangzhou",
  yt: "Yantai",
};
loadStudy((data) => {
  const days = Array.from(
    new Set(Object.keys(data).map((k) => k.split("/")[0])),
  ).sort();
  options(
    "day",
    days.map((d) => [d, cities[d.slice(0, 2)] + " · " + d.slice(3)]),
    "cq-09-23",
  );
  options(
    "speed",
    ["12", "18", "24"].map((v) => [v, v + " km/h"]),
    "18",
  );
  options("policy", Object.entries(names), "service_guard");
  return () => {
    const all = data[get("day").value + "/" + get("speed").value],
      row = all[get("policy").value];
    const { c, w, h } = surface(),
      left = 28,
      right = w - 8,
      top = 26,
      bottom = h - 24;
    const max = Math.max(
      ...Object.values(all).flatMap((p) => p.visits.map((v) => v[3])),
    );
    const step = Math.ceil(max / 3600 / 5),
      end = Math.ceil(max / (step * 3600)) * step;
    const x = (t) => left + (t / (end * 3600)) * (right - left);
    c.textAlign = "center";
    for (let hour = 0; hour <= end; hour += step) {
      c.fillStyle = "#dae6f3";
      c.fillText(hour + "h", x(hour * 3600), h - 4);
      c.strokeStyle = "#3c5067";
      c.beginPath();
      c.moveTo(x(hour * 3600), top);
      c.lineTo(x(hour * 3600), bottom);
      c.stroke();
    }
    [0, 1].forEach((i) => {
      c.fillStyle = "#dae6f3";
      c.fillText("C" + (i + 1), 12, top + ((i + 0.5) * (bottom - top)) / 2 + 4);
    });
    for (const [who, id, start, finish, , late] of row.visits) {
      const y = top + ((who + 0.5) * (bottom - top)) / 2 - 14,
        width = x(finish) - x(start);
      c.fillStyle = late ? "#ffa078" : "#8ae0c5";
      c.fillRect(x(start), y, Math.max(1, width - 0.7), 28);
      if (width > 22) {
        c.fillStyle = "#102239";
        c.fillText(id, x(start) + width / 2, y + 18);
      }
    }
    get("selection").textContent =
      get("day").selectedOptions[0].text + " · " + names[get("policy").value];
    get("valueA").textContent = (row.m / 1000).toFixed(2);
    get("valueB").textContent = row.late;
    table(
      "summary",
      Object.entries(names).map(([k, v]) => [
        v,
        (all[k].m / 1000).toFixed(2),
        all[k].late,
      ]),
    );
    table(
      "full",
      row.visits.map(([who, id, s, f, d, l]) => [who + 1, id, s, f, d, l]),
      ["Courier", "Job", "Start (s)", "Finish (s)", "Due (s)", "Late (s)"],
    );
    get("comparison").textContent =
      "Each bar is one committed pickup. The three settings replay the same 24 recorded requests for the selected date.";
  };
});
