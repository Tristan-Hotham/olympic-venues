"""Build index.html from code/page_template.html and code/page_app.js. Every number in the text is a {{path|format}}
token filled from data/results.json; page data (results, site.json, world.json, cities, countries) is embedded. Facts
stated in words are checked here. The full-screen map snippet (code/fullscreen_snippet.html) is pasted before </body>.
10.5281/zenodo.23878614 and https://blog.tristanhotham.com/2026/10/31/olympic-venues/ stay as placeholders for the publisher. Needs data/ only (no raw/)."""
import json
from common import *

R = jload(f"{DATA}/results.json")
SITE = jload(f"{DATA}/site.json")
GD = {g["key"]: g for g in R["games"]}
SP, C, F, RU = R["spread"], R["continents"], R["fates"], R["reuse"]

# facts stated in words (page, blog, paper, collage)
assert GD["1896 Summer"]["within_10"] == GD["1896 Summer"]["located"] - 1 == 6                 # "all but one of them within a short ride"
assert R["counts"]["summer_max_key"] == "2024 Summer" and R["counts"]["winter_max_key"] == "2006 Winter"
assert [g["key"] for g in R["games"] if g["n"] == max(x["n"] for x in R["games"] if x["held"])] == ["2024 Summer"]
assert C["africa_main"] == 0 and C["southern_winter"] == 0 and C["oce_summer"] == 2 and C["sa_summer"] == 1
assert {g["city"] for g in R["games"] if g["season"] == "Winter" and g["region"] == "Asia" and g["held"]} == {"Sapporo", "Nagano", "Pyeongchang", "Beijing"}   # East Asia
assert {g["region"] for g in R["games"] if g["season"].startswith("Youth") and g["held"]} == {"Asia", "Europe", "South America"}
assert sorted(C["cities_repeat"]) == ["Athens", "Beijing", "Innsbruck", "Lake Placid", "London", "Los Angeles", "Paris", "St. Moritz", "Tokyo"]
assert sum(1 for g in R["games"] if g["city"] == "London" and g["held"]) == 3 and sum(1 for g in R["games"] if g["city"] == "Paris" and g["held"]) == 3
assert [g["key"] for g in R["games"] if g["city"] == "Beijing"] == ["2008 Summer", "2022 Winter"]
assert [g["key"] for g in R["games"] if g["region"] == "Africa"] == ["2026 Youth Summer"]
assert SP["summer_most_compact"][0]["key"] == "1936 Summer" and [r["key"] for r in SP["summer_most_compact"][:3]] == ["1936 Summer", "1904 Summer", "1896 Summer"]
assert [r["key"] for r in SP["summer_most_spread"][:2]] == ["1996 Summer", "1984 Summer"]
assert GD["1984 Summer"]["far_name"] == "Harvard Stadium" and GD["1996 Summer"]["far_name"] == "Miami Orange Bowl"
assert SP["winter_most_spread"][0]["key"] == "2026 Winter" and GD["2030 Winter"]["median_km"] > SP["winter_most_spread"][1]["median_km"]   # "next most spread"
assert max(g["median_km"] or 0 for g in R["games"]) == GD["2026 Winter"]["median_km"]                                             # "most scattered of all"
assert GD["2024 Summer"]["far_name"] == "Teahupoʻo" and GD["1956 Summer"]["far_name"] == "Stockholm Olympic Stadium"
assert GD["2008 Summer"]["far_name"] == "Hong Kong Sports Institute" and GD["2016 Summer"]["far_name"] == "Arena da Amazônia"
assert SP["summer_with_far"] == 6
assert RU["coliseum"] == ["1932 Summer", "1984 Summer", "2028 Summer"] and RU["max"] == 3
assert {t["name"] for t in RU["top"] if t["n"] == 3} >= {"Rose Bowl (stadium)", "Exposition Park (urban park)", "Melbourne Cricket Ground", "Bergisel Ski Jump",
                                                         "Eisschnelllaufbahn Innsbruck", "Olympiahalle (Innsbruck)", "Olympic Sliding Centre Innsbruck"}
assert next(t for t in RU["top"] if t["name"] == "Melbourne Cricket Ground")["games"] == ["1956 Summer", "2000 Summer", "2032 Summer"]
assert RU["games_share"][0]["key"] == "1976 Winter" and RU["games_share"][0]["pct"] == 100
assert RU["summer_and_winter"] == 8 and sum("Karuizawa" in n for n in RU["summer_and_winter_list"]) == 1
assert {"Beijing National Stadium", "Water Cube"} <= set(RU["summer_and_winter_list"])
assert R["fate_eras"][0]["gone_pct_known"] > R["fate_eras"][1]["gone_pct_known"] > R["fate_eras"][2]["gone_pct_known"]            # "age matters"
assert F["pct_known"]["in_use"] > 50 and F["pct"]["unknown"] > 50                                                                  # "most still stand", "unknown for most"
DM = {d["name"]: d for d in R["demolished"]["list"]}
assert DM["White City Stadium"]["year"] == 1985 and DM["Wembley Stadium (1923)"]["year"] == 2002 and DM["National Stadium (Tokyo)"]["year"] == 2015
assert DM["Omni Coliseum"]["year"] == 1997 and DM["Atlanta-Fulton County Stadium"]["year"] == 1997 and DM["Georgia Dome"]["year"] == 2017
TM = {d["name"]: d for d in R["temporary"]["list"]}
assert {"Cesano Infantry School Range", "Lazio Pigeon Shooting Stand", "Hachioji Velodrome", "Basketball Arena (London)", "Grand Palais Éphémère",
        "Olympic Stadium (Grenoble)", "Théâtre des Cérémonies", "Pyeongchang Olympic Stadium"} <= set(TM)
assert sum(1 for d in TM.values() if d["games"] == ["2008 Summer"]) == 3
EX = R["ex"]
assert EX["sarajevo_olympic_bobsleigh_and_luge_track"]["fate"] == EX["cesana_pariol"]["fate"] == EX["igman_olympic_jumps"]["fate"] == EX["herndon_stadium"]["fate"] == "closed"
assert "abandoned" in EX["herndon_stadium"]["evidence"] and EX["carioca_arena_2"]["fate"] == "converted"
assert R["source"]["dropped_links"][1][0] == "Toni-Seelos-Olympiaschanze"


def build():
    tpl = open(os.path.join(ROOT, "code", "page_template.html"), encoding="utf-8").read()
    app = open(os.path.join(ROOT, "code", "page_app.js"), encoding="utf-8").read()
    html = re.sub(r"\{\{(?!DOI\}\}|BLOG_URL\}\})([^}|]+)(\|(\w+))?\}\}", lambda m: fmt(get(R, m.group(1)), m.group(3)), tpl)
    left = re.findall(r"\{\{[^}]*\}\}", html)
    assert set(left) <= {"10.5281/zenodo.23878614", "https://blog.tristanhotham.com/2026/10/31/olympic-venues/"}, left[:5]
    J = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    app = app.replace("/*RESULTS*/", J(R)).replace("/*SITE*/", J(SITE)).replace("/*WORLD*/", open(f"{DATA}/world.json", encoding="utf-8").read())
    app = app.replace("/*CITIES*/", J([c for c in jload(f"{DATA}/cities.json") if c["pop"] >= 250000]))
    app = app.replace("/*COUNTRIES*/", J({k: {"name": v["name"], "lx": v["lx"], "ly": v["ly"], "pop": v["pop"]} for k, v in jload(f"{DATA}/countries.json").items()}))
    html = html.replace("/*APPJS*/", app)
    html = html.replace("/*FULLSCREEN*/", open(os.path.join(ROOT, "code", "fullscreen_snippet.html"), encoding="utf-8").read())
    vis = re.sub(r"<script.*?</script>|<style.*?</style>|<!--.*?-->", "", html, flags=re.S)
    vis = re.sub(r"<[^>]+>", " ", vis)
    for bad in ("—", "–", "--", "DSIT", "DCMS", "civil serv"):
        assert bad not in vis, (bad, vis[max(0, vis.find(bad) - 80):vis.find(bad) + 40])
    for scr in re.findall(r"<script>(.*?)</script>", html, flags=re.S):
        for bad in ("—", "–"):
            assert bad not in scr, (bad, scr[max(0, scr.find(bad) - 80):scr.find(bad) + 40])
    open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8").write(html)
    print("index.html", len(html.encode()) // 1024, "KB")


if __name__ == "__main__":
    build()
