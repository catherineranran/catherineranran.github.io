# Fear of crime and perceived safety: literature map

Live at <https://ranranli.net/fearofcrime-overview/>. Built like the [bystander map](../bystander-overview/README.md) (same design, same data pipeline). It maps research on fear of crime and perceived safety in three strands:

- **crim**: fear of crime in criminology (concept and measurement, victimisation, vulnerability, disorder, policing, media);
- **env**: environment, place and emotion (built environment and lighting, geography of fear, risk perception and health);
- **tech**: methods and technology (VR, images and street view, experience sampling, online fear).

The page also has a world map of research groups (`labs.json`). MAXLab work is flagged with `maxlab: true` in both files.

| File | What it is |
|---|---|
| `index.html`, `style.css`, `app.js` | The page. D3 v7 and topojson-client come from jsDelivr; there is no build step. |
| `papers.json` | All paper data the page shows. |
| `labs.json` | Research groups for the world map: name, PI, institution, city, country, coordinates, focus, URL, date checked. |
| `world-110m.json` | Natural Earth countries at 1:110m (world-atlas 2.0.2 TopoJSON), bundled so the map needs no API key. |
| `extract.py` | Relevance rules, themes, and field extraction (type, method, sample, verbatim findings), author names, citation year. |
| `queries.py` | The OpenAlex searches the weekly update runs (at most 5 boolean operators each). |
| `update.py` | Weekly OpenAlex search. Writes `candidates.json` and `candidates.md`; never touches `papers.json`. |
| `build.py` | Merges reviewed candidates into `papers.json`. |
| `excluded.txt` | OpenAlex IDs that were reviewed and rejected. |
| `curation.json` | Hand decisions of the first build: key papers, theme corrections, MAXLab flags, checked findings, theme descriptions. |
| `key_check.md` | Check of every key paper against Crossref (title, first author, year, venue). |
| `gather.py`, `crossref_supplement.py`, `fetch_single.py`, `select_records.py`, `assemble.py` | First-build scripts (order in `select_records.py`). Caches go to `/tmp`. |

All scripts use only the Python standard library. Run them from the repository root, for example `python3 fearofcrime-overview/update.py`. No script sends an e-mail address or any personal detail to an API.

**Page rules (Ranran, 18 Dec 2026).** The page has no "About this map" section, and nothing on it (page text, Bridges note, nav links, text rendered by `app.js`, `papers.json` meta) may link to, cite or mention the bystander map. Nothing on it may link to Generative Immersion either: not to generative-immersion.com, not to its research landscape, not to the Generative Immersion Journal Atlas (Ranran, 18 Dec 2026). Weekly updates must keep it that way; papers that study bystanders are fine.

## Weekly procedure ("New this week")

The page works like the bystander page: it compares `meta.updated` with `meta.baseline` (18 Dec 2026, the first build). If they differ, "New this week" lists the papers whose `added` equals `meta.updated`; if they are equal, it lists the 12 most recently published papers. The steps mirror the bystander README; only the differences are noted. Touch nothing outside `fearofcrime-overview/`.

1. `git checkout main && git pull --rebase`
2. `python3 fearofcrime-overview/update.py`. Start date: `last_run` in `update_state.json` minus 30 days (before the first weekly run: 18 Nov 2026). One run is 6 OpenAlex searches, about $0.006 of the shared free $0.10 daily budget. If OpenAlex says the budget is exhausted, stop and report; do not loop. Never register an API key with a personal address.
3. Review `candidates.json`. **Accept** works whose subject is fear of crime, worry about crime, perceived risk of victimisation, or perceived safety from crime, harassment or violence (including online). **Reject** road, patient, food, school-climate and job "safety" or "insecurity"; general crime-rate or victimisation studies with no perception outcome; book front matter; duplicates (ResearchGate copies, translations). Check each candidate's theme (table below) and its `findings`, `method`, `sample` against the abstract; use `"n/a"` when the abstract does not state it. Set `maxlab: true` for papers by MAXLab members.
4. `python3 fearofcrime-overview/build.py`
5. Check the page locally (`python3 -m http.server 8765`, open `/fearofcrime-overview/`): no console errors; "New this week" lists the new papers.
6. Commit only `fearofcrime-overview/` files (`papers.json`, `excluded.txt`, `candidates.json`, `candidates.md`, `update_state.json`):
   `git commit -m "Fear-of-crime overview: weekly update <YYYY-MM-DD> (<n> new papers)"`, then `git pull --rebase && git push origin main`.
7. Wait for the Pages deploy and check <https://ranranli.net/fearofcrime-overview/>.

There is no Zotero step for this map.

| Strand | Theme id | Use it for |
|---|---|---|
| crim | `concept` | what fear of crime is and how it is measured; reviews |
| crim | `victim` | victimisation and fear; the fear–risk paradox |
| crim | `vuln` | gender, age and other social positions; the shadow of sexual assault |
| crim | `disorder` | disorder, incivilities, signal crimes, neighbourhoods, cross-national context |
| crim | `police` | policing, trust and legitimacy |
| crim | `media` | media, politics, punitiveness, terrorism, immigration |
| env | `urban` | lighting, vegetation, prospect–refuge, CPTED, physical interventions |
| env | `geo` | transit, night-time, campus and other places; mapping; avoidance |
| env | `risk` | emotion, risk perception, health and well-being, personality |
| tech | `vr` | virtual reality and simulated environments |
| tech | `imagery` | photographs, street view, crowd-sourced ratings, image experiments |
| tech | `esm` | experience sampling, smartphone apps, physiological measures |
| tech | `online` | fear of cybercrime and online victimisation, social media |

**Key literature.** Set `key: true` rarely: founding works, major reviews and meta-analyses, field-defining studies, and new-method work such as MAXLab's VR studies. When in doubt, leave `key: false` and name the paper in the report.

## How the first build was made (18 Dec 2026)

- **OpenAlex** title search for "fear of crime" / "fear of victimisation" / "worry about crime" / "crime worry" / "crime fear" (the 400 most cited of all years, the 400 most cited since 2018, the 200 most cited since 2024). Also a title-and-abstract search for perceived safety, feelings of safety and similar terms, combined with crime, victimisation, violence, harassment or "at night" (the 200 most cited, plus the 200 most cited since 2018). The exact strings are in `gather.py`.
- **Crossref** searches (34 topic queries and 16 author queries; listed in `crossref_supplement.py`) for VR, experience sampling, lighting, street view, green space, fear of cybercrime, gendered fear, situational fear, measurement, media, policing, transit, terrorism and MAXLab/van Gelder. Matches that passed the relevance rule were looked up one by one in OpenAlex.
- **References.** Works cited at least 6 times by the relevant papers were fetched; those that pass the relevance rule, or are cited at least 12 times (foundations such as routine activities, collective efficacy, cultivation), were added.
- **Thresholds.** Before 2018: at least 15 citations or 3 citations from the map; 2018–2023: at least 3 citations or 2 from the map; 2024 onwards: none.
- **Hand checks.** Off-topic works removed (`excluded.txt`); 77 key papers chosen and checked against Crossref (`key_check.md`); verbatim findings of key papers checked against the abstracts and corrected where the rule picked a background sentence (`curation.json`).
- **Labs.** Chosen from the most frequent authors in the map since 2010 and from MAXLab's projects; each page was opened on 18 Dec 2026.

**Result.** 1,416 papers, 77 of them key; 17 research groups.
