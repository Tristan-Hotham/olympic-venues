// QA: open index.html at desktop and phone widths, log console errors, take screenshots to qa/.
// Run from the study root with a static server (python3 -m http.server PORT; set PORT).
// MapLibre comes from a local npm copy (the CDN is not reachable from the build container); tiles and fonts are blocked
// here, so the screenshots show the offline base map (Natural Earth outlines). NOML=1 blocks MapLibre too, to check
// that the page falls back to its own canvas map.
const { chromium } = require("playwright");
const ML = process.env.MAPLIBRE_DIST || "/tmp/ml/node_modules/maplibre-gl/dist";
const fs = require("fs");
(async () => {
  fs.mkdirSync("qa", { recursive: true });
  const b = await chromium.launch({ args: ["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"] });
  const errs = [];
  const sizes = process.env.ONLY ? [[process.env.ONLY, process.env.ONLY === "phone" ? 390 : 1280, 860]] : [["desktop", 1280, 900], ["phone", 390, 844]];
  for (const [nm, vw, vh] of sizes) {
    const p = await b.newPage({ viewport: { width: vw, height: vh }, deviceScaleFactor: nm === "phone" ? 2 : 1 });
    await p.route(/arcgisonline|googleapis|gstatic/, r => r.abort());
    if (process.env.NOML) await p.route(/maplibre-gl/, r => r.abort());
    else {
      await p.route(/maplibre-gl@[\d.]+\/dist\/maplibre-gl\.js/, r => r.fulfill({ path: ML + "/maplibre-gl.js", contentType: "application/javascript" }));
      await p.route(/maplibre-gl@[\d.]+\/dist\/maplibre-gl\.css/, r => r.fulfill({ path: ML + "/maplibre-gl.css", contentType: "text/css" }));
    }
    p.on("console", m => { if (m.type() === "error" && !/ERR_FAILED|net::|Failed to load resource|AJAXError|tile/i.test(m.text())) errs.push(nm + ": " + m.text()); });
    p.on("pageerror", e => errs.push(nm + " pageerror: " + e.message));
    await p.goto("http://localhost:" + (process.env.PORT || 8811) + "/index.html", { waitUntil: "load" });
    await p.waitForTimeout(3500);
    const tag = process.env.NOML ? "noml_" : "";
    await p.screenshot({ path: `qa/${tag}${nm}_top.png` });
    const idle = () => p.evaluate(() => new Promise(r => { if (!window.map || !map.loaded) return r(); let done = false; const fin = () => { if (!done) { done = true; r(); } }; map.once("idle", fin); map.triggerRepaint(); setTimeout(fin, 30000); }));
    const shot = async (sel, f) => { await p.locator(sel).scrollIntoViewIfNeeded(); await p.waitForTimeout(500); if (!process.env.NOML && /atlas|map/.test(sel)) await idle(); await p.locator(sel).screenshot({ path: `qa/${tag}${nm}_${f}.png` }); };
    await shot("#atlas", "map");
    // choose Paris 2024 from the selector, then London 2012 from search, then Milan Cortina from the slider
    await p.selectOption("#gsel", { label: "Paris 2024" }); await p.waitForTimeout(2500); await shot("#atlas", "paris2024");
    await p.fill("#q", "London 2012"); await p.waitForTimeout(400); await p.keyboard.press("Enter"); await p.waitForTimeout(2500); await shot("#atlas", "london2012");
    await p.selectOption("#gsel", { label: "Milan Cortina 2026 (Winter)" }); await p.waitForTimeout(2500); await shot("#atlas", "milancortina");
    await p.click('#seasonRow [data-s="Winter"]'); await p.click('#modeRow [data-m="all"]'); await p.waitForTimeout(1500); await shot("#atlas", "winter_all");
    await p.click('#seasonRow [data-s="all"]');
    await p.click("#play"); await p.waitForTimeout(3000); await p.click("#play");
    // a venue popup: search a venue
    await p.fill("#q", "White City Stadium"); await p.waitForTimeout(400); await p.keyboard.press("Enter"); await p.waitForTimeout(3000); await shot("#atlas", "popup_whitecity");
    await p.fill("#q", "Herndon"); await p.waitForTimeout(400); await p.keyboard.press("Enter"); await p.waitForTimeout(3000); await shot("#atlas", "popup_herndon");
    // fate filter: demolished only
    await p.click('#modeRow [data-m="all"]'); await p.waitForTimeout(600);
    await p.click('#fateRow [data-f="3"]'); await p.waitForTimeout(1200); await shot("#atlas", "demolished_only"); await p.click('#fateRow [data-f="3"]');
    await p.click(".lyrBtn"); await p.waitForTimeout(300); await shot("#map", "layers_panel"); await p.click(".lyrBtn");
    if (!process.env.NOML) {
      const nf = await p.evaluate(() => map.queryRenderedFeatures({ layers: ["vbuilt", "vopen"] }).length); console.log(nm, "venues rendered here:", nf);
      if (!nf) errs.push(nm + ": no venues rendered");
    }
    for (const c of ["contChart", "countChart", "spreadChart", "reuseChart", "fateChart", "goneTable", "gamesTable"]) await shot("#" + c, c);
    if (nm === "phone" && !process.env.NOML) {
      await p.click("#theme"); await p.waitForTimeout(1200); await shot("#atlas", "dark_map"); await shot("#spreadChart", "dark_spread");
      await p.locator("#atlas").scrollIntoViewIfNeeded(); await p.click(".mfs-btn"); await p.waitForTimeout(1500); await p.screenshot({ path: `qa/${nm}_fullscreen.png` });
      await p.click(".mfs-btn"); await p.waitForTimeout(600);
    }
    const ov = await p.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    console.log(nm, "horizontal overflow px:", ov);
    if (ov > 0) errs.push(nm + ": horizontal overflow " + ov);
    await p.close();
  }
  console.log("errors:", errs.length ? errs : "none");
  await b.close();
})();
