"use strict";
const $ = (id) => document.getElementById(id),
  sum = (a) => a.reduce((a, b) => a + b, 0),
  fmt = (x) => x.toFixed(3);
addEventListener(
  "error",
  (e) => ($("error").textContent = e.message || "Unable to load resource"),
);
addEventListener(
  "unhandledrejection",
  (e) => ($("error").textContent = String(e.reason)),
);
function save(name, url) {
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
}
function csv(name, arr) {
  const keys = Object.keys(arr[0]),
    url = URL.createObjectURL(
      new Blob(
        [
          [
            keys.join(","),
            ...arr.map((r) => keys.map((k) => r[k]).join(",")),
          ].join("\n"),
        ],
        { type: "text/csv" },
      ),
    );
  save(name + ".csv", url);
  setTimeout(() => URL.revokeObjectURL(url), 3000);
}
const total = rows.length,
  last = Math.max(1, total - 1);
$("n").max = total;
$("n").value = total;
let timer, shown, visible;
const usd = (v) => "$" + v.toFixed(2);
function point(r) {
  $("read").textContent =
    "Batch " +
    r.batch +
    "   /   " +
    r.count +
    " trips   /   Model " +
    usd(r.MAE) +
    "   /   Median " +
    usd(r.median_MAE);
}
function draw() {
  const n = +$("n").value,
    d = (shown = rows.slice(0, n)),
    t = +$("t").value,
    count = sum(d.map((r) => r.count)),
    avg = (k) => sum(d.map((r) => r.count * r[k])) / count,
    alerts = d.filter((r) => r.drift > t),
    base = $("base").checked;
  $("at").textContent = n + " / " + total;
  $("cut").value = t.toFixed(2) + " σ";
  $("stats").innerHTML = Object.entries({
    "TRIPS SCORED": count.toLocaleString("en-US"),
    "MODEL MAE": usd(avg("MAE")),
    "MEDIAN MAE": usd(avg("median_MAE")),
    "DRIFT ALERTS": alerts.length,
  })
    .map(([k, v]) => "<div><small>" + k + "</small><b>" + v + "</b></div>")
    .join("");
  const top =
    Math.ceil(
      Math.max(
        ...d.map((r) => (base ? Math.max(r.MAE, r.median_MAE) : r.MAE)),
      ) / 4,
    ) * 4;
  const x = (i) => 40 + (i * 628) / last,
    y = (v) => 207 - (v / top) * 190;
  let s =
    '<svg viewBox="0 0 690 241" font-family="monospace" fill="#97a7a6" font-size="13">';
  for (let i = 0; i <= 4; i++) {
    const v = (i * top) / 4;
    s +=
      '<path stroke="#323839" stroke-dasharray="4 4" d="M40 ' +
      y(v) +
      'H670"/><text x="1" y="' +
      (y(v) + 5) +
      '">$' +
      v +
      "</text>";
  }
  for (let i of new Set(
    Array.from({ length: 6 }, (_, i) => Math.round(((total - 1) * i) / 5)),
  ))
    s += '<text x="' + (x(i) - 4) + '" y="231">' + (i + 1) + "</text>";
  for (const k of base ? ["median_MAE", "MAE"] : ["MAE"]) {
    let pts = d.map((r, j) => x(j) + "," + y(r[k])).join(" "),
      color = k === "MAE" ? "#d3f95f" : "#ff9f58";
    s +=
      '<polygon points="40,207 ' +
      pts +
      " " +
      x(n - 1) +
      ',207" fill="' +
      color +
      '" opacity=".08"/><polyline points="' +
      pts +
      '" stroke="' +
      color +
      '" stroke-width="2.5" fill="none"/><circle r="4" cx="' +
      x(n - 1) +
      '" cy="' +
      y(d.at(-1)[k]) +
      '" fill="' +
      color +
      '"/>';
  }
  $("plot").innerHTML = s + "</svg>";
  point(d.at(-1));
  const peak = Math.max(t, ...d.map((r) => r.drift), 0.1);
  $("bars").innerHTML =
    '<svg viewBox="0 0 376 127">' +
    d
      .map(
        (r, i) =>
          '<rect x="' +
          i * (376 / total) +
          '" y="' +
          (122 - (118 * r.drift) / peak) +
          '" width="' +
          268 / total +
          '"  height="' +
          (118 * r.drift) / peak +
          '" fill="' +
          (r.drift > t ? "#ff9f58" : "#83ab9d") +
          '"><title>Batch ' +
          r.batch +
          " · " +
          fmt(r.drift) +
          "</title></rect>",
      )
      .join("") +
    '<path d="M0 ' +
    (122 - (118 * t) / peak) +
    'H376" stroke="#f6faff" stroke-dasharray="4 3"/></svg>';
  visible = $("filter").checked ? alerts : d;
  $("export").textContent = $("filter").checked
    ? "↓ Export alerts"
    : "↓ Export batches";
  $("export").disabled = !visible.length;
  $("log").innerHTML =
    visible
      .slice()
      .reverse()
      .map(
        (r) =>
          "<tr><td>" +
          r.batch +
          "</td><td>" +
          r.count +
          "</td><td>" +
          usd(r.MAE) +
          "</td><td>" +
          usd(r.median_MAE) +
          "</td><td>" +
          fmt(r.drift) +
          "</td><td>" +
          (r.drift > t ? '<span class="alert">▲ Alert</span>' : "Normal") +
          "</td></tr>",
      )
      .join("") || '<tr><td colspan="6">No alerts at this threshold.</td></tr>';
}
function stop() {
  clearInterval(timer);
  timer = null;
  $("play").textContent = +$("n").value === total ? "▶ Replay" : "▶ Play";
}
function play() {
  if (+$("n").value === total) $("n").value = 1;
  draw();
  $("play").textContent = "Ⅱ Pause";
  timer = setInterval(() => {
    $("n").stepUp();
    draw();
    if (+$("n").value === total) stop();
  }, +$("speed").value);
}
$("play").onclick = () => (timer ? stop() : play());
$("speed").onchange = () => {
  if (timer) {
    stop();
    play();
  }
};
function jump(n) {
  $("n").value = n;
  stop();
  draw();
}
$("next").onclick = () => jump(+$("n").value + 1);
$("back").onclick = () => jump(+$("n").value - 1);
$("n").oninput = () => jump($("n").value);
for (const id of ["t", "filter", "base"]) $(id).oninput = draw;
function batch(e) {
  const box = $("plot").firstChild.getBoundingClientRect();
  return Math.max(
    0,
    Math.min(
      last,
      Math.round(
        ((((e.clientX - box.left) * 690) / box.width - 40) * last) / 628,
      ),
    ),
  );
}
$("plot").onpointermove = (e) =>
  point(shown[Math.min(batch(e), shown.length - 1)]);
$("plot").onclick = (e) => jump(batch(e) + 1);
$("export").onclick = () =>
  csv(
    "fare-replay",
    visible.map((r) => ({
      ...r,
      threshold: +$("t").value,
      alert: r.drift > +$("t").value,
    })),
  );
draw();
