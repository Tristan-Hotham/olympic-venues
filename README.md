# After the Games: where the Olympics went, how far their venues spread and what became of them

A map and analysis of the 1,153 venues in English Wikipedia's 66 categories of Olympic venues, from Athens 1896 to the Games planned for Brisbane 2032: 58 Summer and Winter Games and 8 Youth Olympics (kept separate). Where the Games went, how many venues each used, how spread out they were, which venues served several Games, and what Wikidata and Wikipedia say became of them.

Interactive page: https://maps.tristanhotham.com/olympic-venues/
Paper: https://doi.org/10.5281/zenodo.23878614
Blog post: https://blog.tristanhotham.com/2026/10/31/olympic-venues/

## Headline results

- Hosts: of 55 Summer and Winter Games held to 2026-11-02, 17 Summer and 15 Winter were in Europe (58%); none in Africa (Dakar's 2026 Youth Games are the first there); no Winter Games in the southern hemisphere.
- Size: Summer Games averaged 14.0 venues before 1940 and 38.9 since 1990; Paris 2024 had 45, Los Angeles 2028 lists 49.
- Spread (median distance of venues from the median of their coordinates): Summer Games 8.4 km typically; Winter Games 1.7 km before 1990 and 18.9 km since; Milan Cortina 2026 104 km. Paris 2024's surfing at Teahupo'o was 15,724 km from the middle.
- Reuse: 88 venues (7.6%) served two or more Games, 11 served three (the Los Angeles Memorial Coliseum and Rose Bowl 1932, 1984, 2028; the Melbourne Cricket Ground; four Innsbruck venues). 8 served a Summer and a Winter Games (seven in Beijing, plus Karuizawa).
- Fates: of 788 built venues of past Games, the sources state a fate for 344 (44%). Of those, 70% are in use, 56 demolished, 29 closed or gone, 16 temporary, 2 converted. Gone or closed: 46% of venues first used 1896 to 1936, 34% for 1948 to 1988, 21% for 1992 onwards.

## Files

| File | What it is |
|---|---|
| `index.html` | The interactive page (built by `code/04_build_site.py`; all page data embedded). |
| `header.png` | Social card, 1200 x 630. |
| `data/venues.csv` | One row per venue (1,153): Wikidata id, Wikipedia URL, kind and the rule that set it, coordinates, Games, capacity and dates from Wikidata, fate, source and evidence sentence, Olympic sports named in the intro, Wikidata types. |
| `data/venue_games.csv` | One row per venue and Games (1,252), with the distance from that Games' middle. |
| `data/games.csv` | One row per Games: host, dates, continent, venue counts, median and maximum distance, farthest venue, reuse and fate counts. |
| `data/reused_venues.csv` | Venues listed for two or more Games. |
| `data/fates_by_era.csv`, `data/host_continents.csv` | Summary tables. |
| `data/excluded_members.csv` | The 80 category members that are not venues, with the rule that excluded each. |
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

- English Wikipedia: the 66 venue categories, the opening paragraphs of the venue articles, "List of Olympic Games host cities" (revision 1382947900), "Olympic Games" (revision 1381320135) and "List of Olympic venues" (revision 1374150233). CC BY-SA 4.0. The evidence sentences quoted in `data/venues.csv` and on the page remain under CC BY-SA 4.0.
- Wikidata (dates, capacity, state of use, types). CC0.
- Natural Earth countries and populated places (https://www.naturalearthdata.com/). Public domain.
- Optional base map tiles on the page: © Esri.

## Citation

Hotham, T. (2026) After the Games: where the Olympics went, how far their venues spread and what became of them. Zenodo. https://doi.org/10.5281/zenodo.23878614

Dr Tristan Hotham, Independent researcher. ORCID 0000-0003-4931-9349.

I wrote the text, with drafting and editing assistance from Claude (Anthropic), which also helped prepare the analysis code. I reviewed and checked all text and results.
