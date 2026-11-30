// Interactive "life in weeks" panels for the academic careers chapter.
// Plain ES module with no dependencies. Each export returns a DOM node
// that carries its own controls, so Quarto OJS and a plain HTML page
// can both call it.

const PAL = {
  child: "#B4B2A9", ug: "#85B7EB", gap: "#888780", phd: "#1D9E75",
  ap: "#D85A30", assoc: "#7F77DD", full: "#AFA9EC", ok: "#1D9E75",
  late: "#D85A30", dim: "#D3D1C7", event: "#BA7517", ind: "#378ADD"
};
const W = 52;

function el(tag, attrs = {}, kids = []) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "style") n.style.cssText = v;
    else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
    else n.setAttribute(k, v);
  }
  for (const c of [].concat(kids)) n.append(c instanceof Node ? c : document.createTextNode(c));
  return n;
}

function slider(label, min, max, step, value, fmt = (v) => v) {
  const out = el("span", { style: "min-width:64px;font-weight:500" }, fmt(value));
  const inp = el("input", { type: "range", min, max, step, value, style: "flex:1" });
  inp.addEventListener("input", () => (out.textContent = fmt(+inp.value)));
  const row = el("label", { style: "display:flex;gap:10px;align-items:center;font-size:14px;margin:4px 0" },
    [el("span", { style: "min-width:190px" }, label), inp, out]);
  return { row, get: () => +inp.value, inp };
}

function legend(items) {
  return el("div", { style: "display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13px;margin:8px 0" },
    items.map(([c, t]) => el("span", {}, [
      el("span", { style: `display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px;background:${c}` }), t])));
}

function metrics(pairs) {
  return el("div", { style: "display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:8px 0" },
    pairs.map(([l, v]) => el("div", { style: "background:rgba(128,128,128,.1);border-radius:8px;padding:10px 12px" }, [
      el("div", { style: "font-size:12px;opacity:.75" }, l),
      el("div", { style: "font-size:20px;font-weight:500" }, v)])));
}

// Draws a weeks grid. colorOf(year, week) returns a color or null.
function grid(canvas, years, colorOf, cs = 9) {
  const ox = 26, oy = 6, dpr = window.devicePixelRatio || 1;
  const wpx = ox + W * cs + 4, hpx = oy + years * cs + 4;
  canvas.width = wpx * dpr; canvas.height = hpx * dpr;
  canvas.style.width = wpx + "px"; canvas.style.height = hpx + "px";
  const x = canvas.getContext("2d"); x.scale(dpr, dpr);
  x.clearRect(0, 0, wpx, hpx);
  x.font = "10px sans-serif"; x.fillStyle = "#888780";
  for (let y = 0; y <= years; y += 5) x.fillText(y, 0, oy + y * cs + 8);
  for (let y = 0; y < years; y++) for (let w = 0; w < W; w++) {
    const c = colorOf(y, w), px = ox + w * cs, py = oy + y * cs;
    if (c) { x.fillStyle = c; x.fillRect(px, py, cs - 2, cs - 2); }
    else { x.strokeStyle = "rgba(136,135,128,.55)"; x.lineWidth = 0.6; x.strokeRect(px + 0.5, py + 0.5, cs - 3, cs - 3); }
  }
  return { ox, oy, cs };
}

function hover(canvas, geo, years, text) {
  const tip = el("div", { style: "font-size:13px;min-height:20px;opacity:.8" }, "Hover over a week");
  canvas.addEventListener("mousemove", (e) => {
    const r = canvas.getBoundingClientRect();
    const w = Math.floor((e.clientX - r.left - geo.ox) / geo.cs);
    const y = Math.floor((e.clientY - r.top - geo.oy) / geo.cs);
    if (w >= 0 && w < W && y >= 0 && y < years) tip.textContent = text(y, w);
  });
  return tip;
}

// Panel 1. The whole life in weeks, with stage lengths and personal milestones.
export function lifeGrid() {
  const years = 80;
  const phdStart = slider("Age at PhD start", 21, 35, 1, 24);
  const phdLen = slider("PhD length (years)", 4, 7, 1, 5);
  const post = slider("Postdoc or visiting (years)", 0, 4, 1, 0);
  const clock = slider("Tenure clock (years)", 5, 8, 1, 6);
  const retire = slider("Retirement age", 60, 75, 1, 67);
  const evAge = el("input", { type: "number", min: 0, max: 79, step: 0.5, placeholder: "Age", style: "width:80px" });
  const evName = el("input", { type: "text", placeholder: "Milestone, e.g. first child", style: "flex:1" });
  const events = [];
  const addBtn = el("button", { type: "button" }, "Add milestone");
  const clearBtn = el("button", { type: "button" }, "Clear");
  const canvas = el("canvas");
  const info = el("div");
  let stages = [];
  function build() {
    const a = phdStart.get(), p = phdLen.get(), d = post.get(), c = clock.get(), r = retire.get();
    const ugEnd = Math.min(22, a);
    stages = [
      ["Childhood", 0, 18, PAL.child], ["Undergrad", 18, ugEnd, PAL.ug],
      ["Work or masters", ugEnd, a, PAL.gap], ["PhD", a, a + p, PAL.phd],
      ["Postdoc", a + p, a + p + d, PAL.gap], ["Assistant prof", a + p + d, a + p + d + c, PAL.ap],
      ["Associate prof", a + p + d + c, a + p + d + c + 6, PAL.assoc], ["Full prof", a + p + d + c + 6, r, PAL.full]
    ].filter((s) => s[2] > s[1]);
    const stageOf = (y) => stages.find((s) => y >= s[1] && y < s[2]);
    const evIdx = new Set(events.map((e) => Math.round(e.age * W)));
    const geo = grid(canvas, years, (y, w) => evIdx.has(y * W + w) ? PAL.event : (stageOf(y)?.[3] ?? null));
    const lived = (a + p + d + c) * W;
    info.replaceChildren(
      legend(stages.map((s) => [s[3], `${s[0]} (${s[1]} to ${s[2]})`]).concat(events.length ? [[PAL.event, "Your milestones"]] : [])),
      metrics([["Weeks in 80 years", (years * W).toLocaleString()],
        ["Weeks gone by the tenure decision", lived.toLocaleString()],
        ["Share of an 80 year life", Math.round(lived / (years * W) * 100) + "%"],
        ["Weeks left as a professor after tenure", ((r - (a + p + d + c)) * W).toLocaleString()]]));
    tipHolder.replaceChildren(hover(canvas, geo, years, (y, w) => {
      const s = stageOf(y), ev = events.filter((e) => Math.round(e.age * W) === y * W + w).map((e) => e.name);
      return `Age ${y}, week ${w + 1}${s ? ", " + s[0] : ""}${ev.length ? ", " + ev.join(", ") : ""}`;
    }));
  }
  const tipHolder = el("div");
  addBtn.addEventListener("click", () => {
    const v = parseFloat(evAge.value);
    if (!isFinite(v) || v < 0 || v >= years) { evAge.style.outline = "1px solid #E24B4A"; return; }
    evAge.style.outline = ""; events.push({ age: v, name: evName.value || "Milestone" });
    evAge.value = ""; evName.value = ""; build();
  });
  clearBtn.addEventListener("click", () => { events.length = 0; build(); });
  [phdStart, phdLen, post, clock, retire].forEach((s) => s.inp.addEventListener("input", build));
  build();
  return el("div", {}, [phdStart.row, phdLen.row, post.row, clock.row, retire.row,
    el("div", { style: "display:flex;gap:8px;margin:8px 0" }, [evAge, evName, addBtn, clearBtn]),
    info, canvas, tipHolder]);
}

// Panel 2. Which pre tenure weeks can still start a paper that lands before the file goes out.
export function tenureClock() {
  const clock = slider("Tenure clock (years)", 5, 8, 1, 6);
  const file = slider("File goes out (months before end)", 0, 18, 1, 9, (v) => v + " mo");
  const cyc = slider("Idea to acceptance (years)", 1.5, 6, 0.5, 4, (v) => v + " yrs");
  const canvas = el("canvas"), info = el("div"), tipHolder = el("div");
  function build() {
    const c = clock.get(), f = file.get() / 12, t = cyc.get();
    const fileWeek = Math.round((c - f) * W), lastStart = fileWeek - Math.round(t * W);
    const geo = grid(canvas, c, (y, w) => {
      const i = y * W + w;
      if (i >= fileWeek) return PAL.dim;
      return i < lastStart ? PAL.ok : PAL.late;
    }, 10);
    const usable = Math.max(0, lastStart), total = c * W;
    info.replaceChildren(
      legend([[PAL.ok, "A paper started here can be accepted before the file goes out"], [PAL.late, "Too late to start one that counts"], [PAL.dim, "File is out"]]),
      metrics([["Weeks on the clock", total], ["Usable start weeks", usable], ["Share usable", Math.round(usable / total * 100) + "%"],
        ["Last useful start", usable > 0 ? `Year ${Math.floor(lastStart / W) + 1}, week ${(lastStart % W) + 1}` : "Before day one"]]));
    tipHolder.replaceChildren(hover(canvas, geo, c, (y, w) => {
      const i = y * W + w, left = (fileWeek - i) / W;
      return `Year ${y + 1}, week ${w + 1}: ${left > 0 ? left.toFixed(1) + " years until the file goes out" : "file is out"}`;
    }));
  }
  [clock, file, cyc].forEach((s) => s.inp.addEventListener("input", build));
  build();
  return el("div", {}, [clock.row, file.row, cyc.row, info, canvas, tipHolder]);
}

function randn() { let u = 0, v = 0; while (!u) u = Math.random(); while (!v) v = Math.random(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); }

// Panel 3. Monte Carlo of how many top journal papers land before the file goes out.
export function shots() {
  const perYear = slider("New projects started per year", 1, 6, 1, 2);
  const startYears = slider("Years in which you start projects", 1, 6, 1, 4);
  const p = slider("Chance a project ends in a top journal", 0.05, 0.6, 0.05, 0.25, (v) => Math.round(v * 100) + "%");
  const cyc = slider("Median idea to acceptance (years)", 1.5, 6, 0.5, 4, (v) => v + " yrs");
  const need = slider("Top papers needed", 1, 6, 1, 3);
  const head = slider("Papers in the pipeline from the PhD", 0, 4, 1, 1);
  const out = el("div");
  const fileAt = 5.25, sims = 4000;
  function build() {
    const k = perYear.get(), sy = startYears.get(), pr = p.get(), t = cyc.get(), n = need.get(), h = head.get();
    const counts = new Array(16).fill(0); let hit = 0;
    for (let s = 0; s < sims; s++) {
      let got = 0;
      const starts = [];
      for (let i = 0; i < h; i++) starts.push(-1.5 - Math.random());
      for (let y = 0; y < sy; y++) for (let i = 0; i < k; i++) starts.push(y + Math.random());
      for (const st of starts) if (Math.random() < pr && st + t * Math.exp(0.3 * randn()) <= fileAt) got++;
      counts[Math.min(got, 15)]++; if (got >= n) hit++;
    }
    const maxC = Math.max(...counts), bw = 30, H = 140;
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", `0 0 ${16 * bw + 10} ${H + 30}`); svg.setAttribute("style", "width:100%;max-width:520px");
    counts.forEach((c, i) => {
      const r = document.createElementNS(svg.namespaceURI, "rect"), hgt = c / maxC * H;
      r.setAttribute("x", 5 + i * bw); r.setAttribute("y", H - hgt); r.setAttribute("width", bw - 4); r.setAttribute("height", hgt);
      r.setAttribute("fill", i >= n ? PAL.ok : PAL.late); r.setAttribute("rx", 2); svg.append(r);
      const tx = document.createElementNS(svg.namespaceURI, "text");
      tx.setAttribute("x", 5 + i * bw + (bw - 4) / 2); tx.setAttribute("y", H + 16); tx.setAttribute("text-anchor", "middle");
      tx.setAttribute("font-size", "11"); tx.setAttribute("fill", "#888780"); tx.textContent = i === 15 ? "15+" : i; svg.append(tx);
    });
    const exp = (h + k * sy) * pr;
    out.replaceChildren(
      metrics([["Projects started", h + k * sy], ["Expected top papers ever", exp.toFixed(1)], [`Chance of ${n}+ by the file`, Math.round(hit / sims * 100) + "%"]]),
      el("div", { style: "font-size:13px;opacity:.75" }, `Top papers accepted before the file goes out, ${sims.toLocaleString()} simulated careers`),
      svg, legend([[PAL.ok, "Meets the bar"], [PAL.late, "Falls short"]]));
  }
  [perYear, startYears, p, cyc, need, head].forEach((s) => s.inp.addEventListener("input", build));
  build();
  return el("div", {}, [perYear.row, startYears.row, p.row, cyc.row, need.row, head.row, out]);
}

// Panel 4. The academic job market runs once a year. Missing it costs a full cycle.
export function jobMarket() {
  const ready = slider("Job market paper ready in month", 1, 24, 1, 8, (v) => {
    const m = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]; return m[(v - 1) % 12] + (v > 12 ? " (yr 2)" : "");
  });
  const canvas = el("canvas"), info = el("div");
  const cutoff = 7;
  function build() {
    const r = ready.get();
    const market = r <= cutoff ? 1 : r <= cutoff + 12 ? 2 : 3;
    const startJob = market * 12 + 8;
    grid(canvas, 3, (y, w) => {
      const m = y * 12 + Math.floor(w / W * 12) + 1;
      if (m < r) return PAL.phd;
      if ((m - 1) % 12 >= 6 && (m - 1) % 12 <= 10 && Math.floor((m - 1) / 12) + 1 === market) return PAL.ap;
      if (m < startJob) return PAL.dim;
      return PAL.assoc;
    }, 10);
    const wait = Math.max(0, startJob - r);
    info.replaceChildren(
      legend([[PAL.phd, "Getting the paper ready"], [PAL.dim, "Waiting for the next cycle"], [PAL.ap, "On the market (AMA Summer to fall flyouts)"], [PAL.assoc, "First job"]]),
      metrics([["Market you can enter", "Year " + market], ["Weeks from ready to first job", Math.round(wait * W / 12)]]));
  }
  ready.inp.addEventListener("input", build);
  build();
  return el("div", {}, [ready.row, info, canvas]);
}

// Panel 5. Where the hours of a pre tenure week go.
export function timeBudget() {
  const week = slider("Hours worked per week", 35, 70, 1, 50);
  const teach = slider("Teaching and prep", 0, 30, 1, 12);
  const serv = slider("Service and meetings", 0, 20, 1, 6);
  const rev = slider("Reviewing", 0, 10, 1, 3);
  const mail = slider("Email and admin", 0, 15, 1, 6);
  const clock = 6, weeks = 46;
  const out = el("div");
  function build() {
    const h = week.get(), parts = [["Teaching", teach.get(), PAL.ug], ["Service", serv.get(), PAL.assoc], ["Reviewing", rev.get(), PAL.full], ["Email", mail.get(), PAL.gap]];
    const used = parts.reduce((a, b) => a + b[1], 0), research = Math.max(0, h - used);
    parts.push(["Research", research, PAL.ok]);
    const bar = el("div", { style: "display:flex;height:28px;border-radius:6px;overflow:hidden;margin:8px 0" },
      parts.filter((p) => p[1] > 0).map((p) => el("div", { title: `${p[0]}: ${p[1]} h`, style: `flex:${p[1]};background:${p[2]}` })));
    out.replaceChildren(bar, legend(parts.map((p) => [p[2], `${p[0]} ${p[1]} h`])),
      metrics([["Research hours per week", research], ["Research hours before tenure", (research * weeks * clock).toLocaleString()],
        ["Full time research years", (research * weeks * clock / (h * weeks)).toFixed(1)]]),
      used > h ? el("div", { style: "color:#E24B4A;font-size:13px" }, "Other duties already exceed the hours worked") : "");
  }
  [week, teach, serv, rev, mail].forEach((s) => s.inp.addEventListener("input", build));
  build();
  return el("div", {}, [week.row, teach.row, serv.row, rev.row, mail.row, out]);
}

// Panel 6. Citations compound, so the start date matters.
export function compounding() {
  const delay = slider("Delay of the first paper (years)", 0, 6, 1, 3);
  const rate = slider("Citations per paper in its first year", 1, 20, 1, 5);
  const growth = slider("Yearly growth in citations per paper", 0, 0.3, 0.02, 0.12, (v) => Math.round(v * 100) + "%");
  const perYr = slider("Papers published per year once going", 0.5, 4, 0.5, 1.5);
  const out = el("div");
  const T = 30;
  function path(d, r, g, k) {
    const cum = []; let tot = 0;
    for (let t = 0; t < T; t++) { let yr = 0; for (let s = d; s < t; s += 1 / k) yr += r * Math.pow(1 + g, t - s); tot += yr; cum.push(tot); }
    return cum;
  }
  function build() {
    const r = rate.get(), g = growth.get(), k = perYr.get();
    const a = path(0, r, g, k), b = path(delay.get(), r, g, k), mx = Math.max(...a, 1), Wd = 520, H = 180;
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", `0 0 ${Wd + 40} ${H + 30}`); svg.setAttribute("style", "width:100%;max-width:560px");
    const line = (arr, col) => {
      const p = document.createElementNS(svg.namespaceURI, "polyline");
      p.setAttribute("points", arr.map((v, i) => `${30 + i / (T - 1) * Wd},${H - v / mx * H}`).join(" "));
      p.setAttribute("fill", "none"); p.setAttribute("stroke", col); p.setAttribute("stroke-width", 2.5); svg.append(p);
    };
    line(a, PAL.ok); line(b, PAL.late);
    [0, 10, 20, 29].forEach((t) => { const tx = document.createElementNS(svg.namespaceURI, "text");
      tx.setAttribute("x", 30 + t / (T - 1) * Wd); tx.setAttribute("y", H + 18); tx.setAttribute("font-size", "11"); tx.setAttribute("fill", "#888780"); tx.setAttribute("text-anchor", "middle");
      tx.textContent = "Year " + t; svg.append(tx); });
    out.replaceChildren(svg, legend([[PAL.ok, "Start now"], [PAL.late, `Start ${delay.get()} years later`]]),
      metrics([["Citations by year 30, start now", Math.round(a[T - 1]).toLocaleString()], ["With the delay", Math.round(b[T - 1]).toLocaleString()],
        ["Share lost", Math.round((1 - b[T - 1] / a[T - 1]) * 100) + "%"]]));
  }
  [delay, rate, growth, perYr].forEach((s) => s.inp.addEventListener("input", build));
  build();
  return el("div", {}, [delay.row, rate.row, growth.row, perYr.row, out]);
}

// Panel 7. The same weeks on an industry ladder, where reviews come often and failure is reversible.
export function industry() {
  const cycle = slider("Industry promotion cycle (years)", 1, 4, 0.5, 2, (v) => v + " yrs");
  const start = 24, years = 20;
  const ca = el("canvas"), cb = el("canvas"), info = el("div");
  function build() {
    const c = cycle.get();
    grid(ca, years, (y) => { const a = start + y; return a < 29 ? PAL.phd : a < 35 ? PAL.ap : PAL.assoc; }, 6);
    grid(cb, years, (y, w) => {
      const t = y + w / W, k = Math.floor(t / c);
      if (Math.abs(t - (k + 1) * c) < 1 / W) return "#E24B4A";
      return k % 2 ? PAL.ind : "#85B7EB";
    }, 6);
    info.replaceChildren(metrics([["Academic up or out decisions in 20 years", "1"], ["Industry reviews in 20 years", Math.floor(years / c)]]));
  }
  cycle.inp.addEventListener("input", build);
  build();
  const col = (t, c) => el("div", {}, [el("div", { style: "font-size:13px;margin-bottom:4px" }, t), c]);
  return el("div", {}, [cycle.row, info,
    el("div", { style: "display:flex;gap:16px;flex-wrap:wrap" }, [col("Academic path from age 24", ca), col("Industry path from age 24, red marks a review", cb)]),
    legend([[PAL.phd, "PhD"], [PAL.ap, "Assistant prof"], [PAL.assoc, "Tenured"], [PAL.ind, "Industry level (alternating shades)"]])]);
}
