/* Fear-of-crime literature map. Renders papers.json and labs.json; no build step. */
(function () {
  "use strict";
  const NA = "n/a";
  const css = getComputedStyle(document.documentElement);
  const STRANDS = ["crim", "env", "tech"];
  const STRAND_LABEL = { crim: "Fear of crime in criminology", env: "Environment, place and emotion", tech: "Methods and technology" };
  const STRAND_SHORT = { crim: "Criminology", env: "Environment", tech: "Methods" };
  const col = (s) => css.getPropertyValue("--" + s).trim();
  let COLORS = {};
  const refreshColors = () => { STRANDS.forEach((s) => (COLORS[s] = getComputedStyle(document.documentElement).getPropertyValue("--" + s).trim())); };

  // Cluster centres in a 1000 × 700 world: criminology left, environment top right, methods bottom right.
  const CENTER = {
    concept: [150, 175], victim: [400, 150], vuln: [140, 440], disorder: [395, 420], police: [165, 635], media: [405, 640],
    urban: [645, 165], geo: [895, 205], risk: [650, 420],
    vr: [890, 420], imagery: [965, 610], esm: [815, 620], online: [630, 640],
  };

  const MILES = {
    crim: [
      ["W2167737052", "Garofalo", "fear of crime is not simply a function of victimisation risk"],
      ["W1995409817", "Ferraro & LaGrange", "critique of how fear of crime is measured"],
      ["W1747590063", "Box, Hale & Andrews", "vulnerability, incivilities and confidence in police explain fear"],
      ["W1968026587", "Ferraro", "women's fear as a 'shadow of sexual assault'"],
      ["W2004972864", "Ditton et al.", "people report anger about crime more often than fear"],
      ["W1992237833", "Innes", "signal crimes: incidents read as warning signs"],
      ["W2136487122", "Jackson & Gray", "functional and dysfunctional worry about crime"],
      ["W4296513856", "Hart et al.", "review of 25 years of fear-of-crime measures"],
    ],
    env: [
      ["W2069708349", "Fisher & Nasar", "prospect, refuge and escape cues and fear on campus"],
      ["W2059367564", "Painter", "better street lighting, less fear and more street use after dark"],
      ["W2135721574", "Pain", "review: place, social relations and the fear of crime"],
      ["W2100206027", "Kuo & Sullivan", "vegetation and crime in inner-city housing"],
      ["W2023731194", "Stafford et al.", "fear of crime and poorer mental and physical health"],
      ["W2793852645", "Branas et al.", "citywide trial: restoring vacant land, violence and fear"],
      ["W3133695983", "Ceccato & Loukaitou-Sideris", "fear of sexual harassment on transit, worldwide"],
      ["W7226014647", "Knabe et al.", "meta-analysis of physical-environment interventions (MAXLab, preprint)"],
    ],
    tech: [
      ["W2043725046", "Toet & van Schaik", "disorder cues in a real and a virtual neighbourhood"],
      ["W1968147892", "Salesses et al.", "crowd-sourced safety ratings of street images"],
      ["W2080283548", "Solymosi et al.", "smartphone app maps fear in space and time"],
      ["W2735601511", "Castro-Toledo et al.", "heart rate and self-report in poorly lit public space"],
      ["W2890231632", "Zhang et al.", "machine learning predicts perceived safety from street view"],
      ["W4391558174", "McClanahan et al.", "VR: lighting and 'watching eyes' interventions (MAXLab)"],
      ["W4403707225", "Brands et al.", "VR experiment with survey and physiological measures"],
      ["W7203501747", "Brands et al.", "trait fearfulness shapes situational fear in VR"],
    ],
  };

  let DATA, P, BYID, THEMES, THEME, filtered = [], selected = null;
  const state = { strands: new Set(STRANDS), theme: "", ptype: "", y0: 1960, y1: 2026, key: true, q: "", sortK: "year", sortDir: -1, page: 0, view: "clusters", links: "sel" };
  const PAGE = 50;
  const $ = (s) => document.querySelector(s);
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const fmt = (n) => (n == null ? NA : n.toLocaleString("en-US"));

  fetch("papers.json?v=" + Date.now().toString().slice(0, 7)).then((r) => r.json()).then(init).catch((e) => { $("#lede").textContent = "Could not load papers.json (" + e + ")."; });

  function init(d) {
    DATA = d; P = d.papers; THEMES = d.meta.themes; THEME = {};
    THEMES.forEach((t) => (THEME[t.id] = t));
    BYID = new Map(P.map((p) => [p.id, p]));
    refreshColors();
    // cited-by lists
    P.forEach((p) => (p.citedBy = []));
    P.forEach((p) => p.refs.forEach((r) => { const q = BYID.get(r); if (q) q.citedBy.push(p.id); }));
    P.forEach((p) => { p._s = (p.title + " " + (p.authors_full || p.authors) + " " + p.journal + " " + p.findings + " " + (p.doi || "")).toLowerCase(); });

    const n = P.length, cl = P.filter((p) => p.era === "classic").length, key = P.filter((p) => p.key).length;
    const byS = (s) => P.filter((p) => p.strand === s).length;
    $("#lede").innerHTML = `${fmt(n)} papers: ${fmt(cl)} classics (before 2018) and ${fmt(n - cl)} recent papers (2018–2026), ${key} flagged as key literature. ` +
      `${fmt(byS("crim"))} come from criminology, ${fmt(byS("env"))} from environmental psychology, geography and health, and ${fmt(byS("tech"))} from work on methods and technology. Search, filter, and click any paper for its findings and DOI.`;
    $("#n-key2").textContent = key;
    $("#updated").textContent = `Data last updated ${d.meta.updated}. Sources: ${d.meta.source}.`;
    $("#eyebrow").textContent = `Literature map · updated ${d.meta.updated}`;

    buildStory(); buildTrend(); buildNew(); buildMap(); buildControls();
    document.querySelectorAll("button.inl").forEach((b) => b.addEventListener("click", () => openPanel(BYID.get(b.dataset.id))));
    fetch("labs.json?v=" + Date.now().toString().slice(0, 7)).then((r) => r.json()).then(buildLabs).catch((e) => { $("#lablist").innerHTML = `<li>Could not load labs.json (${esc(e)}).</li>`; });
    window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { refreshColors(); buildTrend(); draw(); });
    const hash = location.hash.match(/^#p=(\w+)/); if (hash && BYID.get(hash[1])) openPanel(BYID.get(hash[1]));
  }

  // ---------------------------------------------------------------- story
  function buildStory() {
    document.querySelectorAll(".miles").forEach((ol) => {
      ol.innerHTML = MILES[ol.dataset.strand].map(([id, who, what]) => {
        const p = BYID.get(id); if (!p) return "";
        return `<li><span class="y">${p.year}</span><button data-id="${id}"><b>${esc(who)}</b> <span class="what">${esc(what)}</span></button></li>`;
      }).join("");
    });
    document.querySelectorAll(".miles button").forEach((b) => b.addEventListener("click", () => openPanel(BYID.get(b.dataset.id))));
  }

  function buildTrend() {
    const el = $("#trend"); el.innerHTML = "";
    const W = 1100, H = 230, m = { l: 40, r: 230, t: 10, b: 26 };
    const years = d3.range(1965, 2027);
    const series = STRANDS.map((s) => ({ s, v: years.map((y) => P.filter((p) => p.strand === s && p.year === y).length) }));
    const x = d3.scaleLinear().domain([1965, 2026]).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0, d3.max(series, (d) => d3.max(d.v))]).nice().range([H - m.b, m.t]);
    const svg = d3.select(el).append("svg").attr("viewBox", `0 0 ${W} ${H}`);
    svg.append("g").attr("class", "grid").selectAll("line").data(y.ticks(4)).join("line").attr("x1", m.l).attr("x2", W - m.r).attr("y1", y).attr("y2", y);
    svg.append("g").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(12).tickFormat(d3.format("d")).tickSizeOuter(0));
    svg.append("g").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(4).tickSize(0)).select(".domain").remove();
    const line = d3.line().x((d, i) => x(years[i])).y((d) => y(d)).curve(d3.curveMonotoneX);
    series.forEach((d) => {
      svg.append("path").attr("d", line(d.v)).attr("fill", "none").attr("stroke", COLORS[d.s]).attr("stroke-width", 2);
    });
    // direct labels at line ends, nudged apart
    const ends = series.map((d) => ({ s: d.s, y: y(d.v[d.v.length - 2]) })).sort((a, b) => a.y - b.y);
    for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 14) ends[i].y = ends[i - 1].y + 14;
    ends.forEach((e) => {
      svg.append("circle").attr("cx", W - m.r + 8).attr("cy", e.y).attr("r", 4).attr("fill", COLORS[e.s]);
      svg.append("text").attr("x", W - m.r + 16).attr("y", e.y + 4).text(STRAND_LABEL[e.s]);
    });
    svg.append("text").attr("x", m.l).attr("y", H - 4).attr("class", "note").text("");
    // hover
    const hover = svg.append("g").style("display", "none");
    hover.append("line").attr("y1", m.t).attr("y2", H - m.b).attr("stroke", "currentColor").attr("opacity", .25);
    const ht = hover.append("text").attr("y", m.t + 10);
    svg.append("rect").attr("x", m.l).attr("y", m.t).attr("width", W - m.l - m.r).attr("height", H - m.t - m.b).attr("fill", "transparent")
      .on("mousemove", (ev) => {
        const [mx] = d3.pointer(ev); const yr = Math.round(x.invert(mx)); const i = yr - 1965; if (i < 0 || i >= years.length) return;
        hover.style("display", null).attr("transform", `translate(${x(yr)},0)`);
        ht.attr("x", x(yr) > W - 330 ? -230 : 6).text(`${yr}: ` + series.map((d) => `${STRAND_SHORT[d.s]} ${d.v[i]}`).join(" · "));
      }).on("mouseleave", () => hover.style("display", "none"));
  }

  function buildNew() {
    const fresh = DATA.meta.updated !== DATA.meta.baseline ? P.filter((p) => p.added === DATA.meta.updated) : [];
    let list, note;
    if (fresh.length) {
      list = fresh.sort((a, b) => (b.date || "").localeCompare(a.date || ""));
      note = `${fresh.length} papers added in the update of ${DATA.meta.updated}.`;
    } else {
      list = P.filter((p) => p.date).sort((a, b) => b.date.localeCompare(a.date)).slice(0, 12);
      note = `This is the first build (${DATA.meta.baseline}), so every paper is new; shown here are the most recently published ones. From the next weekly update, this lists the papers that update added.`;
    }
    $("#new-sub").textContent = note;
    $("#newlist").innerHTML = list.slice(0, 24).map((p) => `<li class="${p.strand}"><button data-id="${p.id}">${esc(p.title)}</button>${p.maxlab ? '<span class="mx">MAXLab</span>' : ""}<span class="meta">${esc(p.authors)} · ${esc(p.date || p.year)} · ${esc(THEME[p.theme].label)}</span></li>`).join("");
    document.querySelectorAll("#newlist button").forEach((b) => b.addEventListener("click", () => openPanel(BYID.get(b.dataset.id))));
  }

  // ------------------------------------------------------------- controls
  function buildControls() {
    $("#strandchips").innerHTML = STRANDS.map((s) => `<button class="chip" data-s="${s}" aria-pressed="true"><span class="dot" style="background:var(--${s})"></span>${STRAND_LABEL[s]}</button>`).join("");
    document.querySelectorAll("#strandchips .chip").forEach((b) => b.addEventListener("click", () => {
      const s = b.dataset.s; state.strands.has(s) ? state.strands.delete(s) : state.strands.add(s);
      if (!state.strands.size) STRANDS.forEach((x) => state.strands.add(x));
      document.querySelectorAll("#strandchips .chip").forEach((c) => c.setAttribute("aria-pressed", state.strands.has(c.dataset.s)));
      apply();
    }));
    const groups = STRAND_LABEL;
    $("#theme").innerHTML = '<option value="">All themes</option>' + Object.keys(groups).map((g) => `<optgroup label="${groups[g]}">` +
      THEMES.filter((t) => t.strand === g).map((t) => `<option value="${t.id}">${esc(t.label)} (${P.filter((p) => p.theme === t.id).length})</option>`).join("") + "</optgroup>").join("");
    const types = [...new Set(P.map((p) => p.type))].sort();
    $("#ptype").innerHTML = '<option value="">All types</option>' + types.map((t) => `<option>${esc(t)}</option>`).join("");
    const minY = d3.min(P, (p) => p.year || 2026); $("#y0").value = state.y0 = minY;
    const on = (sel, ev, fn) => $(sel).addEventListener(ev, fn);
    on("#theme", "change", (e) => { state.theme = e.target.value; apply(); });
    on("#ptype", "change", (e) => { state.ptype = e.target.value; apply(); });
    on("#y0", "change", (e) => { state.y0 = +e.target.value || minY; apply(); });
    on("#y1", "change", (e) => { state.y1 = +e.target.value || 2026; apply(); });
    const setScope = (k) => {
      state.key = k; $("#scope-key").setAttribute("aria-pressed", k); $("#scope-all").setAttribute("aria-pressed", !k);
      $("#scope-note").textContent = k ? "The curated core: classics, landmark reviews and the strongest recent work in each strand. Switch to all papers for the full map." : "Every relevant paper found. Faded dots are outside your filters.";
      apply();
    };
    $("#n-key").textContent = "(" + P.filter((p) => p.key).length + ")"; $("#n-all").textContent = "(" + fmt(P.length) + ")";
    on("#scope-key", "click", () => setScope(true)); on("#scope-all", "click", () => setScope(false));
    setScope(true);
    let t; on("#q", "input", (e) => { clearTimeout(t); t = setTimeout(() => { state.q = e.target.value.trim().toLowerCase(); apply(); }, 150); });
    on("#reset", "click", () => {
      Object.assign(state, { theme: "", ptype: "", y0: minY, y1: 2026, q: "", page: 0 }); STRANDS.forEach((s) => state.strands.add(s));
      $("#theme").value = ""; $("#ptype").value = ""; $("#y0").value = minY; $("#y1").value = 2026; $("#q").value = "";
      document.querySelectorAll("#strandchips .chip").forEach((c) => c.setAttribute("aria-pressed", "true")); apply();
    });
    document.querySelectorAll("[data-view]").forEach((b) => b.addEventListener("click", () => {
      state.view = b.dataset.view; document.querySelectorAll("[data-view]").forEach((c) => c.setAttribute("aria-pressed", c === b)); relayout();
    }));
    on("#links", "change", (e) => { state.links = e.target.value; draw(); });
    $("#legend").innerHTML = STRANDS.map((s) => `<span><i style="background:var(--${s})"></i>${STRAND_LABEL[s]}</span>`).join("");
    document.querySelectorAll("#tbl th[data-k] button").forEach((b) => b.addEventListener("click", () => {
      const k = b.parentElement.dataset.k;
      if (state.sortK === k) state.sortDir *= -1; else { state.sortK = k; state.sortDir = (k === "year" || k === "cites" || k === "key") ? -1 : 1; }
      document.querySelectorAll("#tbl th[data-k]").forEach((th) => th.removeAttribute("aria-sort"));
      b.parentElement.setAttribute("aria-sort", state.sortDir < 0 ? "descending" : "ascending");
      renderTable();
    }));
    on("#prev", "click", () => { if (state.page > 0) { state.page--; renderTable(); } });
    on("#next", "click", () => { if ((state.page + 1) * PAGE < filtered.length) { state.page++; renderTable(); } });
    on("#pclose", "click", closePanel);
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") closePanel(); });
  }

  function match(p) {
    return state.strands.has(p.strand) && (!state.theme || p.theme === state.theme) && (!state.ptype || p.type === state.ptype) &&
      (p.year == null || (p.year >= state.y0 && p.year <= state.y1)) && (!state.key || p.key) && (!state.q || p._s.includes(state.q));
  }
  function apply() {
    P.forEach((p) => (p._on = match(p)));
    filtered = P.filter((p) => p._on); state.page = 0;
    $("#count").textContent = `${fmt(filtered.length)} of ${fmt(P.length)} papers`;
    const td = state.theme && THEME[state.theme].desc;
    $("#theme-desc").hidden = !td; $("#theme-desc").textContent = td ? `${THEME[state.theme].label}: ${td}` : "";
    renderTable(); draw();
  }

  // ------------------------------------------------------------------ map
  let canvas, ctx, nodes, transform = d3.zoomIdentity, quad, hover = null, Wpx = 0, Hpx = 0, DPR = 1, sim;
  const R = (p) => 2.2 + Math.min(16, Math.sqrt(p.cites || 0) * 0.32);
  function buildMap() {
    canvas = $("#map"); ctx = canvas.getContext("2d");
    nodes = P.map((p) => { const c = CENTER[p.theme] || [500, 350]; return { p, x: c[0] + (Math.random() - .5) * 40, y: c[1] + (Math.random() - .5) * 40, r: R(p) }; });
    P.forEach((p, i) => (p._n = nodes[i]));
    resize(); window.addEventListener("resize", () => { resize(); draw(); });
    sim = d3.forceSimulation(nodes).alphaDecay(0.03).velocityDecay(0.35)
      .force("collide", d3.forceCollide((d) => d.r + 0.8).iterations(2)).stop();
    relayout(true);
    const zoom = d3.zoom().scaleExtent([0.4, 12]).on("zoom", (e) => { transform = e.transform; draw(); });
    d3.select(canvas).call(zoom).on("dblclick.zoom", null);
    canvas.addEventListener("mousemove", (e) => { const n = pick(e); if (n !== hover) { hover = n; draw(); } tip(e, n); });
    canvas.addEventListener("mouseleave", () => { hover = null; tip(null); draw(); });
    canvas.addEventListener("click", (e) => { const n = pick(e); if (n) openPanel(n.p); });
  }
  function resize() {
    DPR = window.devicePixelRatio || 1; const b = canvas.getBoundingClientRect(); Wpx = b.width; Hpx = b.height;
    canvas.width = Wpx * DPR; canvas.height = Hpx * DPR;
  }
  function worldFit() { // scale world (1040 × 720) into the canvas
    const s = Math.min(Wpx / 1060, Hpx / 740); return { s, ox: (Wpx - 1040 * s) / 2 + 10 * s, oy: (Hpx - 720 * s) / 2 + 10 * s };
  }
  const TL = { x0: 250, x1: 1030 };
  function yearX(y) { const yy = Math.max(1965, y || 1965); return TL.x0 + (yy - 1965) / (2026 - 1965) * (TL.x1 - TL.x0); }
  const ROWS = () => THEMES.map((t) => t.id);
  function rowY(theme) { const r = ROWS(); return 20 + (r.indexOf(theme) + 0.5) * (680 / r.length); }
  function relayout(first) {
    if (state.view === "clusters") {
      sim.force("x", d3.forceX((d) => (CENTER[d.p.theme] || [500])[0]).strength(0.09))
        .force("y", d3.forceY((d) => (CENTER[d.p.theme] || [0, 350])[1]).strength(0.09))
        .force("collide", d3.forceCollide((d) => d.r + 0.8).iterations(2));
    } else {
      nodes.forEach((n) => (n.rT = Math.max(1.6, n.r * 0.55)));
      sim.force("x", d3.forceX((d) => yearX(d.p.year)).strength(0.6))
        .force("y", d3.forceY((d) => rowY(d.p.theme)).strength(0.25))
        .force("collide", d3.forceCollide((d) => d.rT + 0.4).iterations(2));
    }
    sim.alpha(1);
    for (let i = 0; i < (first ? 260 : 200); i++) sim.tick();
    quad = d3.quadtree(nodes, (d) => d.x, (d) => d.y);
    draw();
  }
  function toScreen(x, y) { const f = worldFit(); return transform.apply([f.ox + x * f.s, f.oy + y * f.s]); }
  function pick(e) {
    const b = canvas.getBoundingClientRect(); const [sx, sy] = transform.invert([e.clientX - b.left, e.clientY - b.top]); const f = worldFit();
    const wx = (sx - f.ox) / f.s, wy = (sy - f.oy) / f.s;
    let best = null, bd = 1e9;
    quad.visit((q, x0, y0, x1, y1) => {
      if (!q.length) { let d = q; do { const n = d.data; if (n.p._on) { const dist = Math.hypot(n.x - wx, n.y - wy) - rad(n); if (dist < bd) { bd = dist; best = n; } } } while ((d = d.next)); }
      return x0 > wx + 20 || x1 < wx - 20 || y0 > wy + 20 || y1 < wy - 20;
    });
    return bd < 4 / (worldFit().s * transform.k) + 2 ? best : null;
  }
  const rad = (n) => (state.view === "clusters" ? n.r : n.rT);
  function tip(e, n) {
    const t = $("#tip"); if (!e || !n) { t.hidden = true; return; }
    const b = canvas.getBoundingClientRect();
    t.innerHTML = `<b>${esc(n.p.title)}</b><span>${esc(n.p.authors)} (${n.p.year || NA}) · ${esc(THEME[n.p.theme].label)} · cited ${fmt(n.p.cites)}</span>`;
    t.hidden = false; let x = e.clientX - b.left + 14, y = e.clientY - b.top + 14;
    if (x > Wpx - 350) x -= 360; if (y > Hpx - 80) y -= 90; t.style.left = x + "px"; t.style.top = y + "px";
  }
  function draw() {
    if (!ctx || !nodes) return;
    const f = worldFit(), k = transform.k;
    ctx.setTransform(DPR, 0, 0, DPR, 0, 0); ctx.clearRect(0, 0, Wpx, Hpx);
    ctx.save(); ctx.translate(transform.x, transform.y); ctx.scale(k, k); ctx.translate(f.ox, f.oy); ctx.scale(f.s, f.s);
    const fg = getComputedStyle(document.documentElement).getPropertyValue("--fg").trim();
    const muted = getComputedStyle(document.documentElement).getPropertyValue("--muted").trim();
    const surf = getComputedStyle(document.documentElement).getPropertyValue("--surface").trim();
    // timeline axes
    if (state.view === "timeline") {
      ctx.font = "11px " + css.getPropertyValue("--mono"); ctx.fillStyle = muted; ctx.strokeStyle = muted; ctx.globalAlpha = .25; ctx.lineWidth = 1 / (f.s * k);
      for (let y = 1970; y <= 2025; y += 5) { const x = yearX(y); ctx.beginPath(); ctx.moveTo(x, 10); ctx.lineTo(x, 700); ctx.stroke(); }
      ctx.globalAlpha = 1;
      for (let y = 1970; y <= 2025; y += 10) ctx.fillText(String(y), yearX(y) - 12, 712);
      ctx.fillText("≤1965", yearX(1965) - 14, 712);
    }
    // links
    const linkset = [];
    if (state.links === "all") P.forEach((p) => p._on && p.refs.forEach((r) => { const q = BYID.get(r); if (q && q._on) linkset.push([p, q, 0.05]); }));
    else if (state.links === "key") P.forEach((p) => p.key && p._on && p.refs.forEach((r) => { const q = BYID.get(r); if (q && q.key && q._on) linkset.push([p, q, 0.45]); }));
    const focus = selected || (hover && hover.p);
    if (focus) { focus.refs.forEach((r) => { const q = BYID.get(r); if (q) linkset.push([focus, q, 0.7]); }); focus.citedBy.forEach((r) => { const q = BYID.get(r); if (q) linkset.push([q, focus, 0.7]); }); }
    ctx.lineWidth = 0.6 / (f.s * Math.sqrt(k));
    linkset.forEach(([a, b, al]) => { ctx.globalAlpha = al; ctx.strokeStyle = (al > 0.5) ? fg : muted; ctx.beginPath(); ctx.moveTo(a._n.x, a._n.y); ctx.lineTo(b._n.x, b._n.y); ctx.stroke(); });
    ctx.globalAlpha = 1;
    const linked = new Set(); if (focus) { focus.refs.forEach((r) => linked.add(r)); focus.citedBy.forEach((r) => linked.add(r)); }
    // nodes: faded first
    const ordered = nodes.slice().sort((a, b) => (a.p._on - b.p._on) || (a.p.key - b.p.key));
    for (const n of ordered) {
      const p = n.p, r = rad(n);
      ctx.globalAlpha = p._on ? (focus && !linked.has(p.id) && p !== focus ? 0.35 : 0.88) : 0.07;
      ctx.beginPath(); ctx.arc(n.x, n.y, r, 0, 6.2832); ctx.fillStyle = COLORS[p.strand]; ctx.fill();
      ctx.lineWidth = 0.6 / (f.s * Math.sqrt(k)); ctx.strokeStyle = surf; ctx.stroke();
      if (p.key && p._on) { ctx.globalAlpha = 1; ctx.lineWidth = 1.6 / (f.s * Math.sqrt(k)); ctx.strokeStyle = fg; ctx.beginPath(); ctx.arc(n.x, n.y, r + 1.6, 0, 6.2832); ctx.stroke(); }
    }
    ctx.globalAlpha = 1;
    if (focus) { const n = focus._n; ctx.lineWidth = 2.2 / (f.s * k); ctx.strokeStyle = fg; ctx.beginPath(); ctx.arc(n.x, n.y, rad(n) + 3, 0, 6.2832); ctx.stroke(); }
    // theme labels
    const fs = 12.5 / (f.s * Math.min(k, 3));
    ctx.font = `700 ${fs}px ` + css.getPropertyValue("--body"); ctx.textAlign = state.view === "clusters" ? "center" : "left";
    ctx.lineJoin = "round";
    THEMES.forEach((t) => {
      const cnt = filtered.filter((p) => p.theme === t.id).length;
      let x, y;
      if (state.view === "clusters") { const c = CENTER[t.id]; const ns = nodes.filter((n) => n.p.theme === t.id); if (!ns.length) return; x = c[0]; y = d3.min(ns, (n) => n.y) - 6 / f.s; }
      else { x = 2; y = rowY(t.id) + 4; }
      const label = (state.view === "clusters" ? t.label.split(":")[0] : t.label.split(":")[0].slice(0, 30)) + ` (${cnt})`;
      ctx.lineWidth = 3.5 / (f.s * Math.min(k, 3)); ctx.strokeStyle = surf; ctx.strokeText(label, x, y);
      ctx.fillStyle = COLORS[t.strand]; ctx.globalAlpha = (state.theme && state.theme !== t.id) ? 0.35 : 1; ctx.fillText(label, x, y); ctx.globalAlpha = 1;
    });
    ctx.restore();
  }

  // ---------------------------------------------------------------- table
  const naCell = (v) => (v == null || v === NA ? '<span class="na">n/a</span>' : esc(v));
  function renderTable() {
    const k = state.sortK, d = state.sortDir;
    filtered.sort((a, b) => {
      let x = a[k], y = b[k];
      if (k === "theme") { x = THEME[a.theme].label; y = THEME[b.theme].label; }
      if (k === "authors") { x = a.author_sort || a.authors; y = b.author_sort || b.authors; }
      if (x == null || x === NA) return 1; if (y == null || y === NA) return -1;
      if (typeof x === "string") return x.localeCompare(y) * d;
      return ((x > y) - (x < y)) * d || (b.cites || 0) - (a.cites || 0);
    });
    const rows = filtered.slice(state.page * PAGE, (state.page + 1) * PAGE);
    $("#tbl tbody").innerHTML = rows.map((p) => `<tr data-id="${p.id}">
      <td class="num">${p.year || NA}</td><td>${esc(p.authors)}</td><td class="ttl">${esc(p.title)}${p.maxlab ? ' <span class="mx">MAXLab</span>' : ""}</td><td class="jr">${naCell(p.journal)}</td>
      <td>${naCell(p.discipline)}</td><td>${naCell(p.type)}</td><td class="mt">${naCell(p.method)}</td><td>${naCell(p.sample)}</td>
      <td class="fnd">${naCell(p.findings)}</td><td><span class="tag"><i style="background:var(--${p.strand})"></i>${esc(THEME[p.theme].label)}</span></td>
      <td class="num">${fmt(p.cites)}</td><td>${p.key ? '<span class="keyb">KEY</span>' : ""}</td>
      <td class="lnk">${p.url ? `<a href="${esc(p.url)}" target="_blank" rel="noopener">${p.doi ? "DOI" : "Link"}</a>` : ""}</td></tr>`).join("") ||
      '<tr><td colspan="13" class="na">No papers match these filters.</td></tr>';
    document.querySelectorAll("#tbl tbody tr[data-id]").forEach((tr) => tr.addEventListener("click", (e) => { if (e.target.tagName !== "A") openPanel(BYID.get(tr.dataset.id)); }));
    const pages = Math.max(1, Math.ceil(filtered.length / PAGE));
    $("#pageinfo").textContent = `Page ${state.page + 1} of ${pages}`;
    $("#prev").disabled = state.page === 0; $("#next").disabled = state.page + 1 >= pages;
  }

  // ------------------------------------------------------------------ labs
  function buildLabs(L) {
    $("#labs-checked").textContent = L.checked;
    const labs = L.labs.slice().sort((a, b) => (b.maxlab ? 1 : 0) - (a.maxlab ? 1 : 0) || a.country.localeCompare(b.country) || a.city.localeCompare(b.city));
    $("#lablist").innerHTML = labs.map((l, i) => `<li data-i="${i}"><a href="${esc(l.url)}" target="_blank" rel="noopener">${esc(l.name)}</a>${l.maxlab ? '<span class="mx">MAXLab</span>' : ""}
      <span class="where">${l.pi && l.pi !== l.name ? esc(l.pi) + " · " : ""}${esc(l.institution)} · ${esc(l.city)}, ${esc(l.country)}</span><span class="focus">${esc(l.focus)}</span></li>`).join("");
    const el = $("#labmap"); el.innerHTML = "";
    fetch("world-110m.json").then((r) => r.json()).then((world) => {
      const W = 960, H = 470;
      const land = topojson.feature(world, world.objects.countries);
      const proj = d3.geoEqualEarth().fitExtent([[6, 6], [W - 6, H - 6]], { type: "Sphere" });
      const path = d3.geoPath(proj);
      const svg = d3.select(el).append("svg").attr("viewBox", `0 0 ${W} ${H}`);
      svg.append("path").attr("class", "sphere").attr("d", path({ type: "Sphere" }));
      svg.append("path").attr("class", "land").attr("d", path(land));
      // Europe inset in the empty South Pacific
      const box = [[14, 250], [300, 458]];
      const projE = d3.geoMercator().fitExtent([[box[0][0] + 4, box[0][1] + 4], [box[1][0] - 4, box[1][1] - 4]],
        { type: "MultiPoint", coordinates: [[-10, 36.5], [20, 60.5]] });
      const pathE = d3.geoPath(projE);
      svg.append("clipPath").attr("id", "euclip").append("rect").attr("x", box[0][0]).attr("y", box[0][1]).attr("width", box[1][0] - box[0][0]).attr("height", box[1][1] - box[0][1]);
      svg.append("rect").attr("x", box[0][0]).attr("y", box[0][1]).attr("width", box[1][0] - box[0][0]).attr("height", box[1][1] - box[0][1]).attr("fill", "var(--surface)").attr("stroke", "var(--line)");
      svg.append("path").attr("class", "land").attr("clip-path", "url(#euclip)").attr("d", pathE(land));
      svg.append("text").attr("x", box[0][0] + 8).attr("y", box[0][1] + 16).attr("class", "inset-label").text("Europe");
      const inEU = (l) => l.lon > -12 && l.lon < 30 && l.lat > 35 && l.lat < 62;
      const pts = [];
      labs.forEach((l, i) => {
        const [x, y] = proj([l.lon, l.lat]); pts.push({ l, i, x, y, r: inEU(l) ? 3.5 : 6 });
        if (inEU(l)) { const [ex, ey] = projE([l.lon, l.lat]); pts.push({ l, i, x: ex, y: ey, r: l.maxlab ? 7.5 : 6, inset: true }); }
      });
      const seen = {}; // spread labs that share a city
      pts.filter((d) => d.inset).forEach((d) => { const k = Math.round(d.x / 8) + ":" + Math.round(d.y / 8); const n = seen[k] = (seen[k] || 0) + 1; d.x += (n - 1) * 13; });
      if (pts.some((d) => d.inset)) svg.append("path").attr("d", path({ type: "LineString", coordinates: [[-10, 36.5], [-10, 60.5], [25, 60.5], [25, 36.5], [-10, 36.5]] })).attr("fill", "none").attr("stroke", "var(--muted)").attr("stroke-dasharray", "2 2");
      const dots = svg.append("g").selectAll("circle").data(pts).join("circle").attr("class", (d) => "lab" + (d.l.maxlab ? " mx-lab" : ""))
        .attr("cx", (d) => d.x).attr("cy", (d) => d.y).attr("r", (d) => d.r).attr("tabindex", (d) => (d.r > 4 ? 0 : -1)).attr("role", "link")
        .attr("aria-label", (d) => `${d.l.name}, ${d.l.city}`);
      dots.append("title").text((d) => `${d.l.name} (${d.l.institution}, ${d.l.city}): ${d.l.focus}`);
      const pick = (i) => {
        dots.classed("on", (d) => d.i === i);
        document.querySelectorAll("#lablist li").forEach((li) => li.classList.toggle("on", +li.dataset.i === i));
        const li = document.querySelector(`#lablist li[data-i="${i}"]`); if (li) li.scrollIntoView({ block: "nearest", behavior: "smooth" });
      };
      dots.on("click", (ev, d) => pick(d.i)).on("keydown", (ev, d) => { if (ev.key === "Enter") window.open(d.l.url, "_blank", "noopener"); });
      document.querySelectorAll("#lablist li").forEach((li) => li.addEventListener("mouseenter", () => dots.classed("on", (d) => d.i === +li.dataset.i)));
    }).catch((e) => { el.textContent = "Could not load the world map (" + e + ")."; });
  }

  // ---------------------------------------------------------------- panel
  function openPanel(p) {
    if (!p) return; selected = p; draw();
    const t = THEME[p.theme];
    const li = (ids) => ids.map((i) => BYID.get(i)).filter(Boolean).sort((a, b) => (b.cites || 0) - (a.cites || 0)).slice(0, 12)
      .map((q) => `<li><button data-id="${q.id}">${esc(q.authors)} (${q.year || NA})</button> ${esc(q.title)}</li>`).join("");
    $("#pbody").innerHTML = `
      <span class="eyebrow" style="color:var(--${p.strand})">${esc(STRAND_LABEL[p.strand])} · ${esc(t.label)}</span>
      <h3 id="p-title">${esc(p.title)}</h3>
      <p class="by">${esc(p.authors_full || p.authors)} · ${p.year || NA} · <i>${esc(p.journal)}</i>${p.key ? ' · <span class="keyb">KEY</span>' : ""}${p.maxlab ? ' <span class="mx">MAXLab</span>' : ""}</p>
      <div class="fnd"><b>Key findings.</b> ${naCell(p.findings)}<small>${p.findings_source === "curated" ? "Written by hand (no abstract available)." : p.findings === NA ? "The abstract does not state findings, or there is no abstract." : "Verbatim from the abstract."}</small></div>
      <div class="acts">${p.url ? `<a href="${esc(p.url)}" target="_blank" rel="noopener">${p.doi ? "DOI: " + esc(p.doi) : "Publisher page"} ↗</a>` : ""}<a href="#p=${p.id}">Link to this paper</a></div>
      <dl><dt>Type</dt><dd>${naCell(p.type)}</dd><dt>Method</dt><dd>${naCell(p.method)}</dd><dt>Sample</dt><dd>${naCell(p.sample)}</dd>
      <dt>Discipline</dt><dd>${naCell(p.discipline)}</dd><dt>Cited by</dt><dd>${fmt(p.cites)} (OpenAlex)</dd><dt>Era</dt><dd>${p.era === "classic" ? "Classic (before 2018)" : "Recent (2018–2026)"}</dd></dl>
      ${p.summary && p.summary !== NA ? `<h4>From the abstract</h4><p class="abs">${esc(p.summary)}</p>` : ""}
      ${p.refs.length ? `<h4>Cites in this map (${p.refs.length})</h4><ul>${li(p.refs)}</ul>` : ""}
      ${p.citedBy.length ? `<h4>Cited in this map by (${p.citedBy.length})</h4><ul>${li(p.citedBy)}</ul>` : ""}`;
    document.querySelectorAll("#pbody ul button").forEach((b) => b.addEventListener("click", () => openPanel(BYID.get(b.dataset.id))));
    $("#panel").hidden = false; $("#pclose").focus();
  }
  function closePanel() { $("#panel").hidden = true; selected = null; draw(); }
})();
