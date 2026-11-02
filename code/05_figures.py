"""Header card, blog figures (release/blog/b_*.png) and paper figures (release/paper/f_*.png). Numbers from data/results.json."""
import matplotlib.patheffects as pe
from matplotlib.patches import Patch, Circle
from matplotlib.lines import Line2D
from figstyle import *

R = jload(f"{DATA}/results.json")
BL = os.path.join(ROOT, "release", "blog"); PA = os.path.join(ROOT, "release", "paper")
os.makedirs(BL, exist_ok=True); os.makedirs(PA, exist_ok=True)
HALO = [pe.withStroke(linewidth=3.5, foreground=SEA)]
HALOP = [pe.withStroke(linewidth=3.5, foreground=BG)]
VS = venues()
GL = R["games"]; GD = {g["key"]: g for g in GL}
gname = lambda g: f"{g['city'].replace('Milan and Cortina d' + chr(39) + 'Ampezzo', 'Milan Cortina')} {g['year']}"


def both(fig, name, blog=True):
    fig.savefig(os.path.join(PA, "f_" + name + ".png"), dpi=200, facecolor=fig.get_facecolor())
    if blog:
        fig.savefig(os.path.join(BL, "b_" + name + ".png"), dpi=150, facecolor=fig.get_facecolor())   # 12 in x 150 dpi = 1800 px wide
    plt.close(fig)


def world_venues(ax, s_b=16, s_o=12, lw=.3):
    outline(ax, fc=SEA, ec="#C9CDD0"); world(ax, ec=BG, lw=lw)
    op = [v for v in VS if v["lat"] is not None and v["kind"] != 0]
    x, y = proj([v["lon"] for v in op], [v["lat"] for v in op]); ax.scatter(x, y, s=s_o, facecolors="none", edgecolors=OPENC, lw=.8, zorder=3)
    for k in ["unknown", "planned", "in_use", "converted", "closed", "temporary", "demolished"]:
        b = [v for v in VS if v["lat"] is not None and v["kind"] == 0 and v["fate"] == k]
        if b:
            x, y = proj([v["lon"] for v in b], [v["lat"] for v in b]); ax.scatter(x, y, s=s_b, c=FATE_COL[k], edgecolors="#fff", lw=.35, zorder=4 + (k != "unknown"))


FL = [Patch(color=FATE_COL[k], label=FATE_NAME[k]) for k in FATE_KEYS] + [Line2D([], [], ls="", marker="o", mfc="none", mec=OPENC, ms=7, label="open air site or town")]

# ---------- world map of venues by fate ----------
fig = plt.figure(figsize=(12, 6.6), facecolor=BG); ax = fig.add_axes([0, .06, 1, .86])
world_venues(ax)
fig.text(.02, .955, f"{R['source']['located']:,} Olympic venues with coordinates, 1896 to 2032, coloured by what the sources say became of them", fontsize=11, color=FG)
fig.legend(handles=FL, loc="lower center", ncol=4, frameon=False, fontsize=9.5, bbox_to_anchor=(.5, -.005))
both(fig, "map")

# ---------- venues per Games ----------
fig, axs = plt.subplots(3, 1, figsize=(12, 7.4), facecolor=BG, sharex=True, gridspec_kw={"height_ratios": [2.2, 1.2, 1]}); fig.subplots_adjust(left=.06, right=.98, top=.9, bottom=.07, hspace=.35)
KC = {"Summer": ["#C8322B", "#E58A80", "#F2C5BF"], "Winter": ["#2F5FA7", "#7FA2D6", "#C3D3EC"], "Youth Summer": ["#B07F12", "#E0A11B", "#F1D28C"], "Youth Winter": ["#23786D", "#5CB3A7", "#A9D9D2"]}
for ax, (nm, ss) in zip(axs, (("Summer Olympics", ["Summer"]), ("Winter Olympics", ["Winter"]), ("Youth Olympics (gold Summer, teal Winter)", ["Youth Summer", "Youth Winter"]))):
    ax.set_facecolor(BG); spines(ax); ax.grid(axis="y", color=RULE); ax.set_axisbelow(True)
    for g in [g for g in GL if g["season"] in ss]:
        parts = [g["built"], g["open_sites"], g["areas"]]; b = 0
        for k, v in enumerate(parts):
            if g["held"]: ax.bar(g["year"], v, bottom=b, width=1.5, color=KC[g["season"]][k])
            else: ax.bar(g["year"], v, bottom=b, width=1.5, facecolor="none", edgecolor=KC[g["season"]][0], ls="--", lw=.8)
            b += v
    ax.set_title(nm, loc="left", fontsize=11.5, color=FG)
a0 = axs[0]
for k, dy in (("1896 Summer", 3), ("2024 Summer", 2), ("2028 Summer", 2)):
    g = GD[k]; a0.text(g["year"], g["n"] + dy, f"{g['n']}", ha="center", fontsize=9.5, color=FG)
axs[1].text(2006, GD["2006 Winter"]["n"] + 1.5, str(GD["2006 Winter"]["n"]), ha="center", fontsize=9.5); axs[1].text(1924, GD["1924 Winter"]["n"] + 1.5, str(GD["1924 Winter"]["n"]), ha="center", fontsize=9.5)
axs[0].set_ylim(0, 56); axs[1].set_ylim(0, 25); axs[2].set_ylim(0, 20); axs[2].set_xlim(1892, 2036)
fig.legend(handles=[Patch(color="#C8322B", label="buildings"), Patch(color="#E58A80", label="open air sites"), Patch(color="#F2C5BF", label="towns and districts"),
                    Patch(facecolor="none", edgecolor="#C8322B", ls="--", label="not yet held")], loc="upper left", bbox_to_anchor=(.05, .995), ncol=4, frameon=False, fontsize=9.5)
both(fig, "counts")

# ---------- spread ----------
fig = plt.figure(figsize=(12, 6), facecolor=BG); ax = fig.add_axes([.1, .08, .88, .78]); ax.set_facecolor(BG)
for g in GL:
    if g["median_km"] is None: continue
    c = SCOL[g["season"]]; x = g["year"] + (.6 if "Winter" in g["season"] else -.6)
    ax.plot([x, x], [g["median_km"], g["max_km"]], color=c, lw=.8, alpha=.35); ax.plot([x - .7, x + .7], [g["max_km"]] * 2, color=c, lw=1.6)
    ax.scatter([x], [max(g["median_km"], .1)], s=46, c=c if g["held"] else BG, edgecolors=c, lw=1.4, zorder=3)
ax.set_yscale("log"); ax.set_ylim(.08, 30000); ax.set_xlim(1892, 2036); spines(ax); ax.grid(axis="y", color=RULE); ax.set_axisbelow(True)
ax.set_yticks([.1, 1, 10, 100, 1000, 10000]); ax.set_yticklabels(["0.1 km", "1 km", "10 km", "100 km", "1,000 km", "10,000 km"])
for k, t, dx, dy, ha, v in (("2026 Winter", "Milan Cortina 2026", -1.5, 1.5, "right", "median_km"), ("2024 Summer", "Teahupoʻo, Tahiti", -1.5, 1.0, "right", "max_km"),
                            ("1956 Summer", "Stockholm, for the horses", 1.5, 1.0, "left", "max_km"), ("1932 Winter", "Lake Placid 1932", 1.5, 1.0, "left", "median_km")):
    g = GD[k]; ax.text(g["year"] + dx, g[v] * dy, t, ha=ha, va="center", fontsize=9.5, color=FG, path_effects=HALOP)
fig.text(.1, .955, "Dots: half of each Games' venues lie within this distance of their middle. Ticks: the farthest venue. Hollow: not yet held.", fontsize=10, color=MUT)
fig.legend(handles=[Line2D([], [], ls="", marker="o", ms=8, mfc=c, mec=c, label=n) for n, c in SCOL.items()], loc="upper left", bbox_to_anchor=(.095, .935), ncol=4, frameon=False, fontsize=9.5)
both(fig, "spread")

# ---------- four Games at one scale ----------
CMP = ["1896 Summer", "1932 Winter", "2024 Summer", "2026 Winter"]
fig, axs = plt.subplots(1, 4, figsize=(12, 3.9), facecolor=BG); fig.subplots_adjust(left=.01, right=.99, top=.82, bottom=.04, wspace=.05)
from shapely.geometry import shape as _shape
WG = [(_shape(f["geometry"])) for f in W["features"]]
for ax, k in zip(axs, CMP):
    g = GD[k]; c0 = np.cos(np.radians(g["clat"])); L = 190
    loc = lambda lon, lat: ((np.asarray(lon) - g["clon"]) * 111.2 * c0, (np.asarray(lat) - g["clat"]) * 111.2)
    ax.set_facecolor(SEA)
    for geom in WG:
        for poly in (geom.geoms if geom.geom_type == "MultiPolygon" else [geom]):
            xs, ys = poly.exterior.xy; x, y = loc(xs, ys)
            if np.min(np.abs(x)) > 600 and np.min(np.abs(y)) > 600: continue
            ax.fill(x, y, fc=LAND, ec="#fff", lw=.5)
    ax.add_patch(Circle((0, 0), g["median_km"], fc="none", ec=FG, ls="--", lw=1))
    vv = [v for v in VS if k in v["games"] and v["lat"] is not None]
    for v in vv:
        x, y = loc(v["lon"], v["lat"])
        if v["kind"] == 0: ax.scatter([x], [y], s=26, c=FATE_COL[v["fate"]], edgecolors="#fff", lw=.4, zorder=4)
        else: ax.scatter([x], [y], s=22, facecolors="none", edgecolors=OPENC, lw=1, zorder=3)
    ax.set_xlim(-L, L); ax.set_ylim(-L, L); ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values(): s.set_color(RULE)
    far = sum(1 for v in vv if km(g["clat"], g["clon"], v["lat"], v["lon"]) > L)
    ax.set_title(f"{gname(g)}\nhalf within {g['median_km']:.1f} km" if g["median_km"] < 10 else f"{gname(g)}\nhalf within {g['median_km']:.0f} km", fontsize=10.5, color=FG, loc="left")
    if far: ax.text(-L + 8, -L + 10, f"+{far} venue{'s' if far > 1 else ''} beyond the frame", fontsize=8.5, color=MUT, path_effects=HALO)
axs[0].plot([-L + 10, -L + 110], [L - 16, L - 16], color=FG, lw=1.6); axs[0].text(-L + 10, L - 34, "100 km", fontsize=8.5, color=FG, path_effects=HALO)
both(fig, "compare")

# ---------- reuse ----------
D = R["reuse"]["top_built"]
fig = plt.figure(figsize=(12, 6.2), facecolor=BG); ax = fig.add_axes([.31, .03, .67, .9]); ax.set_facecolor(BG); ax.axis("off")
for i, d in enumerate(D):
    y = len(D) - i
    ax.text(-.04, y, d["name"], ha="right", va="center", fontsize=10, color=FG, clip_on=False)
    for j, k in enumerate(d["games"]):
        g = GD[k]; ax.barh(y, .95, left=j, height=.72, color=SCOL[g["season"]], alpha=1 if g["held"] else .45)
        ax.text(j + .05, y, gname(g), va="center", fontsize=9.5, color="#fff", fontweight="medium")
ax.set_xlim(0, 3); ax.set_ylim(.4, len(D) + .6)
fig.text(.31, .965, "Buildings listed for the most Games (pale: not yet held)", fontsize=11, color=FG)
both(fig, "reuse")

# ---------- fates by era ----------
E = R["fate_eras"]; KS = ["in_use", "converted", "closed", "demolished", "temporary", "unknown"]
fig, axs = plt.subplots(1, 2, figsize=(12, 4.2), facecolor=BG); fig.subplots_adjust(left=.12, right=.98, top=.8, bottom=.22, wspace=.08)
for ax, known in zip(axs, (False, True)):
    ax.set_facecolor(BG); ks = [k for k in KS if not (known and k == "unknown")]
    for i, e in enumerate(E):
        tot = sum(e[k] for k in ks); left = 0; y = len(E) - 1 - i
        for k in ks:
            v = 100 * e[k] / tot
            ax.barh(y, v, left=left, color=FATE_COL[k], height=.66)
            if v >= 8: ax.text(left + 1.2, y, f"{v:.0f}%", va="center", fontsize=9.5, color="#fff", fontweight="medium")
            left += v
    ax.set_xlim(0, 100); ax.set_yticks(range(len(E))); ax.set_yticklabels([e["era"] for e in E][::-1] if not known else []); ax.set_xticks([]); spines(ax)
    for s in ("left", "bottom"): ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.set_title(("Fate stated in the sources (n = " + ", ".join(str(e["known"]) for e in E) + ")") if known else ("All built venues (n = " + ", ".join(str(e["n"]) for e in E) + ")"), loc="left", fontsize=10.5, color=FG)
fig.legend(handles=[Patch(color=FATE_COL[k], label=FATE_NAME[k]) for k in KS], loc="lower center", ncol=3, frameon=False, fontsize=9, bbox_to_anchor=(.55, -.01))
fig.text(.12, .93, "Built venues of past Games, by the year of the first Games each served", fontsize=11, color=FG)
both(fig, "fates")

# ---------- continents ----------
rows = R["continents"]["rows"]; K = [("summer", "Summer", SCOL["Summer"]), ("winter", "Winter", SCOL["Winter"]), ("youth", "Youth", "#E0A11B"), ("planned", "awarded, not yet held", "#BDB6A8")]
fig = plt.figure(figsize=(12, 3.8), facecolor=BG); ax = fig.add_axes([.15, .08, .82, .75]); ax.set_facecolor(BG)
for i, r in enumerate(rows):
    y = len(rows) - 1 - i; left = 0
    for k, n, c in K:
        if r[k]: ax.barh(y, r[k], left=left, color=c, height=.66); ax.text(left + r[k] / 2, y, str(r[k]), ha="center", va="center", fontsize=9.5, color="#fff", fontweight="medium") if r[k] > 0 else None
        left += r[k]
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r["region"] for r in rows][::-1]); spines(ax); ax.tick_params(axis="y", length=0); ax.set_xlabel("Games")
fig.legend(handles=[Patch(color=c, label=n) for _, n, c in K], loc="upper left", bbox_to_anchor=(.14, .99), ncol=4, frameon=False, fontsize=9.5)
both(fig, "continents")

# ---------- header card 1200 x 630 ----------
fig = plt.figure(figsize=(12, 6.3), dpi=100, facecolor=BG)
ax = fig.add_axes([.38, .2, .62, .72]); world_venues(ax, s_b=9, s_o=6, lw=.2)
fig.text(.04, .86, "After", fontproperties=DISP, fontsize=64, color=FG, va="top")
fig.text(.04, .68, "the", fontproperties=DISP, fontsize=64, color=FG, va="top")
fig.text(.04, .50, "Games", fontproperties=DISP, fontsize=64, color=HOT, va="top")
F = R["fates"]
fig.text(.04, .30, f"{R['source']['venues']:,} Olympic venues, 1896 to 2032, mapped.\nWhere the sources say: {F['pct_known']['in_use']:.0f}% still in use,\n{F['counts']['demolished']} demolished, {F['counts']['temporary']} taken down after the Games.", fontproperties=SERP, fontsize=14, color=FG, va="top", linespacing=1.35)
fig.legend(handles=[Patch(color=FATE_COL[k], label=FATE_NAME[k].replace(", removed after the Games", "").replace(" from the sources", "")) for k in ["in_use", "closed", "demolished", "temporary", "unknown"]],
           loc="lower left", bbox_to_anchor=(.40, .07), ncol=5, frameon=False, fontsize=8.5, handlelength=1, columnspacing=.9)
fig.text(.04, .04, "maps.tristanhotham.com/olympic-venues", fontsize=11, color=MUT)
fig.savefig(os.path.join(ROOT, "header.png"), dpi=100, facecolor=BG)
plt.close(fig)
print("figures done", sorted(os.listdir(BL)), sorted(x for x in os.listdir(PA) if x.endswith(".png")))
