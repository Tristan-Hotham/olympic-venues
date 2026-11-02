"""Blog post and meta (release/blog), Zenodo files and metadata (release/zenodo).
10.5281/zenodo.23878614, https://doi.org/10.5281/zenodo.23878614 and https://blog.tristanhotham.com/2026/10/31/olympic-venues/ stay as placeholders for the publisher."""
import json as _json, shutil, zipfile, importlib.util
from common import *

R = jload(f"{DATA}/results.json")
REL = os.path.join(ROOT, "release"); NAME = "Hotham_After_the_Games"

# the page build checks the shared facts; these are numbers written in words or alt text in the blog and collage
spec = importlib.util.spec_from_file_location("b", os.path.join(ROOT, "code", "04_build_site.py")); spec.loader.exec_module(importlib.util.module_from_spec(spec))
GD = {g["key"]: g for g in R["games"]}; C = R["continents"]
assert (C["europe_summer"], C["europe_winter"], C["na_summer"], C["na_winter"], C["asia_summer"], C["asia_winter"]) == (17, 15, 6, 6, 4, 4)
assert [r["youth"] for r in C["rows"]] == [3, 0, 3, 0, 1, 0] and [r["planned"] for r in C["rows"]] == [1, 1, 0, 1, 0, 1]
held = [g for g in R["games"] if g["held"]]
assert min(g["n"] for g in held if g["season"] == "Summer" and g["year"] >= 1990) == 26 and max(g["n"] for g in held if g["season"] == "Summer") == 45
assert all(14 <= g["n"] <= 20 for g in held if g["season"] == "Winter" and g["year"] >= 1990)
assert all(9 <= g["n"] <= 16 for g in held if g["season"].startswith("Youth"))
assert GD["2028 Summer"]["n"] == 49 and GD["1896 Summer"]["n"] == 7 and GD["1924 Winter"]["n"] == 3
S = [g for g in held if g["season"] == "Summer"]; W = [g for g in held if g["season"] == "Winter"]
assert 2 < min(g["median_km"] for g in S) and max(g["median_km"] for g in S) < 25                                   # "between about 2 and 25 km"
assert all(.1 <= g["median_km"] <= 8 for g in W if g["year"] < 1990)                                                     # "between 0.1 and 8 km before 1990"
assert GD["2026 Winter"]["median_km"] > 100 and 15000 < GD["1956 Summer"]["max_km"] < 16000 and 15000 < GD["2024 Summer"]["max_km"] < 16000
assert [round(e["in_use_pct_known"]) for e in R["fate_eras"]] == [54, 66, 77] and [round(e["demolished_pct_known"]) for e in R["fate_eras"]] == [26, 21, 10]

post = open(os.path.join(ROOT, "code", "blog_template.html"), encoding="utf-8").read()
post = re.sub(r"\{\{(?!IMG|DOI_URL|BLOG_URL|DOI\}\})([^}|]+)(\|(\w+))?\}\}", lambda m: fmt(get(R, m.group(1)), m.group(3)), post)
used = re.findall(r"\{\{IMG\|([^|]+)\|", post)
assert 5 <= len(used) <= 8, len(used)
assert all(re.search(r"^\{\{IMG\|" + re.escape(u), post, re.M) for u in used) and "wp:image" not in post
for img in used:
    assert os.path.exists(f"{REL}/blog/{img}"), img
for fn in os.listdir(f"{REL}/blog"):
    if fn.startswith("b_") and fn not in used:
        os.remove(f"{REL}/blog/{fn}")
assert set(re.findall(r"\{\{[^|}]+\}\}", post)) <= {"https://doi.org/10.5281/zenodo.23878614"}
vis = re.sub(r"<!--.*?-->", "", post, flags=re.S)
for bad in ("\u2014", "\u2013", "--", "DSIT", "DCMS"):
    assert bad not in vis, bad
open(f"{REL}/blog/post.html", "w", encoding="utf-8").write(post)
words = len(re.sub(r"<[^>]+>|\{\{IMG\|[^}]*\}\}", " ", vis).split())
s, F = R["source"], R["fates"]
meta = {"title": "After the Games: what happens to Olympic venues?",
        "slug": "olympic-venues",
        "excerpt": f"I mapped all {s['venues']:,} Olympic venues that Wikipedia lists, from Athens 1896 to Brisbane 2032. The Winter Games have spread from one resort to whole regions, {R['reuse']['n2']} venues served more than one Games, and where the sources say, {F['pct_known']['in_use']:.0f}% are still in use.",
        "seo_description": f"A map of {s['venues']:,} Olympic venues, 1896 to 2032: where the Games went, how far they spread, which venues were reused and which were demolished.",
        "tags": ["Olympics", "sport", "stadiums", "maps", "data visualisation", "cities", "Wikipedia", "Wikidata"],
        "header_alt": f"Title card reading 'After the Games' in black and red on pale paper, beside a world map of Olympic venues dotted green, red, amber, purple and grey, clustered in Europe, North America and East Asia. Text: {s['venues']:,} Olympic venues, 1896 to 2032, mapped; where the sources say, {F['pct_known']['in_use']:.0f}% still in use, {F['counts']['demolished']} demolished, {F['counts']['temporary']} taken down after the Games."}
assert len(meta["seo_description"]) < 160, len(meta["seo_description"])
jsave(meta, f"{REL}/blog/meta.json", indent=2)

# Zenodo
Z = f"{REL}/zenodo"; os.makedirs(Z, exist_ok=True)
for fn in os.listdir(Z):
    os.remove(os.path.join(Z, fn))
shutil.copy(f"{REL}/paper/{NAME}.pdf", f"{Z}/{NAME}.pdf")
zp = f"{Z}/olympic-venues_data_and_code.zip"
with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
    for d in ("code", "data"):
        for fn in sorted(os.listdir(os.path.join(ROOT, d))):
            if fn.endswith(".pyc") or fn == "__pycache__":
                continue
            z.write(os.path.join(ROOT, d, fn), f"olympic-venues/{d}/{fn}")
    for fn in ("README.md", "LICENSE"):
        z.write(os.path.join(ROOT, fn), f"olympic-venues/{fn}")
    z.write(os.path.join(ROOT, "reddit", "collage.py"), "olympic-venues/reddit/collage.py")
tex = open(f"{REL}/paper/{NAME}.tex", encoding="utf-8").read()
ab = re.search(r"\\begin\{center\}\\textbf\{Abstract\}\\end\{center\}\n(.*?)\n\n\\textbf\{Keywords", tex, re.S).group(1)
ab = ab.replace("\\%", "%").replace("\\&", "&")
zmeta = {"title": "After the Games: Where the Olympics Went, How Far Their Venues Spread and What Became of Them",
         "upload_type": "publication", "publication_type": "workingpaper",
         "description": f"<p>{ab}</p><p>Interactive version: <a href=\"{PAGE}\">{PAGE}</a>. Data and code: <a href=\"{REPO}\">{REPO}</a>. Blog post: {BLOG}.</p><p>Venue data derived from English Wikipedia (CC BY-SA 4.0) and Wikidata (CC0); quoted evidence sentences remain CC BY-SA 4.0.</p>",
         "creators": [{"name": "Hotham, Tristan", "affiliation": "Independent researcher", "orcid": "0000-0003-4931-9349"}],
         "keywords": ["Olympic Games", "sports venues", "legacy", "white elephants", "temporary venues", "Winter Olympics", "Wikipedia", "Wikidata", "open data", "maps"],
         "license": "cc-by-4.0", "language": "eng",
         "related_identifiers": [{"identifier": REPO, "relation": "isSupplementedBy", "resource_type": "software"},
                                 {"identifier": PAGE, "relation": "isSupplementedBy", "resource_type": "other"},
                                 {"identifier": "https://en.wikipedia.org/wiki/List_of_Olympic_Games_host_cities", "relation": "isDerivedFrom", "resource_type": "other"},
                                 {"identifier": "https://www.wikidata.org/", "relation": "isDerivedFrom", "resource_type": "dataset"},
                                 {"identifier": "https://www.naturalearthdata.com/", "relation": "isDerivedFrom", "resource_type": "dataset"}],
         "files": sorted(os.listdir(Z))}
sj = _json.dumps(zmeta, ensure_ascii=False) + _json.dumps(meta, ensure_ascii=False)
assert "\u2014" not in sj and "\u2013" not in sj and "--" not in sj
jsave(zmeta, f"{Z}/metadata.json", indent=2)
print("blog words", words, "figures", len(used), "; zenodo", sorted(os.listdir(Z)), os.path.getsize(zp) // 1024, "KB zip")
