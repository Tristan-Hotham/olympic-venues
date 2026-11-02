"""README.md, LICENSE and reddit/post.md, with numbers from data/results.json."""
from common import *

R = jload(f"{DATA}/results.json")
s, c, sp, ru, F, E = R["source"], R["continents"], R["spread"], R["reuse"], R["fates"], R["fate_eras"]
N = lambda v: f"{round(v):,}"
readme = f"""# After the Games: where the Olympics went, how far their venues spread and what became of them

A map and analysis of the {N(s['venues'])} venues in English Wikipedia's {s['categories']} categories of Olympic venues, from Athens 1896 to the Games planned for Brisbane 2032: {s['games_main']} Summer and Winter Games and {s['games_youth']} Youth Olympics (kept separate). Where the Games went, how many venues each used, how spread out they were, which venues served several Games, and what Wikidata and Wikipedia say became of them.

Interactive page: {PAGE}
Paper: https://doi.org/{DOI}
Blog post: {BLOG}

## Headline results

- Hosts: of {s['held_main']} Summer and Winter Games held to {s['today']}, {c['europe_summer']} Summer and {c['europe_winter']} Winter were in Europe ({c['europe_pct']:.0f}%); none in Africa (Dakar's 2026 Youth Games are the first there); no Winter Games in the southern hemisphere.
- Size: Summer Games averaged {R['counts']['summer_pre1940']:.1f} venues before 1940 and {R['counts']['summer_post1990']:.1f} since 1990; Paris 2024 had {R['counts']['paris24']}, Los Angeles 2028 lists {R['counts']['la28']}.
- Spread (median distance of venues from the median of their coordinates): Summer Games {sp['summer_median_of_medians']:.1f} km typically; Winter Games {sp['winter_pre1990_mm']:.1f} km before 1990 and {sp['winter_post1990_mm']:.1f} km since; Milan Cortina 2026 {sp['2026_Winter']['median_km']:.0f} km. Paris 2024's surfing at Teahupo'o was {N(sp['2024_Summer']['max_km'])} km from the middle.
- Reuse: {ru['n2']} venues ({ru['n2_pct']:.1f}%) served two or more Games, {ru['n3']} served three (the Los Angeles Memorial Coliseum and Rose Bowl 1932, 1984, 2028; the Melbourne Cricket Ground; four Innsbruck venues). {ru['summer_and_winter']} served a Summer and a Winter Games (seven in Beijing, plus Karuizawa).
- Fates: of {F['n']} built venues of past Games, the sources state a fate for {F['known']} ({F['known_pct']:.0f}%). Of those, {F['pct_known']['in_use']:.0f}% are in use, {F['counts']['demolished']} demolished, {F['counts']['closed']} closed or gone, {F['counts']['temporary']} temporary, {F['counts']['converted']} converted. Gone or closed: {E[0]['gone_pct_known']:.0f}% of venues first used 1896 to 1936, {E[1]['gone_pct_known']:.0f}% for 1948 to 1988, {E[2]['gone_pct_known']:.0f}% for 1992 onwards.

## Files

| File | What it is |
|---|---|
| `index.html` | The interactive page (built by `code/04_build_site.py`; all page data embedded). |
| `header.png` | Social card, 1200 x 630. |
| `data/venues.csv` | One row per venue ({N(s['venues'])}): Wikidata id, Wikipedia URL, kind and the rule that set it, coordinates, Games, capacity and dates from Wikidata, fate, source and evidence sentence, Olympic sports named in the intro, Wikidata types. |
| `data/venue_games.csv` | One row per venue and Games ({N(s['venue_games_rows'])}), with the distance from that Games' middle. |
| `data/games.csv` | One row per Games: host, dates, continent, venue counts, median and maximum distance, farthest venue, reuse and fate counts. |
| `data/reused_venues.csv` | Venues listed for two or more Games. |
| `data/fates_by_era.csv`, `data/host_continents.csv` | Summary tables. |
| `data/excluded_members.csv` | The {s['excluded']} category members that are not venues, with the rule that excluded each. |
| `data/results.json` | Every number used in the page, paper, blog, collage and post. |
| `data/site.json`, `data/world.json`, `data/cities.json`, `data/countries.json` | Page data and outlines (Natural Earth). |
| `code/` | Scripts, run in order (below), and the page, paper and blog templates. |
| `release/` | Paper PDF and LaTeX source with figures (`paper/`), blog post, figures and meta (`blog/`), Zenodo files (`zenodo/`). |
| `reddit/` | Collage (`collage.py`, PNG) and post text. |

## Method in brief

- Venues: members of the categories "Venues of the YYYY Summer/Winter/Youth Olympics", redirects followed, merged by Wikidata item. Excluded by rule: list and Games pages, athletes' villages and supporters' houses, a media centre and a railway station, events, a ship. Kinds from Wikidata types: built venue, open air site, town, district or campus. Two links from Sapporo 1972 to Seefeld, Austria, are treated as category errors.
- Spread: the middle of a Games is the median latitude and longitude of its venues; great circle distances; rivers, roads and canals left out.
- Fates (built venues only): Wikidata first (P576 demolished or dissolved date if not before the last Games; temporary venue types or opened within two years before and demolished within a year after the Games; closed, defunct or decommissioned; in use), then the first 1,500 characters of the Wikipedia article, sentence by sentence, counting demolition, closure or conversion only when the subject is the venue itself; past tense descriptions count as closed or gone, present tense as in use. Otherwise unknown. Evidence is kept for every classification.
- Caveats: Wikipedia's list, not an official one; most fates unknown; known fates likely skewed towards dramatic cases; "in use" means described as a working venue.

## How to rerun

Needs Python 3 with numpy, pandas, shapely, pyproj, matplotlib, lxml and fontTools, xelatex and pdftotext; node with Playwright for `code/qa.js`. Steps 01 to 03 read `raw/` (the Wikipedia and Wikidata snapshot, not included in the repository) and Natural Earth in `/home/claude/newdata/raw/geo/` (set `OV_RAW`, `OV_GEO`); steps 04 onward need only `data/`. Intermediate files go to `/dev/shm/olympicvenues/work` (set `OVTMP`).

```
python3 code/01_clean.py        # categories, Wikidata, Games; kinds and fates
python3 code/02_geo.py          # outlines, countries and city labels
python3 code/03_results.py      # results.json, data tables, page data
python3 code/04_build_site.py   # index.html
python3 code/05_figures.py      # header, blog and paper figures
python3 code/06_paper.py        # paper PDF
python3 reddit/collage.py       # collage
python3 code/07_readme.py       # README, LICENSE, Reddit post
python3 code/08_release.py      # blog post, Zenodo files
```

## Sources and licences

- English Wikipedia: the {s['categories']} venue categories, the opening paragraphs of the venue articles, "List of Olympic Games host cities" (revision {s['revid_hosts']}), "Olympic Games" (revision {s['revid_games']}) and "List of Olympic venues" (revision {s['revid_venues']}). CC BY-SA 4.0. The evidence sentences quoted in `data/venues.csv` and on the page remain under CC BY-SA 4.0.
- Wikidata (dates, capacity, state of use, types). CC0.
- Natural Earth countries and populated places (https://www.naturalearthdata.com/). Public domain.
- Optional base map tiles on the page: © Esri.

## Citation

Hotham, T. (2026) After the Games: where the Olympics went, how far their venues spread and what became of them. Zenodo. https://doi.org/{DOI}

Dr Tristan Hotham, Independent researcher. ORCID 0000-0003-4931-9349.

{AI}
"""
open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8").write(readme)

lic = """MIT License

Copyright (c) 2026 Tristan Hotham

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE."""
lic += """


This licence covers the code in code/, reddit/collage.py and the page scripts.
The text of the page, paper and blog post, the figures and the derived data
files in data/ are released under CC BY 4.0, except that sentences quoted
from English Wikipedia as evidence (the fate_evidence column of
data/venues.csv, the evidence fields of data/site.json and data/results.json,
and the quotations on the page) remain under CC BY-SA 4.0, as does Wikipedia
text generally. Venue lists, coordinates and host data are derived from
English Wikipedia (CC BY-SA 4.0); dates, capacities and types from Wikidata
(CC0). Natural Earth is public domain.
"""
open(os.path.join(ROOT, "LICENSE"), "w", encoding="utf-8").write(lic)

post = f"""## Title

[OC] What happens to Olympic venues? I mapped all {N(s['venues'])} that Wikipedia lists, 1896 to 2032. Where the sources say, {F['pct_known']['in_use']:.0f}% are still in use, {F['counts']['demolished']} have been demolished and {F['counts']['temporary']} were temporary

## Body

Every venue in English Wikipedia's {s['categories']} "Venues of the ... Olympics" categories, matched to Wikidata, for {s['games_main']} Summer and Winter Games and {s['games_youth']} Youth Games. Summer Games stay compact (half the venues within about {sp['summer_median_of_medians']:.0f} km of the middle), but the Winter Games left the single resort behind: {sp['winter_pre1990_mm']:.1f} km before 1990, {sp['winter_post1990_mm']:.0f} km since, and {sp['2026_Winter']['median_km']:.0f} km for Milan Cortina 2026. {ru['n2']} venues served more than one Games; the LA Coliseum is on its third. The big caveat: the sources state a fate for only {F['known_pct']:.0f}% of the {F['n']} buildings of past Games, so the shares are of known cases. Of those, venues first used before 1940 are {E[0]['gone_pct_known']:.0f}% gone or closed, those since 1992 {E[2]['gone_pct_known']:.0f}%. Interactive map, with the evidence sentence behind every classification: {PAGE}

## Source comment

Source: English Wikipedia categories "Venues of the YYYY Summer/Winter/Youth Olympics" and article intros (CC BY-SA 4.0), Wikidata dates, capacities and states of use (CC0), "List of Olympic Games host cities" for hosts and dates. Outlines: Natural Earth. Fate rules: Wikidata first, then plain phrases in the intro ("was demolished", "was a temporary venue", "abandoned") only when they are about the venue itself; everything else is "not clear".

Tools: Python (pandas, shapely, pyproj, matplotlib); MapLibre for the interactive map.

Interactive version: {PAGE}
Paper: https://doi.org/{DOI}
Blog post: {BLOG}
"""
for t in (readme, post):
    for bad in ("—", "–", "--", "DSIT", "DCMS"):
        assert bad not in t.replace("```", "").replace("|---|---|", ""), bad
os.makedirs(os.path.join(ROOT, "reddit"), exist_ok=True)
open(os.path.join(ROOT, "reddit", "post.md"), "w", encoding="utf-8").write(post)
print("readme, licence, post ok")
