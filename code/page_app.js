const R = /*RESULTS*/;
const SITE = /*SITE*/;
const WORLD = /*WORLD*/;
const CITIES = /*CITIES*/;
const CMETA = /*COUNTRIES*/;
const fmt = n => n == null || n === "" ? "n/a" : Math.round(n).toLocaleString("en-GB");
const f1 = n => n == null ? "n/a" : (n < 10 ? n.toFixed(1) : Math.round(n).toLocaleString("en-GB"));
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const tip = document.getElementById("tip");
function showTip(h, x, y) { tip.innerHTML = h; tip.style.display = "block"; const w = tip.offsetWidth; x = Math.max(w / 2 + 8, Math.min(innerWidth - w / 2 - 8, x)); tip.style.left = x + scrollX + "px"; tip.style.top = y + scrollY + "px"; }
function hideTip() { tip.style.display = "none"; }
document.addEventListener("click", hideTip);
const NS = "http://www.w3.org/2000/svg";
const el = (t, a, p) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); if (p) p.appendChild(e); return e; };
const lbl = (svg, x, y, s, cls = "lab", anchor = "start") => { const t = el("text", { x, y, class: cls, "text-anchor": anchor }, svg); t.textContent = s; return t; };
const redraws = [];
function resp(box, render) { let last = 0; const go = force => { const w = Math.max(280, Math.round(box.clientWidth)); if (!force && Math.abs(w - last) < 4) return; last = w; box.innerHTML = ""; render(w, w < 560); }; new ResizeObserver(() => go()).observe(box); go(); redraws.push(() => go(true)); }
const isDark = () => { const r = document.documentElement; return r.dataset.theme ? r.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches; };
const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const small = () => innerWidth < 900;

/* ---------- data ---------- */
const FATES = SITE.fates, FCOL = FATES.map(f => f[2]), FNAME = FATES.map(f => f[1]);
const KIND = SITE.kinds, OPENC = "#8A857C";
const G = SITE.games.map((a, i) => ({ i, key: a[0], year: a[1], season: a[2], city: a[3], country: a[4], region: a[5], open: a[6], close: a[7], held: a[8], n: a[9], built: a[10],
  located: a[11], med: a[12], max: a[13], far: a[14], clat: a[15], clon: a[16], fates: a[17], note: a[18], reused: a[19], hlat: a[20], hlon: a[21] }));
const V = SITE.venues.map((a, i) => ({ i, name: a[0], lat: a[1], lon: a[2], kind: a[3], fate: a[4], games: a[5], cap: a[6], opened: a[7], sports: a[8], ev: a[9], src: a[10], wiki: a[11] }));
const fam = g => g.season.startsWith("Youth") ? "Youth" : g.season;
const SCOL = { Summer: "#C8322B", Winter: "#2F5FA7", "Youth Summer": "#E0A11B", "Youth Winter": "#2E9A8C" };
const gname = g => `${g.city.replace("Milan and Cortina d'Ampezzo", "Milan Cortina")} ${g.year}`;
const gfull = g => `${gname(g)}${g.season === "Summer" ? "" : g.season === "Winter" ? " (Winter)" : g.season === "Youth Summer" ? " (Youth)" : " (Youth Winter)"}`;
const DMON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const dstr = d => { if (!d) return ""; const [y, m, dd] = d.split("-"); return `${+dd} ${DMON[+m - 1]} ${y}`; };
function hav(a, b, c, d) { const r = Math.PI / 180, p1 = a * r, p2 = c * r, dl = (d - b) * r, dp = p2 - p1; const h = Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2; return 12742 * Math.asin(Math.sqrt(h)); }
const vdist = (v, g) => v.lat == null ? null : hav(g.clat, g.clon, v.lat, v.lon);
const coreR = g => Math.max(25, Math.min(400, 4 * (g.med || 10)));   // the view: venues within four times the median distance, between 25 and 400 km

/* hero mark: an athletics track drawn half solid, half dashed */
(function () {
  const g = document.getElementById("heroMark");
  el("rect", { x: 10, y: 34, width: 100, height: 56, rx: 28, fill: "none", stroke: "currentColor", "stroke-width": 3 }, g);
  el("rect", { x: 22, y: 44, width: 76, height: 36, rx: 18, fill: "none", stroke: "#C8322B", "stroke-width": 3, "stroke-dasharray": "7 6" }, g);
  el("line", { x1: 60, y1: 44, x2: 60, y2: 80, stroke: "currentColor", "stroke-width": 2 }, g);
  el("circle", { cx: 60, cy: 62, r: 5, fill: "#2E8B57" }, g);
  el("path", { d: "M60 34 L60 12 L78 18 L60 24", fill: "#C8322B", stroke: "currentColor", "stroke-width": 1.6 }, g);
})();

/* ---------- state ---------- */
const S = { season: "all", mode: "all", gi: G.findIndex(g => g.key === "2024 Summer"), fates: new Set([...FATES.keys(), -1]), sel: null, play: null };
const LYDEF = { base: "grey", labels: false, borders: true, cnames: false, cities: true, vnames: true, built: true, open: true, centre: true, size: 1 };
const LY = { ...LYDEF };
try { Object.assign(LY, JSON.parse(localStorage.getItem("ov_layers") || "{}")); } catch (e) {}
const saveLY = () => { try { localStorage.setItem("ov_layers", JSON.stringify(LY)); } catch (e) {} };
const inSeason = g => S.season === "all" || fam(g) === S.season;
const LIST = () => G.filter(inSeason);
function visible() {
  return V.filter(v => {
    if (v.lat == null) return false;
    if (v.kind === 0 ? !(LY.built && S.fates.has(v.fate)) : !(LY.open && S.fates.has(-1))) return false;
    return S.mode === "all" ? v.games.some(gi => inSeason(G[gi])) : v.games.includes(S.gi);
  });
}
function coreBounds(g) {
  const vs = V.filter(v => v.games.includes(g.i) && v.lat != null && vdist(v, g) <= coreR(g));
  const pts = vs.map(v => [v.lon, v.lat]); pts.push([g.clon, g.clat]);
  let x0 = Math.min(...pts.map(p => p[0])), x1 = Math.max(...pts.map(p => p[0])), y0 = Math.min(...pts.map(p => p[1])), y1 = Math.max(...pts.map(p => p[1]));
  const px = Math.max(.02, (x1 - x0) * .08), py = Math.max(.015, (y1 - y0) * .08);
  return [[x0 - px, y0 - py], [x1 + px, y1 + py]];
}

/* ---------- popup content ---------- */
function popupHtml(v) {
  const kind = v.kind === 0 ? "Building or built sports ground" : KIND[v.kind];
  const rows = [];
  rows.push(["Games", v.games.map(gi => `<span class="chip" data-g="${gi}">${esc(gfull(G[gi]))}</span>`).join("")]);
  if (v.sports && v.sports.length) rows.push(["Sports", esc(v.sports.join(", ")) + ' <small style="color:var(--muted)">(named with the Olympics in the intro)</small>']);
  if (v.cap) rows.push(["Capacity", fmt(v.cap) + " (Wikidata)"]);
  if (v.opened) rows.push(["Opened", v.opened + " (Wikidata)"]);
  if (S.mode === "one" && v.games.includes(S.gi)) { const d = vdist(v, G[S.gi]); if (d != null) rows.push(["From middle", `${f1(d)} km (${esc(gname(G[S.gi]))})`]); }
  let fate = "";
  if (v.kind === 0) {
    const fc = v.fate >= 0 ? FCOL[v.fate] : "#999";
    fate = `<div style="margin-top:6px"><span class="dot" style="background:${fc}"></span><b>${esc(FNAME[v.fate])}</b></div>` +
      (v.ev ? (v.src === "wikidata" ? `<div style="margin:3px 0">${esc(v.ev.replace("Wikidata: ", "Wikidata records: "))}</div>` : `<q>${esc(v.ev)}</q><small style="color:var(--muted)">From the article's intro, English Wikipedia (CC BY-SA 4.0)</small>`) : `<small style="color:var(--muted)">Neither Wikidata nor the article's intro says clearly.</small>`);
  } else fate = `<div style="margin-top:6px;color:var(--muted)">An open air site or place, so no fate is assessed.</div>`;
  const url = "https://en.wikipedia.org/wiki/" + v.wiki;
  return `<b class="t">${esc(v.name)}</b><div class="al">${esc(kind)}</div><table>${rows.map(r => `<tr><td>${r[0]}</td><td>${r[1]}</td></tr>`).join("")}</table>${fate}<div style="margin-top:6px"><a href="${url}" target="_blank" rel="noopener">Wikipedia article</a></div>`;
}
function wirePopup(root) { root.querySelectorAll("[data-g]").forEach(c => c.onclick = e => { e.stopPropagation(); chooseGames(+c.dataset.g, true); }); }

/* ---------- MapLibre map ---------- */
const ESRI = "https://server.arcgisonline.com/ArcGIS/rest/services/";
let map = null, mapOK = false, popup = null, FB = null;
const HOME_B = [[-132, -46], [168, 66]];
const HOME = () => ({ bounds: HOME_B, fitBoundsOptions: { padding: 8 } });
function vGeo() {
  return { type: "FeatureCollection", features: visible().map(v => ({ type: "Feature", properties: { i: v.i, k: v.kind, c: v.kind === 0 ? FCOL[v.fate] : OPENC, s: v.kind === 0 ? (v.fate === 6 ? 0 : 1) : 0 },
    geometry: { type: "Point", coordinates: [v.lon, v.lat] } })) };
}
function ringGeo() {
  const F = [];
  if (S.mode === "one" && LY.centre) {
    const g = G[S.gi], r = Math.max(.2, g.med || 0) / 6371, p0 = g.clat * Math.PI / 180, l0 = g.clon * Math.PI / 180, ring = [];
    for (let k = 0; k <= 96; k++) { const b = 2 * Math.PI * k / 96; const p = Math.asin(Math.sin(p0) * Math.cos(r) + Math.cos(p0) * Math.sin(r) * Math.cos(b));
      const l = l0 + Math.atan2(Math.sin(b) * Math.sin(r) * Math.cos(p0), Math.cos(r) - Math.sin(p0) * Math.sin(p)); ring.push([l * 180 / Math.PI, p * 180 / Math.PI]); }
    F.push({ type: "Feature", properties: { t: "ring" }, geometry: { type: "LineString", coordinates: ring } });
    F.push({ type: "Feature", properties: { t: "mid" }, geometry: { type: "Point", coordinates: [g.clon, g.clat] } });
  }
  return { type: "FeatureCollection", features: F };
}
const rad = () => ["interpolate", ["linear"], ["zoom"], 0, 2.1 * LY.size, 3, 3 * LY.size, 7, 4.6 * LY.size, 11, 6.5 * LY.size];
function initMap() {
  const box = document.getElementById("map");
  if (!window.maplibregl) { box.insertAdjacentHTML("beforeend", '<div class="mapfail">The interactive map library could not load here (it comes from cdn.jsdelivr.net), so this is a simpler map drawn from Natural Earth outlines. Click a dot for details; the Games selector, filters and charts all still work.</div>'); fallback(); return; }
  try {
    map = new maplibregl.Map({ container: "map", ...HOME(), minZoom: 0, maxZoom: 15, attributionControl: false, dragRotate: false, pitchWithRotate: false, renderWorldCopies: true,
      style: { version: 8, sources: {}, layers: [{ id: "bg", type: "background", paint: { "background-color": css("--sea") } }] } });
  } catch (e) { box.insertAdjacentHTML("beforeend", '<div class="mapfail">This browser could not start the interactive map (it needs WebGL), so this is a simpler map drawn from Natural Earth outlines.</div>'); fallback(); return; }
  window.map = map;
  map.touchZoomRotate.disableRotation();
  map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "bottom-right");
  map.addControl(new maplibregl.AttributionControl({ compact: true, customAttribution: "Data: English Wikipedia (CC BY-SA 4.0), Wikidata (CC0) · Natural Earth" }), "bottom-left");
  map.addControl(new maplibregl.ScaleControl({ unit: "metric" }), "bottom-left");
  map.on("error", () => { /* offline tiles: the plain base map still works */ });
  map.on("load", () => {
    mapOK = true;
    const at = document.querySelector(".maplibregl-ctrl-attrib.maplibregl-compact"); if (at) { at.classList.remove("maplibregl-compact-show"); at.removeAttribute("open"); }
    map.addSource("world", { type: "geojson", data: WORLD });
    const t = isDark() ? "Dark" : "Light";
    map.addSource("grey", { type: "raster", tiles: [`${ESRI}Canvas/World_${t}_Gray_Base/MapServer/tile/{z}/{y}/{x}`], tileSize: 256, maxzoom: 16, attribution: "Tiles &copy; Esri, HERE, Garmin, &copy; OpenStreetMap contributors" });
    map.addSource("greyref", { type: "raster", tiles: [`${ESRI}Canvas/World_${t}_Gray_Reference/MapServer/tile/{z}/{y}/{x}`], tileSize: 256, maxzoom: 16 });
    map.addSource("sat", { type: "raster", tiles: [`${ESRI}World_Imagery/MapServer/tile/{z}/{y}/{x}`], tileSize: 256, maxzoom: 18, attribution: "Imagery &copy; Esri, Maxar, Earthstar Geographics" });
    map.addSource("ven", { type: "geojson", data: vGeo() });
    map.addSource("ring", { type: "geojson", data: ringGeo() });
    map.addLayer({ id: "land", type: "fill", source: "world", paint: { "fill-color": css("--land") } });
    map.addLayer({ id: "grey", type: "raster", source: "grey", layout: { visibility: "none" } });
    map.addLayer({ id: "sat", type: "raster", source: "sat", layout: { visibility: "none" } });
    map.addLayer({ id: "borders", type: "line", source: "world", paint: { "line-color": css("--coast"), "line-width": ["interpolate", ["linear"], ["zoom"], 0, .3, 5, .9], "line-opacity": .9 } });
    map.addLayer({ id: "greyref", type: "raster", source: "greyref", layout: { visibility: "none" } });
    map.addLayer({ id: "ringl", type: "line", source: "ring", filter: ["==", ["get", "t"], "ring"], paint: { "line-color": css("--fg"), "line-width": 1.4, "line-dasharray": [3, 2], "line-opacity": .7 } });
    map.addLayer({ id: "vopen", type: "circle", source: "ven", filter: ["!=", ["get", "k"], 0], paint: { "circle-radius": rad(), "circle-color": "rgba(0,0,0,0)", "circle-stroke-color": OPENC, "circle-stroke-width": 1.8 } });
    map.addLayer({ id: "vbuilt", type: "circle", source: "ven", filter: ["==", ["get", "k"], 0], layout: { "circle-sort-key": ["get", "s"] }, paint: { "circle-radius": rad(), "circle-color": ["get", "c"], "circle-opacity": .9,
      "circle-stroke-color": isDark() ? "#11151B" : "#FFFFFF", "circle-stroke-width": .9 } });
    map.addLayer({ id: "vsel", type: "circle", source: "ven", filter: ["==", ["get", "i"], -1], paint: { "circle-radius": ["+", rad(), 3], "circle-color": "rgba(0,0,0,0)", "circle-stroke-color": isDark() ? "#fff" : "#111", "circle-stroke-width": 2.4 } });
    map.addLayer({ id: "mid", type: "circle", source: "ring", filter: ["==", ["get", "t"], "mid"], paint: { "circle-radius": 5, "circle-color": css("--fg"), "circle-stroke-color": isDark() ? "#11151B" : "#fff", "circle-stroke-width": 2 } });
    applyLayers();
    const hitL = () => ["vbuilt", "vopen"].filter(l => map.getLayoutProperty(l, "visibility") !== "none");
    map.on("mousemove", e => {
      const f = map.queryRenderedFeatures(e.point, { layers: hitL() })[0];
      map.getCanvas().style.cursor = f ? "pointer" : ""; if (!f) return hideTip();
      const v = V[f.properties.i], r = map.getContainer().getBoundingClientRect();
      showTip(`<b>${esc(v.name)}</b><br>${v.games.map(gi => esc(gname(G[gi]))).join(", ")}<br>${v.kind === 0 ? esc(FNAME[v.fate]) : esc(KIND[v.kind])}`, r.left + e.point.x, r.top + e.point.y);
    });
    map.on("mouseout", hideTip);
    map.on("click", e => { const f = map.queryRenderedFeatures(e.point, { layers: hitL() })[0]; hideTip(); if (f) pickVenue(f.properties.i, { fly: false }); });
    map.on("moveend", placeNames);
    refresh(true);
  });
  layerControl();
}
function applyLayers() {
  if (!mapOK) { if (FB) FB.draw(); return; }
  const vis = (id, on) => map.setLayoutProperty(id, "visibility", on ? "visible" : "none");
  vis("grey", LY.base === "grey"); vis("sat", LY.base === "satellite"); vis("greyref", LY.labels && LY.base !== "plain"); vis("borders", LY.borders && LY.base !== "satellite");
  map.setPaintProperty("land", "fill-opacity", LY.base === "plain" ? 1 : .9);
  vis("vbuilt", LY.built); vis("vopen", LY.open);
  ["vbuilt", "vopen"].forEach(id => map.setPaintProperty(id, "circle-radius", rad())); map.setPaintProperty("vsel", "circle-radius", ["+", rad(), 3]);
  placeNames();
}
function refresh(fit) {
  if (mapOK) {
    map.getSource("ven").setData(vGeo()); map.getSource("ring").setData(ringGeo());
    map.setFilter("vsel", ["==", ["get", "i"], S.sel == null ? -1 : S.sel]);
    if (fit) { if (S.mode === "one") map.fitBounds(coreBounds(G[S.gi]), { padding: small() ? 24 : 50, maxZoom: 13, duration: 900 }); else map.fitBounds(HOME_B, { padding: 8, duration: 700 }); }
    placeNames();
  } else if (FB) { if (fit) FB.fit(); FB.draw(); }
  legend();
}
let nameMarkers = [];
function placeNames() {
  nameMarkers.forEach(m => m.remove()); nameMarkers = [];
  if (!mapOK) return;
  const z = map.getZoom(), b = map.getBounds(), bxs = [];
  const put = (lon, lat, html, cls, w, hgt, anchor = "center", dx = 0) => {
    let x = lon; const c = map.getCenter().lng; while (x - c > 180) x -= 360; while (x - c < -180) x += 360;
    if (!b.contains([x, lat])) return false; const pt = map.project([x, lat]);
    const bx = anchor === "left" ? [pt.x + dx - 2, pt.y - hgt / 2, pt.x + dx + w, pt.y + hgt / 2] : [pt.x - w / 2, pt.y - hgt / 2, pt.x + w / 2, pt.y + hgt / 2];
    const cw = map.getContainer().clientWidth, ch = map.getContainer().clientHeight;
    if (bx[0] < 0 || bx[2] > cw - 4 || bx[1] < 0 || bx[3] > ch) return false;
    if (bxs.some(o => bx[0] < o[2] && bx[2] > o[0] && bx[1] < o[3] && bx[3] > o[1])) return false; bxs.push(bx);
    const d = document.createElement("div"); d.className = cls; d.innerHTML = html;
    nameMarkers.push(new maplibregl.Marker({ element: d, anchor, offset: [dx, 0] }).setLngLat([x, lat]).addTo(map)); return true;
  };
  const vis = visible();
  vis.forEach(v => { if (!b.contains([v.lon, v.lat])) return; const p = map.project([v.lon, v.lat]); bxs.push([p.x - 5, p.y - 5, p.x + 5, p.y + 5]); });
  if (S.mode === "one") {
    const g = G[S.gi];
    if (LY.vnames && z >= 8.5) {
      const order = vis.filter(v => b.contains([v.lon, v.lat])).sort((a, c) => (c.kind === 0) - (a.kind === 0) || (c.cap || 0) - (a.cap || 0));
      let n = 0; for (const v of order) { if (put(v.lon, v.lat, esc(v.name), "venL", 7 * Math.min(v.name.length, 34), 14, "left", 8)) n++; if (n > 45) break; }
    }
    if (LY.centre && z < 8.5) put(g.clon, g.clat + 0, `${esc(gname(g))}`, "gamL", 9 * gname(g).length, 18, "left", 10);
  } else if (LY.vnames) {   // host labels at the middle of each Games
    const seen = new Set();
    LIST().filter(g => g.located).sort((a, c) => c.n - a.n).forEach(g => { const k = g.city; if (seen.has(k) && z < 4) return;
      if (put(g.clon, g.clat, esc(z < 4 ? g.city.replace("Milan and Cortina d'Ampezzo", "Milan Cortina") : gname(g)), "gamL", 8.4 * (z < 4 ? g.city.length : gname(g).length), 16, "left", 8)) seen.add(k); });
  }
  if (LY.cnames && z >= 1.6) { const minPop = z < 2.6 ? 6e7 : z < 3.6 ? 1.5e7 : z < 4.6 ? 3e6 : 0; let n = 0;
    Object.entries(CMETA).sort((a, c) => c[1].pop - a[1].pop).forEach(([iso, m]) => { if (m.pop < minPop || n > 60) return; if (put(m.lx, m.ly, esc(m.name), "cntL", m.name.length * 7.4, 13)) n++; }); }
  if (LY.cities && z >= 4) { const minPop = z < 6 ? 3e6 : z < 8 ? 8e5 : 2.5e5; let n = 0;
    for (const c of CITIES) { if (c.pop < minPop) continue; if (put(c.lon, c.lat, `<i></i>${esc(c.name)}`, "cityL", 10 + c.name.length * 6.6, 14, "left")) n++; if (n > 30) break; } }
}
function layerControl() {
  class Ctl { onAdd() { const d = document.createElement("div"); d.className = "maplibregl-ctrl lyr";
    d.innerHTML = `<button class="lyrBtn" aria-expanded="false">Map layers</button>
<div class="lyrPanel" hidden>
 <div class="row"><label style="font-weight:600">Base map</label><div class="sub"><select data-k="base" aria-label="Base map"><option value="grey">Light grey streets (Esri)</option><option value="satellite">Satellite (Esri)</option><option value="plain">Plain outlines (works offline)</option></select></div></div>
 <div class="row"><label><input type="checkbox" data-k="labels"> Place labels (Esri)</label></div>
 <div class="row"><label><input type="checkbox" data-k="borders"> Borders and coasts</label></div>
 <div class="row"><label><input type="checkbox" data-k="cnames"> Country names</label></div>
 <div class="row"><label><input type="checkbox" data-k="cities"> City names</label></div>
 <div class="hd">Venues</div>
 <div class="row"><label><input type="checkbox" data-k="built"> Buildings, by fate</label></div>
 <div class="row"><label><input type="checkbox" data-k="open"> Open air sites and towns</label></div>
 <div class="row"><label><input type="checkbox" data-k="vnames"> Venue and host names</label></div>
 <div class="row"><label><input type="checkbox" data-k="centre"> Middle of the Games and median ring</label></div>
 <div class="row"><label style="font-weight:400">Dot size</label><div class="sub"><input type="range" data-k="size" min=".6" max="2" step=".1" aria-label="Dot size"></div></div>
 <p class="sub" style="margin:4px 0 8px">The Esri layers come from the internet; without them the plain map still works.</p>
 <button class="reset">Reset layers</button>
</div>`;
    ["click", "dblclick", "mousedown", "touchstart", "wheel"].forEach(t => d.addEventListener(t, e => e.stopPropagation(), { passive: t !== "click" }));
    const btn = d.querySelector(".lyrBtn"), pan = d.querySelector(".lyrPanel");
    btn.onclick = () => { const o = pan.hidden; pan.hidden = !o; btn.setAttribute("aria-expanded", o); };
    const sync = () => pan.querySelectorAll("[data-k]").forEach(i => { const k = i.dataset.k; if (i.type === "checkbox") i.checked = LY[k]; else i.value = LY[k]; });
    pan.querySelectorAll("[data-k]").forEach(i => i.addEventListener(i.type === "range" ? "input" : "change", () => { const k = i.dataset.k; LY[k] = i.type === "checkbox" ? i.checked : (k === "base" ? i.value : +i.value); sync(); saveLY(); applyLayers(); refresh(false); legend(); side(); }));
    pan.querySelector(".reset").onclick = () => { Object.assign(LY, LYDEF); saveLY(); sync(); applyLayers(); refresh(false); legend(); side(); };
    sync(); return d; } onRemove() {} }
  if (map) map.addControl(new Ctl(), "top-left");
  else { const c = new Ctl(), d = c.onAdd(); d.style.position = "absolute"; d.style.left = "0"; d.style.top = "0"; d.style.zIndex = 7; document.getElementById("map").appendChild(d); }
}
function retheme() {
  if (!mapOK) { if (FB) FB.draw(); return; }
  map.setPaintProperty("bg", "background-color", css("--sea")); map.setPaintProperty("land", "fill-color", css("--land")); map.setPaintProperty("borders", "line-color", css("--coast"));
  map.setPaintProperty("vbuilt", "circle-stroke-color", isDark() ? "#11151B" : "#FFFFFF"); map.setPaintProperty("vsel", "circle-stroke-color", isDark() ? "#fff" : "#111");
  map.setPaintProperty("ringl", "line-color", css("--fg")); map.setPaintProperty("mid", "circle-color", css("--fg"));
  const t = isDark() ? "Dark" : "Light";
  ["grey", "greyref"].forEach(id => { const src = map.getSource(id); if (src && src.setTiles) src.setTiles([`${ESRI}Canvas/World_${t}_Gray_${id === "grey" ? "Base" : "Reference"}/MapServer/tile/{z}/{y}/{x}`]); });
}

/* ---------- fallback map: Natural Earth outlines on a canvas ---------- */
function fallback() {
  const box = document.getElementById("map"), cv = document.createElement("canvas"); cv.className = "fb"; box.appendChild(cv);
  const zb = document.createElement("div"); zb.className = "fbzoom"; zb.innerHTML = '<button aria-label="Zoom in">+</button><button aria-label="Zoom out">&minus;</button><button aria-label="Whole world" style="font-size:12px">&#8962;</button>'; box.appendChild(zb);
  let view = { x0: -180, x1: 180, y0: -60, y1: 80 }, pop = null, drag = null;
  const mer = l => Math.log(Math.tan(Math.PI / 4 + Math.max(-85, Math.min(85, l)) * Math.PI / 360));
  function proj() { const W = cv.clientWidth, H = cv.clientHeight; const k = Math.min(W / (view.x1 - view.x0), H / ((mer(view.y1) - mer(view.y0)) * 180 / Math.PI));
    const cx = (view.x0 + view.x1) / 2, cy = (mer(view.y0) + mer(view.y1)) / 2 * 180 / Math.PI; return { W, H, k, P: (lon, lat) => [W / 2 + (lon - cx) * k, H / 2 - (mer(lat) * 180 / Math.PI - cy) * k], cx, cy }; }
  function draw() {
    const dpr = devicePixelRatio || 1, W = cv.clientWidth, H = cv.clientHeight; cv.width = W * dpr; cv.height = H * dpr;
    const c = cv.getContext("2d"); c.setTransform(dpr, 0, 0, dpr, 0, 0); c.fillStyle = css("--sea"); c.fillRect(0, 0, W, H);
    const { P } = proj(); c.fillStyle = css("--land"); c.strokeStyle = css("--coast"); c.lineWidth = .6;
    WORLD.features.forEach(f => { const polys = f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates;
      polys.forEach(poly => { c.beginPath(); poly.forEach(ring => ring.forEach((p, j) => { const [x, y] = P(p[0], p[1]); j ? c.lineTo(x, y) : c.moveTo(x, y); })); c.fill("evenodd"); if (LY.borders) c.stroke(); }); });
    if (S.mode === "one" && LY.centre) { const g = G[S.gi]; const [x, y] = P(g.clon, g.clat); c.fillStyle = css("--fg"); c.beginPath(); c.arc(x, y, 5, 0, 7); c.fill();
      c.font = "800 13px Georgia,serif"; c.fillText(gname(g), x + 9, y + 4); }
    const r = 3.2 * LY.size;
    visible().sort((a, b) => (a.kind === 0) - (b.kind === 0)).forEach(v => { const [x, y] = P(v.lon, v.lat); if (x < -10 || y < -10 || x > W + 10 || y > H + 10) return;
      c.beginPath(); c.arc(x, y, v.i === S.sel ? r + 2 : r, 0, 7);
      if (v.kind === 0) { c.fillStyle = FCOL[v.fate]; c.fill(); c.strokeStyle = isDark() ? "#11151B" : "#fff"; c.lineWidth = .8; c.stroke(); } else { c.strokeStyle = OPENC; c.lineWidth = 1.6; c.stroke(); } });
  }
  function fit() { if (S.mode === "one") { const [[a, b], [c2, d]] = coreBounds(G[S.gi]); const cx = (a + c2) / 2, cy = (b + d) / 2, wx = Math.max(.05, c2 - a), wy = Math.max(.04, d - b);
      view = { x0: cx - wx * .65, x1: cx + wx * .65, y0: cy - wy * .65, y1: cy + wy * .65 }; } else view = { x0: -180, x1: 180, y0: -60, y1: 80 }; }
  function zoom(f, px, py) { const { P, W, H, k } = proj(); const lon = (view.x0 + view.x1) / 2, lat = (view.y0 + view.y1) / 2;
    const wx = (view.x1 - view.x0) / f, wy = (view.y1 - view.y0) / f; view = { x0: lon - wx / 2, x1: lon + wx / 2, y0: lat - wy / 2, y1: lat + wy / 2 }; draw(); }
  zb.children[0].onclick = () => zoom(2); zb.children[1].onclick = () => zoom(.5); zb.children[2].onclick = () => { view = { x0: -180, x1: 180, y0: -60, y1: 80 }; draw(); };
  cv.addEventListener("mousedown", e => { drag = { x: e.clientX, y: e.clientY, v: { ...view }, moved: false }; });
  addEventListener("mousemove", e => { if (!drag) return; const { k } = proj(); const dx = (e.clientX - drag.x) / k, dy = (e.clientY - drag.y) / k; if (Math.abs(dx) + Math.abs(dy) > .0001) drag.moved = Math.abs(e.clientX - drag.x) + Math.abs(e.clientY - drag.y) > 4;
    view = { x0: drag.v.x0 - dx, x1: drag.v.x1 - dx, y0: drag.v.y0 + dy, y1: drag.v.y1 + dy }; draw(); });
  addEventListener("mouseup", e => { if (!drag) return; const was = drag.moved; drag = null; if (was) return;
    const rc = cv.getBoundingClientRect(), mx = e.clientX - rc.left, my = e.clientY - rc.top; if (mx < 0 || my < 0 || mx > rc.width || my > rc.height) return;
    const { P } = proj(); let best = null, bd = 12; visible().forEach(v => { const [x, y] = P(v.lon, v.lat); const d = Math.hypot(x - mx, y - my); if (d < bd) { bd = d; best = v; } });
    if (best) pickVenue(best.i, { fly: false }); else if (pop) { pop.remove(); pop = null; } });
  FB = { draw, fit, show(v) { if (pop) pop.remove(); const { P, W } = proj(); const [x, y] = P(v.lon, v.lat); pop = document.createElement("div"); pop.className = "fbpop"; pop.innerHTML = popupHtml(v) + '<button class="back" style="position:absolute;right:8px;top:6px">close</button>';
      box.appendChild(pop); pop.style.left = Math.max(4, Math.min(W - pop.offsetWidth - 4, x + 10)) + "px"; pop.style.top = Math.max(4, y - 20) + "px"; pop.querySelector("button").onclick = () => { pop.remove(); pop = null; }; wirePopup(pop); },
    centre(v) { const wx = (view.x1 - view.x0) / 2, wy = (view.y1 - view.y0) / 2; view = { x0: v.lon - wx, x1: v.lon + wx, y0: v.lat - wy, y1: v.lat + wy }; } };
  new ResizeObserver(() => draw()).observe(box); layerControl(); fit(); draw();
}

/* ---------- choosing ---------- */
function toMap() { if (small()) document.getElementById("map").scrollIntoView({ behavior: "smooth", block: "start" }); }
function setMode(m) { S.mode = m; document.querySelectorAll("#modeRow .btn").forEach(b => b.setAttribute("aria-pressed", b.dataset.m === m)); }
function syncTime() {
  const L = LIST(), gi = document.getElementById("gi"), gs = document.getElementById("gsel");
  gi.max = L.length - 1; const k = L.findIndex(g => g.i === S.gi); gi.value = Math.max(0, k);
  gs.innerHTML = `<option value="-1">All Games</option>` + L.map(g => `<option value="${g.i}">${esc(gfull(g))}${g.held ? "" : " (planned)"}</option>`).join("");
  gs.value = S.mode === "one" ? S.gi : -1;
  document.getElementById("yv").textContent = S.mode === "one" ? gname(G[S.gi]) : S.season === "all" ? "All Games" : S.season === "Youth" ? "All Youth Games" : `All ${S.season} Games`;
}
function chooseGames(i, fly = true) {
  if (popup) popup.remove(); S.sel = null;
  if (!inSeason(G[i])) { S.season = "all"; pressSeason(); }
  S.gi = i; setMode("one"); syncTime(); refresh(fly); side(); legend(); if (fly) { document.getElementById("atlas").scrollIntoView({ behavior: "smooth", block: "start" }); }
}
function showAll() { if (popup) popup.remove(); S.sel = null; setMode("all"); syncTime(); refresh(true); side(); legend(); }
function pickVenue(i, o = {}) {
  const v = V[i]; S.sel = i;
  if (S.mode === "one" && !v.games.includes(S.gi)) { S.gi = v.games.filter(g => inSeason(G[g])).slice(-1)[0] ?? v.games[0]; syncTime(); }
  if (S.mode === "all" && !v.games.some(g => inSeason(G[g]))) { S.season = "all"; pressSeason(); syncTime(); }
  if (v.kind === 0 && !S.fates.has(v.fate)) { S.fates.add(v.fate); pressFates(); }
  if (v.kind !== 0 && !S.fates.has(-1)) { S.fates.add(-1); pressFates(); }
  refresh(false); side();
  if (v.lat == null) return;
  if (mapOK) {
    if (o.fly) map.flyTo({ center: [v.lon, v.lat], zoom: Math.max(map.getZoom(), 12), speed: 1.6 });
    if (popup) popup.remove(); popup = new maplibregl.Popup({ offset: 10, maxWidth: "300px" }).setLngLat([v.lon, v.lat]).setHTML(popupHtml(v)).addTo(map); wirePopup(popup.getElement());
    popup.on("close", () => { if (S.sel === i) { S.sel = null; map.setFilter("vsel", ["==", ["get", "i"], -1]); } });
  } else if (FB) { if (o.fly) { FB.centre(v); } FB.draw(); FB.show(v); }
  if (o.fly) toMap();
}
function pressSeason() { document.querySelectorAll("#seasonRow .btn").forEach(b => b.setAttribute("aria-pressed", b.dataset.s === S.season)); }
document.querySelectorAll("#seasonRow .btn").forEach(b => b.onclick = () => { S.season = b.dataset.s; pressSeason(); stop();
  if (S.mode === "one" && !inSeason(G[S.gi])) S.gi = LIST().slice(-1)[0].i; syncTime(); refresh(S.mode === "all" ? false : true); side(); legend(); });
document.querySelectorAll("#modeRow .btn").forEach(b => b.onclick = () => { stop(); if (b.dataset.m === "all") showAll(); else chooseGames(S.gi, false), refresh(true); });
document.getElementById("gi").addEventListener("input", e => { stop(); chooseGames(LIST()[+e.target.value].i, false); refresh(true); });
document.getElementById("gsel").addEventListener("change", e => { stop(); const v = +e.target.value; if (v < 0) showAll(); else { chooseGames(v, false); refresh(true); } });
function stop() { if (S.play) { clearInterval(S.play); S.play = null; document.getElementById("play").innerHTML = "&#9654;"; } }
document.getElementById("play").onclick = () => {
  if (S.play) return stop();
  document.getElementById("play").innerHTML = "&#10073;&#10073;";
  const L = LIST(); let k = S.mode === "one" ? L.findIndex(g => g.i === S.gi) : -1;
  const step = () => { k = (k + 1) % L.length; chooseGames(L[k].i, false); refresh(true); };
  step(); S.play = setInterval(step, 2600);
};
function pressFates() { document.querySelectorAll("#fateRow .btn").forEach(b => b.setAttribute("aria-pressed", S.fates.has(+b.dataset.f))); }
(function fateRow() {
  const row = document.getElementById("fateRow");
  FATES.forEach((f, k) => { if (f[0] === "planned") return; const b = document.createElement("button"); b.className = "btn"; b.dataset.f = k; b.innerHTML = `<i style="background:${f[2]}"></i>${esc(f[1].replace(", removed after the Games", "").replace(" from the sources", ""))}`; row.appendChild(b); });
  const o = document.createElement("button"); o.className = "btn"; o.dataset.f = -1; o.innerHTML = `<i style="background:transparent;border:2px solid ${OPENC}"></i>Open sites and towns`; row.appendChild(o);
  row.querySelectorAll(".btn").forEach(b => b.onclick = () => { const k = +b.dataset.f; if (S.fates.has(k) && S.fates.size === 1) { S.fates = new Set([...FATES.keys(), -1]); }
    else if (S.fates.size === FATES.length + 1) { S.fates = new Set([k]); if (k === 6) S.fates.add(5); } else { S.fates.has(k) ? S.fates.delete(k) : S.fates.add(k); if (k === 6) { S.fates.has(6) ? S.fates.add(5) : S.fates.delete(5); } }
    if (!S.fates.size) S.fates = new Set([...FATES.keys(), -1]); pressFates(); refresh(false); side(); });
  pressFates();
})();
function legend() {
  const vs = visible(), c = {}; vs.forEach(v => { const k = v.kind === 0 ? v.fate : -1; c[k] = (c[k] || 0) + 1; });
  document.getElementById("legend").innerHTML = FATES.map((f, k) => c[k] ? `<span><i style="background:${f[2]}"></i>${esc(f[1])} (${fmt(c[k])})</span>` : "").join("") +
    (c[-1] ? `<span><i class="o" style="border-color:${OPENC}"></i>Open air site or town (${fmt(c[-1])})</span>` : "") +
    (S.mode === "one" && LY.centre ? `<span><i style="background:${css("--fg")}"></i>Middle of the Games; dashed ring: half the venues lie inside it</span>` : "");
}

/* ---------- side panel ---------- */
function fateBar(counts, w = 300) {
  const tot = counts.reduce((a, b) => a + b, 0); if (!tot) return "";
  let x = 0, s = `<svg viewBox="0 0 ${w} 18" aria-hidden="true">`;
  counts.forEach((v, k) => { if (!v) return; const ww = w * v / tot; s += `<rect x="${x}" y="0" width="${Math.max(.5, ww - .5)}" height="18" fill="${FCOL[k]}"><title>${esc(FNAME[k])}: ${v}</title></rect>`; x += ww; });
  return s + "</svg>";
}
function side() {
  const sd = document.getElementById("side");
  if (S.mode === "all") {
    const L = LIST(), vs = V.filter(v => v.games.some(gi => inSeason(G[gi]))), b = vs.filter(v => v.kind === 0), cnt = FATES.map((f, k) => b.filter(v => v.fate === k).length);
    const reused = vs.filter(v => v.games.length >= 2).sort((a, c) => c.games.length - a.games.length || a.games[0] - c.games[0]).slice(0, 8);
    sd.innerHTML = `<h4>${S.season === "all" ? "Every Games" : S.season === "Youth" ? "Youth Olympics" : S.season + " Olympics"}</h4><div class="big">${fmt(vs.length)} venues</div>
<p class="sub">${L.length} Games, ${L.filter(g => !g.held).length} of them not yet held · ${fmt(b.length)} buildings, ${fmt(vs.length - b.length)} open air sites and towns</p>
<h4>What became of the buildings</h4>${fateBar(cnt)}<table>${FATES.map((f, k) => cnt[k] ? `<tr><td><span class="dot" style="background:${f[2]}"></span>${esc(f[1])}</td><td class="num">${fmt(cnt[k])}</td></tr>` : "").join("")}</table>
<h4>Used by the most Games</h4><ol>${reused.map(v => `<li><span class="go" data-v="${v.i}">${esc(v.name)}</span> <small>${v.games.map(gi => G[gi].year).join(", ")}</small></li>`).join("")}</ol>
<h4>Pick a Games</h4><div>${L.map(g => `<span class="chip" data-g="${g.i}" style="border-left:4px solid ${SCOL[g.season]}">${esc(gname(g))}</span>`).join("")}</div>
<p class="sub" style="margin-top:10px">Click a dot for its story and the evidence for its fate. The selector above the map, the play button and the chips here fly to one Games.</p>`;
  } else {
    const g = G[S.gi], vs = V.filter(v => v.games.includes(g.i));
    const dl = vs.map(v => [v, vdist(v, g)]).sort((a, c) => (a[1] ?? 1e9) - (c[1] ?? 1e9));
    const CR = coreR(g), far = dl.filter(d => d[1] != null && d[1] > CR), noloc = dl.filter(d => d[1] == null);
    const season = g.season === "Summer" ? "Summer Olympics" : g.season === "Winter" ? "Winter Olympics" : g.season === "Youth Summer" ? "Summer Youth Olympics" : "Winter Youth Olympics";
    const dates = g.open ? `${dstr(g.open)} to ${dstr(g.close)}` : g.year;
    const row = d => { const v = d[0]; const col = v.kind === 0 ? FCOL[v.fate] : OPENC; return `<tr><td><span class="dot${v.kind ? " o" : ""}" style="background:${col};${v.kind ? `border-color:${OPENC}` : ""}"></span><span class="go" data-v="${v.i}">${esc(v.name)}</span></td><td class="num">${d[1] == null ? "<small>no point</small>" : f1(d[1]) + " km"}</td></tr>`; };
    sd.innerHTML = `<button class="back" id="allBtn">&larr; all Games</button><h4>${esc(season)}${g.held ? "" : " · not yet held"}</h4><div class="big">${esc(gname(g))}</div>
<p class="sub">${esc(dates)} · ${esc(g.city)}, ${esc(g.country)} · ${esc(g.region)}${g.note ? `<br>${esc(g.note)}` : ""}</p>
<table><tr><td>Venues listed</td><td class="num">${g.n}</td></tr><tr><td>of which buildings</td><td class="num">${g.built}</td></tr><tr><td>Used by another Games too</td><td class="num">${g.reused}</td></tr>
<tr><td>Half the venues within</td><td class="num">${g.med == null ? "n/a" : f1(g.med) + " km"}</td></tr><tr><td>Farthest venue</td><td class="num">${g.max == null ? "n/a" : f1(g.max) + " km"}</td></tr></table>
<p class="sub">Farthest: ${esc(g.far || "n/a")}. Distances from the middle of the venues.</p>
<h4>What became of the buildings</h4>${fateBar(g.fates)}<p class="sub">${FATES.map((f, k) => g.fates[k] ? `${esc(f[1].toLowerCase())} ${g.fates[k]}` : "").filter(Boolean).join(" · ")}</p>
<h4>Venues, nearest first</h4><table>${dl.filter(d => !(d[1] > CR)).map(row).join("")}</table>
${far.length ? `<h4>Outside this view (more than ${fmt(CR)} km)</h4><table>${far.map(row).join("")}</table>` : ""}
${noloc.length ? `<p class="sub">${noloc.length} without coordinates in Wikipedia are not on the map.</p>` : ""}`;
    sd.querySelector("#allBtn").onclick = () => showAll();
  }
  sd.querySelectorAll("[data-v]").forEach(x => x.onclick = () => pickVenue(+x.dataset.v, { fly: true }));
  sd.querySelectorAll("[data-g]").forEach(x => x.onclick = () => chooseGames(+x.dataset.g, false) || refresh(true));
}

/* ---------- search ---------- */
(function search() {
  const inp = document.getElementById("q"), sug = document.getElementById("sug"); let opts = [], k = -1;
  const nrm = s => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  function build(q) {
    const nq = nrm(q); if (nq.length < 2) return [];
    const out = [];
    G.forEach(g => { const n = nrm(gfull(g)), c = nrm(g.city); if (n.includes(nq) || nrm(g.country).startsWith(nq)) out.push({ t: "g", g, s: c.startsWith(nq) ? 9 : 6 }); });
    V.forEach(v => { const n = nrm(v.name); if (n.includes(nq)) out.push({ t: "v", v, s: n.startsWith(nq) ? 8 : 4 }); });
    return out.sort((a, b) => b.s - a.s).slice(0, 14);
  }
  const lab = o => o.t === "g" ? `${esc(gfull(o.g))} <span>${o.g.n} venues</span>` : `${esc(o.v.name)} <span>${o.v.games.map(gi => G[gi].year).join(", ")}</span>`;
  const show = () => { sug.innerHTML = opts.map((o, i) => `<li role="option" aria-selected="${i === k}" data-i="${i}">${lab(o)}</li>`).join(""); sug.style.display = opts.length ? "block" : "none"; };
  const choose = o => { sug.style.display = "none"; inp.value = o.t === "g" ? gfull(o.g) : o.v.name; inp.blur();
    if (o.t === "g") { chooseGames(o.g.i, false); refresh(true); toMap(); } else pickVenue(o.v.i, { fly: true }); };
  inp.addEventListener("input", () => { opts = build(inp.value); k = -1; show(); });
  inp.addEventListener("keydown", e => { if (e.key === "ArrowDown") { k = Math.min(opts.length - 1, k + 1); show(); e.preventDefault(); } else if (e.key === "ArrowUp") { k = Math.max(0, k - 1); show(); e.preventDefault(); } else if (e.key === "Enter" && opts.length) { choose(opts[Math.max(0, k)]); } else if (e.key === "Escape") { sug.style.display = "none"; } });
  sug.addEventListener("click", e => { const li = e.target.closest("li"); if (li) choose(opts[+li.dataset.i]); });
  document.addEventListener("click", e => { if (!e.target.closest(".searchbox")) sug.style.display = "none"; });
})();

/* ---------- charts ---------- */
const goGames = key => { const g = G.find(x => x.key === key); if (g) { chooseGames(g.i, false); refresh(true); document.getElementById("atlas").scrollIntoView({ behavior: "smooth" }); } };
const goVenue = name => { const v = V.find(x => x.name === name); if (v) { document.getElementById("atlas").scrollIntoView({ behavior: "smooth" }); setTimeout(() => pickVenue(v.i, { fly: true }), 350); } };
function contChart() {
  const rows = R.continents.rows, K = [["summer", "Summer", "#C8322B"], ["winter", "Winter", "#2F5FA7"], ["youth", "Youth", "#E0A11B"], ["planned", "Awarded, not yet held", "#BDB6A8"]];
  resp(document.getElementById("contChart"), (w, sm) => {
    const rh = 30, lw = sm ? 112 : 140, h = rows.length * rh + 26, svg = el("svg", { viewBox: `0 0 ${w} ${h}`, role: "img", "aria-label": "Bar chart of Olympic Games by host continent" }, document.getElementById("contChart"));
    const mx = Math.max(...rows.map(r => r.summer + r.winter + r.youth + r.planned)), X = v => (w - lw - 40) * v / mx;
    rows.forEach((r, i) => { const y = 6 + i * rh; lbl(svg, lw - 8, y + 17, r.region, "lab", "end"); let x = lw;
      K.forEach(([k, n, c]) => { const v = r[k]; if (!v) return; const ww = X(v); const b = el("rect", { x, y: y + 4, width: Math.max(1, ww - 1), height: rh - 10, fill: c }, svg);
        if (ww > 18) lbl(svg, x + ww / 2, y + 18, v, "lab s b", "middle").setAttribute("style", "fill:#fff");
        b.addEventListener("mousemove", ev => showTip(`<b>${esc(r.region)}</b><br>${esc(n)}: ${v}`, ev.clientX, ev.clientY)); b.addEventListener("mouseleave", hideTip); x += ww; });
      lbl(svg, x + 6, y + 18, r.summer + r.winter + r.youth + r.planned, "lab s m"); });
  });
  document.getElementById("contLegend").innerHTML = K.map(([k, n, c]) => `<span><i class="sq" style="background:${c}"></i>${n}</span>`).join("");
}
function countChart() {
  const P = [["Summer", G.filter(g => g.season === "Summer")], ["Winter", G.filter(g => g.season === "Winter")], ["Youth", G.filter(g => fam(g) === "Youth")]];
  const KC = { Summer: ["#C8322B", "#E58A80", "#F2C5BF"], Winter: ["#2F5FA7", "#7FA2D6", "#C3D3EC"], "Youth Summer": ["#B07F12", "#E0A11B", "#F1D28C"], "Youth Winter": ["#23786D", "#5CB3A7", "#A9D9D2"] };
  resp(document.getElementById("countChart"), (w, sm) => {
    const ph = [sm ? 150 : 180, sm ? 90 : 105, sm ? 70 : 80], gap = 30, h = ph.reduce((a, b) => a + b) + gap * 3 + 10, m = { l: 34, r: 8 };
    const svg = el("svg", { viewBox: `0 0 ${w} ${h}`, role: "img", "aria-label": "Bar charts of the number of venues per Games, Summer, Winter and Youth" }, document.getElementById("countChart"));
    const X = y => m.l + (w - m.l - m.r) * (y - 1894) / (2034 - 1894), bw = Math.max(3, (w - m.l - m.r) / 140 * 2.6);
    let y0 = 14;
    P.forEach(([nm, gs], p) => {
      const mx = p === 0 ? 50 : p === 1 ? 25 : 20, H = ph[p], Y = v => y0 + H - H * v / mx;
      lbl(svg, m.l, y0 - 4, nm === "Youth" ? "Youth Olympics" : nm + " Olympics", "lab b");
      for (let v = 0; v <= mx; v += mx >= 50 ? 10 : 5) { el("line", { x1: m.l, x2: w - m.r, y1: Y(v), y2: Y(v), stroke: css("--rule") }, svg); lbl(svg, m.l - 5, Y(v) + 4, v, "lab s m", "end"); }
      gs.forEach(g => { const x = X(g.year) - bw / 2; let yy = Y(0);
        const open = g.n - g.built - areasOf(g);
        [[g.built, 0], [open, 1], [areasOf(g), 2]].forEach(([v, k]) => { if (!v) return; const hh = H * v / mx; yy -= hh;
          el("rect", { x, y: yy, width: bw, height: hh, fill: g.held ? KC[nm === "Youth" ? g.season : nm][k] : "none", stroke: g.held ? "none" : KC[nm === "Youth" ? g.season : nm][0], "stroke-width": 1, "stroke-dasharray": g.held ? "" : "2 1.5" }, svg); });
        const hit = el("rect", { x: x - 1, y: y0, width: bw + 2, height: H, fill: "transparent" }, svg); hit.style.cursor = "pointer";
        hit.addEventListener("mousemove", ev => showTip(`<b>${esc(gfull(g))}</b>${g.held ? "" : " (not yet held)"}<br>${g.n} venues: ${g.built} buildings, ${open} open air sites, ${areasOf(g)} towns or districts`, ev.clientX, ev.clientY));
        hit.addEventListener("mouseleave", hideTip); hit.addEventListener("click", () => goGames(g.key)); });
      y0 += H + gap;
    });
    for (let y = 1900; y <= 2030; y += sm ? 40 : 20) lbl(svg, X(y), h - 4, y, "lab s m", "middle");
  });
  document.getElementById("countLegend").innerHTML = `<span><i class="sq" style="background:#C8322B"></i>buildings</span><span><i class="sq" style="background:#E58A80"></i>open air sites</span><span><i class="sq" style="background:#F2C5BF"></i>towns and districts</span><span><i class="sq" style="background:transparent;border:1px dashed #C8322B"></i>not yet held</span><span>Youth: gold Summer, teal Winter</span>`;
}
const AREAS = {}; R.games.forEach(g => AREAS[g.key] = g.areas);
const areasOf = g => AREAS[g.key] || 0;
function spreadChart() {
  const D = G.filter(g => g.med != null);
  resp(document.getElementById("spreadChart"), (w, sm) => {
    const h = sm ? 300 : 360, m = { l: 70, r: 10, t: 12, b: 26 }, svg = el("svg", { viewBox: `0 0 ${w} ${h}`, role: "img", "aria-label": "Chart of the median and maximum distance of venues from the middle of each Games, by year" }, document.getElementById("spreadChart"));
    const lo = Math.log10(.1), hi = Math.log10(20000), X = y => m.l + (w - m.l - m.r) * (y - 1894) / (2034 - 1894), Y = v => m.t + (h - m.t - m.b) * (hi - Math.log10(Math.max(.1, v))) / (hi - lo);
    [.1, 1, 10, 100, 1000, 10000].forEach(v => { el("line", { x1: m.l, x2: w - m.r, y1: Y(v), y2: Y(v), stroke: css("--rule") }, svg); lbl(svg, m.l - 6, Y(v) + 4, (v < 1 ? v : fmt(v)) + " km", "lab s m", "end"); });
    for (let y = 1900; y <= 2030; y += sm ? 40 : 20) lbl(svg, X(y), h - 6, y, "lab s m", "middle");
    D.forEach(g => { const c = SCOL[g.season], x = X(g.year) + (g.season.includes("Winter") ? 2 : -2);
      el("line", { x1: x, x2: x, y1: Y(g.med), y2: Y(g.max), stroke: c, "stroke-width": 1, opacity: .35 }, svg);
      el("line", { x1: x - 4, x2: x + 4, y1: Y(g.max), y2: Y(g.max), stroke: c, "stroke-width": 1.6 }, svg);
      const d = el("circle", { cx: x, cy: Y(g.med), r: sm ? 3.6 : 4.4, fill: g.held ? c : css("--card"), stroke: c, "stroke-width": 1.6 }, svg); d.style.cursor = "pointer";
      d.addEventListener("mousemove", ev => showTip(`<b>${esc(gfull(g))}</b>${g.held ? "" : " (not yet held)"}<br>half the venues within ${f1(g.med)} km of the middle<br>farthest: ${esc(g.far)}, ${fmt(g.max)} km`, ev.clientX, ev.clientY));
      d.addEventListener("mouseleave", hideTip); d.addEventListener("click", () => goGames(g.key)); });
    const ann = [["2026 Winter", "Milan Cortina", -6, -12, "end"], ["2024 Summer", "Teahupoʻo, Tahiti", -8, 4, "end"], ["1956 Summer", "Stockholm, for the horses", 8, 16, "start"], ["1932 Winter", "Lake Placid 1932", 9, 4, "start"]];
    ann.forEach(([k, t, dx, dy, a]) => { const g = G.find(x => x.key === k); const v = k === "2024 Summer" || k === "1956 Summer" ? g.max : g.med; lbl(svg, X(g.year) + dx, Y(v) + dy, t, "lab s b", a); });
  });
  document.getElementById("spreadLegend").innerHTML = Object.entries(SCOL).map(([n, c]) => `<span><i style="background:${c}"></i>${n}</span>`).join("") + `<span><i style="background:transparent;border:2px solid #C8322B"></i>not yet held</span><span>tick: farthest venue</span>`;
}
function reuseChart() {
  const D = R.reuse.top_built;
  resp(document.getElementById("reuseChart"), (w, sm) => {
    const rh = 26, lw = sm ? 150 : 300, h = D.length * rh + 10, svg = el("svg", { viewBox: `0 0 ${w} ${h}`, role: "img", "aria-label": "Venues used by the most Games" }, document.getElementById("reuseChart"));
    const cw = (w - lw - 10) / 3;
    D.forEach((d, i) => { const y = 4 + i * rh; const mx = sm ? 20 : 36, nm = d.name.length > mx ? d.name.slice(0, mx - 1) + "…" : d.name;
      lbl(svg, lw - 8, y + 16, nm, "lab", "end");
      d.games.forEach((k, j) => { const g = G.find(x => x.key === k); const x = lw + j * cw; const b = el("rect", { x, y: y + 3, width: cw - 4, height: rh - 7, fill: SCOL[g.season], opacity: g.held ? .92 : .45, rx: 2 }, svg);
        lbl(svg, x + 6, y + 16, sm ? String(g.year) : gname(g), "lab s b").setAttribute("style", "fill:#fff"); b.style.cursor = "pointer";
        b.addEventListener("click", () => goVenue(d.name)); b.addEventListener("mousemove", ev => showTip(`<b>${esc(d.name)}</b><br>${d.games.map(k2 => esc(gfull(G.find(x => x.key === k2)))).join("<br>")}`, ev.clientX, ev.clientY)); b.addEventListener("mouseleave", hideTip); }); });
  });
}
function fateChart() {
  const E = R.fate_eras, KS = ["in_use", "converted", "closed", "demolished", "temporary", "unknown"];
  resp(document.getElementById("fateChart"), (w, sm) => {
    const rh = 34, lw = 104, gap = 24, two = !sm, pw = two ? (w - lw - gap) / 2 : w - lw, h = (two ? E.length : E.length * 2) * rh + (two ? 30 : 60);
    const svg = el("svg", { viewBox: `0 0 ${w} ${h}`, role: "img", "aria-label": "Stacked bars of venue fates by era, all venues and venues with a known fate" }, document.getElementById("fateChart"));
    const panel = (x0, y0, title, known) => { lbl(svg, x0, y0 + 10, title, "lab s m");
      E.forEach((e, i) => { const y = y0 + 18 + i * rh, ks = known ? KS.filter(k => k !== "unknown") : KS, tot = ks.reduce((a, k) => a + e[k], 0); let x = x0;
        if (x0 === lw || !two) lbl(svg, lw - 8, y + 18, e.era, "lab", "end");
        ks.forEach(k => { const v = e[k]; if (!v) return; const ww = pw * v / tot, fi = FATES.findIndex(f => f[0] === k); const b = el("rect", { x, y: y + 4, width: Math.max(.5, ww - .6), height: rh - 10, fill: FCOL[fi] }, svg);
          if (ww > 34) lbl(svg, x + 5, y + 19, Math.round(100 * v / tot) + "%", "lab s b").setAttribute("style", "fill:#fff");
          b.addEventListener("mousemove", ev => showTip(`<b>${esc(e.era)}</b>: ${esc(FNAME[fi])}<br>${v} of ${tot} venues (${(100 * v / tot).toFixed(0)}%)`, ev.clientX, ev.clientY)); b.addEventListener("mouseleave", hideTip); x += ww; });
        lbl(svg, x0 + pw, y + 19, "", "lab s m"); }); };
    if (two) { panel(lw, 0, "All built venues (n by era: " + E.map(e => e.n).join(", ") + ")", false); panel(lw + pw + gap, 0, "Fate stated (n: " + E.map(e => e.known).join(", ") + ")", true); }
    else { panel(lw, 0, "All built venues", false); panel(lw, E.length * rh + 30, "Fate stated in the sources", true); }
  });
  document.getElementById("fateLegend").innerHTML = FATES.filter(f => f[0] !== "planned").map(f => `<span><i class="sq" style="background:${f[2]}"></i>${esc(f[1])}</span>`).join("");
}
function goneTable() {
  const rows = R.demolished.list.map(d => ({ ...d, f: "Demolished" })).concat(R.temporary.list.map(d => ({ ...d, f: "Temporary", year: null })));
  rows.sort((a, b) => (a.games[0] > b.games[0]) - (a.games[0] < b.games[0]));
  const t = document.getElementById("goneTable");
  t.innerHTML = `<thead><tr><th>Venue</th><th>Games</th><th>Fate</th><th>Evidence</th></tr></thead><tbody>` + rows.map((r, i) => `<tr data-i="${i}"><td>${esc(r.name)}</td><td>${r.games.map(k => esc(gname(G.find(x => x.key === k)))).join(", ")}</td><td>${r.f}${r.year ? " " + r.year : ""}</td><td><small>${esc(r.evidence.length > 150 ? r.evidence.slice(0, 148) + "…" : r.evidence)}</small></td></tr>`).join("") + "</tbody>";
  t.querySelectorAll("tr[data-i]").forEach(r => r.onclick = () => goVenue(rows[+r.dataset.i].name));
}
function gamesTable() {
  const t = document.getElementById("gamesTable"); let key = "year", dir = 1;
  const cols = [["Games", g => gfull(g), "year"], ["Venues", g => g.n, "n"], ["Buildings", g => g.built, "built"], ["Half within, km", g => g.med, "med"], ["Farthest, km", g => g.max, "max"], ["Reused", g => g.reused, "reused"],
    ["Fate stated", g => g.built ? g.fates.slice(0, 5).reduce((a, b) => a + b, 0) : 0, "known"], ["Gone", g => g.fates[2] + g.fates[3] + g.fates[4], "gone"]];
  const draw = () => { const rows = G.slice().sort((a, b) => { const ca = cols.find(c => c[2] === key)[1], va = key === "year" ? a.year + a.i / 100 : ca(a), vb = key === "year" ? b.year + b.i / 100 : ca(b); return ((va ?? -1) > (vb ?? -1) ? 1 : (va ?? -1) < (vb ?? -1) ? -1 : 0) * dir; });
    t.innerHTML = `<thead><tr>${cols.map((c, j) => `<th class="${j ? "r" : ""}" data-k="${c[2]}">${c[0]}</th>`).join("")}</tr></thead><tbody>` +
      rows.map(g => `<tr data-i="${g.i}"><td><span class="dot" style="background:${SCOL[g.season]}"></span>${esc(gfull(g))}${g.held ? "" : " <small>(planned)</small>"}</td>${cols.slice(1).map(c => { const v = c[1](g); return `<td class="r">${c[2] === "med" || c[2] === "max" ? f1(v) : fmt(v)}</td>`; }).join("")}</tr>`).join("") + "</tbody>";
    t.querySelectorAll("th").forEach(th => th.onclick = () => { if (key === th.dataset.k) dir = -dir; else { key = th.dataset.k; dir = key === "year" ? 1 : -1; } draw(); });
    t.querySelectorAll("tr[data-i]").forEach(r => r.onclick = () => { chooseGames(+r.dataset.i, false); refresh(true); document.getElementById("atlas").scrollIntoView({ behavior: "smooth" }); }); };
  draw();
}
function charts() { contChart(); countChart(); spreadChart(); reuseChart(); fateChart(); goneTable(); gamesTable(); }

/* ---------- start ---------- */
document.getElementById("theme").onclick = () => { const r = document.documentElement; r.dataset.theme = isDark() ? "light" : "dark"; retheme(); legend(); redraws.forEach(f => f()); };
syncTime(); side(); legend(); charts(); initMap();
