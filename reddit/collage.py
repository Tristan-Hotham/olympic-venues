"""r/dataisbeautiful collage for olympic-venues: 2400 x 3200 px, light background. Numbers from data/results.json.
Map labels sit on open sea or on the paper around the globe, with a halo; they are placed automatically, checked
against land, dots and each other, and any leader line must not cross another label."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "code"))
from figstyle import *
import matplotlib.patheffects as pe
from matplotlib.patches import Patch, Circle
from matplotlib.lines import Line2D
from shapely.geometry import shape as _shape, box as _box, Point as _Pt, LineString as _LS, Polygon as _Poly
from shapely.ops import unary_union, nearest_points
from shapely.prepared import prep as _prep

R = jload(f"{DATA}/results.json")
VS = venues(); GD = {g["key"]: g for g in R["games"]}
BGc = "#F7F5F0"; SEAc = "#E9EFF2"; LANDc = "#E2DDD1"
HALO = [pe.withStroke(linewidth=4, foreground=SEAc)]
HALOP = [pe.withStroke(linewidth=4, foreground=BGc)]
F, s, sp, ru, E = R["fates"], R["source"], R["spread"], R["reuse"], R["fate_eras"]

fig = plt.figure(figsize=(12, 16.0), dpi=200, facecolor=BGc)
fig.text(.045, .985, "What happens to Olympic venues?", fontproperties=DISP, fontsize=42, color=FG, va="top")
fig.text(.045, .94, f"All {s['venues']:,} venues that Wikipedia lists for {s['games_main']} Summer and Winter Games and {s['games_youth']} Youth Games, Athens 1896 to Brisbane 2032.\n"
         f"Where Wikidata or Wikipedia state a fate, {F['pct_known']['in_use']:.0f}% are still in use, {F['counts']['demolished']} were demolished and {F['counts']['temporary']} were temporary.",
         fontproperties=SERP, fontsize=14, color=FG, va="top", linespacing=1.45)

# ---- map
ax = fig.add_axes([0, .535, 1, .37])
outline(ax, fc=SEAc, ec="#C9CDD0", lw=.8); world(ax, lw=.3, land=LANDc, ec=BGc)
op = [v for v in VS if v["lat"] is not None and v["kind"] != 0]
x, y = proj([v["lon"] for v in op], [v["lat"] for v in op]); ax.scatter(x, y, s=16, facecolors="none", edgecolors=OPENC, lw=.9, zorder=3)
BUB = [(float(a), float(b), 9e4) for a, b in zip(x, y)]
for k in ["unknown", "planned", "in_use", "converted", "closed", "temporary", "demolished"]:
    b = [v for v in VS if v["lat"] is not None and v["kind"] == 0 and v["fate"] == k]
    if b:
        x, y = proj([v["lon"] for v in b], [v["lat"] for v in b]); ax.scatter(x, y, s=24, c=FATE_COL[k], edgecolors="#fff", lw=.4, zorder=4 + (k != "unknown"))
        BUB += [(float(a), float(c), 9e4) for a, c in zip(x, y)]

LAND_MARGIN = 25e3
W = jload(f"{DATA}/world.json"); _land = []
for f in W["features"]:
    g = _shape(f["geometry"])
    for q in (g.geoms if g.geom_type == "MultiPolygon" else [g]):
        xy = np.array(q.exterior.coords); a, b = EE.transform(np.clip(xy[:, 0], -179.99, 179.99), np.clip(xy[:, 1], -89.9, 89.9))
        _land.append(_Poly(np.column_stack([a, b])).buffer(0))
LAND = unary_union(_land).buffer(LAND_MARGIN); LANDP = _prep(LAND)
BUBG = _prep(unary_union([_Pt(a, b).buffer(r) for a, b, r in BUB]))
fig.canvas.draw(); REN = fig.canvas.get_renderer()
PLACED, LINES, MISSING = [], [], []


def tbox(t):
    bb = t.get_window_extent(REN)
    (x0, y0), (x1, y1) = ax.transData.inverted().transform([[bb.x0 - 4, bb.y0 - 3], [bb.x1 + 4, bb.y1 + 3]])
    return _box(x0, y0, x1, y1)


def bad(bx):
    x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim()
    if not _box(x0 + 1e5, y0 + 1e5, x1 - 1e5, y1 - 1e5).contains(bx): return True
    return LANDP.intersects(bx) or BUBG.intersects(bx) or any(bx.intersects(o) for _, _, o in PLACED) or any(bx.intersects(l) for _, l in LINES)


def place(name, txt, lon0, lat0, target, col=FG, size=10, w="medium", lead_gap=2.5e5, maxr=25, ha="center"):
    t = ax.text(0, 0, txt, ha=ha, va="center", fontsize=size, color=col, family=MONO, linespacing=1.15, zorder=10, path_effects=HALO, fontweight=w)
    cands = [(lon0 + dx, lat0 + dy) for r in range(0, maxr + 1) for dx in range(-r, r + 1) for dy in range(-r, r + 1) if max(abs(dx), abs(dy)) == r]
    tx, ty = proj(target[0], target[1]); c = _Pt(float(tx), float(ty))
    for lon, lat in cands:
        if abs(lat) > 82 or abs(lon) > 179: continue
        a, b = proj(((lon + 180) % 360) - 180, lat); t.set_position((float(a), float(b))); bx = tbox(t)
        if bad(bx): continue
        ln = None
        if bx.distance(c) > lead_gap:
            pb, _ = nearest_points(bx, c); d = np.hypot(pb.x - c.x, pb.y - c.y)
            e = (c.x + (pb.x - c.x) * 1.2e5 / d, c.y + (pb.y - c.y) * 1.2e5 / d); ln = _LS([(pb.x, pb.y), e])
            if ln.length > 5e6 or any(ln.intersects(o) for _, _, o in PLACED): continue
        PLACED.append((name, t, bx))
        if ln is not None: LINES.append((name, ln)); ax.plot(*ln.xy, color=FG, lw=.75, zorder=9)
        return
    raise RuntimeError("no clean spot for " + name)


place("la", "LOS ANGELES\n1932, 1984, 2028", -132, 26, (-118.29, 34.01), ha="right")
place("tahiti", f"TEAHUPOʻO, TAHITI\nsurfing for Paris 2024,\n{round(sp['2024_Summer']['max_km'], -2):,.0f} km away", -150, -30, (-149.27, -17.85))
place("stock", "STOCKHOLM\nhorses for\nMelbourne 1956", -28, 50, (18.08, 59.35), maxr=40)
place("beijing", "BEIJING\nSummer 2008,\nWinter 2022", 160, 32, (116.39, 39.99), maxr=40, lead_gap=1e5)
place("rio", "RIO DE JANEIRO 2016", -30, -26, (-43.2, -22.9))
place("dakar", "DAKAR 2026\n(Youth)", -30, 5, (-17.47, 14.72), maxr=30)
place("brisbane", "BRISBANE\n2032", 165, -36, (153.03, -27.47), maxr=30)
for nm, t, bx in PLACED:
    assert not LANDP.intersects(bx) and not BUBG.intersects(bx), nm
    assert not any(bx.intersects(o) for n2, _, o in PLACED if n2 != nm), nm
for nm, l in LINES:
    assert not any(l.intersects(o) for n2, _, o in PLACED if n2 != nm), nm
print("labels ok:", len(PLACED), "leaders:", [n for n, _ in LINES])

# ---- legend (full names) under the map
LEG = [Patch(color=FATE_COL[k], label=FATE_NAME[k]) for k in FATE_KEYS] + [Line2D([], [], ls="", marker="o", mfc="none", mec=OPENC, ms=8, label="open air site or town (fate not assessed)")]
LP = SERP.copy(); LP.set_size(11.5)
fig.text(.045, .527, "Each dot is a venue with coordinates in its Wikipedia article; colour: what Wikidata or the article's intro says became of it.", fontsize=9.6, color=MUT, va="top")
fig.legend(handles=LEG, loc="upper left", bbox_to_anchor=(.035, .515), ncol=3, frameon=False, prop=LP, handletextpad=.4, columnspacing=1.2, labelspacing=.5)

# ---- numbers row
nums = [(f"{s['venues']:,}", NAVY, "venues listed,\n1896 to 2032"),
        (f"{F['pct_known']['in_use']:.0f}%", FATE_COL["in_use"], f"still in use, of the {F['known']}\nwith a stated fate"),
        (f"{F['counts']['demolished']}", FATE_COL["demolished"], f"demolished, plus {F['counts']['temporary']}\ntemporary venues"),
        (f"{ru['n2']}", COOL, "venues used by\nmore than one Games")]
for i, (big, col, small) in enumerate(nums):
    xx = .045 + i * .235
    fig.text(xx, .435, big, fontproperties=DISP, fontsize=34, color=col, va="top")
    fig.text(xx, .397, small, family=MONO, fontsize=10.5, color=FG, va="top", linespacing=1.4)

# ---- four Games at one scale
fig.text(.045, .348, "From one resort to a whole region: four Games at the same scale (380 km across; dashed: half the venues inside)", family=MONO, fontsize=11.5, color=FG, va="top")
WG = [_shape(f["geometry"]) for f in W["features"]]
for i, k in enumerate(["1896 Summer", "1932 Winter", "2024 Summer", "2026 Winter"]):
    a = fig.add_axes([.045 + i * .232, .175, .21, .158]); g = GD[k]; c0 = np.cos(np.radians(g["clat"])); L = 190
    loc = lambda lon, lat: ((np.asarray(lon) - g["clon"]) * 111.2 * c0, (np.asarray(lat) - g["clat"]) * 111.2)
    a.set_facecolor(SEAc)
    for geom in WG:
        for poly in (geom.geoms if geom.geom_type == "MultiPolygon" else [geom]):
            xs, ys = poly.exterior.xy; px, py = loc(xs, ys)
            if np.min(np.abs(px)) > 600 and np.min(np.abs(py)) > 600: continue
            a.fill(px, py, fc=LANDc, ec="#fff", lw=.5)
    a.add_patch(Circle((0, 0), g["median_km"], fc="none", ec=FG, ls="--", lw=1))
    for v in VS:
        if k in v["games"] and v["lat"] is not None:
            px, py = loc(v["lon"], v["lat"])
            if v["kind"] == 0: a.scatter([px], [py], s=22, c=FATE_COL[v["fate"]], edgecolors="#fff", lw=.4, zorder=4)
            else: a.scatter([px], [py], s=18, facecolors="none", edgecolors=OPENC, lw=1, zorder=3)
    a.set_xlim(-L, L); a.set_ylim(-L, L); a.set_aspect("equal"); a.set_xticks([]); a.set_yticks([])
    for q in a.spines.values(): q.set_color(RULE)
    nm = g["city"].replace("Milan and Cortina d'Ampezzo", "Milan Cortina")
    md = f"{g['median_km']:.1f}" if g["median_km"] < 10 else f"{g['median_km']:.0f}"
    fig.text(.045 + i * .232, .169, f"{nm} {g['year']}\nhalf within {md} km", family=MONO, fontsize=10.5, color=FG, va="top", linespacing=1.3)

# ---- fates by era, known only
fig.text(.045, .133, "What became of the venues whose fate is stated, by when they were first used", family=MONO, fontsize=11.5, color=FG, va="top")
b3 = fig.add_axes([.2, .058, .76, .062]); b3.set_facecolor(BGc)
KS = ["in_use", "converted", "closed", "demolished", "temporary"]
for i, e in enumerate(E):
    tot = sum(e[k] for k in KS); left = 0; yy = len(E) - 1 - i
    for k in KS:
        v = 100 * e[k] / tot; b3.barh(yy, v, left=left, color=FATE_COL[k], height=.7)
        if v >= 7: b3.text(left + 1, yy, f"{v:.0f}%", va="center", fontsize=9.5, color="#fff", fontweight="medium")
        left += v
b3.set_xlim(0, 100); b3.set_yticks(range(len(E))); b3.set_yticklabels([f"{e['era']} (n={e['known']})" for e in E][::-1], fontsize=9.5); b3.set_xticks([])
for q in b3.spines.values(): q.set_visible(False)
b3.tick_params(axis="y", length=0)

fig.text(.045, .006, f"Sources: English Wikipedia categories 'Venues of the ... Olympics' and article intros (CC BY-SA 4.0), Wikidata (CC0), Natural Earth. The sources state a fate\n"
         f"for {F['known_pct']:.0f}% of the {F['n']} buildings of past Games; the rest are 'not clear'. Middle of a Games = median of its venues' coordinates.\n"
         "Analysis and chart: Tristan Hotham, with Python and matplotlib  ·  maps.tristanhotham.com/olympic-venues", family=MONO, fontsize=8.4, color=MUT, linespacing=1.5, va="bottom")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "what_happens_to_olympic_venues.png")
fig.savefig(out, facecolor=BGc, dpi=200)
print("ok", out)
