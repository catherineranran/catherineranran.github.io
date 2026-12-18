# Partners-in-crime literature map

Live at <https://ranranli.net/partnersincrime-overview/>. This standalone page uses the same design and code as the [bystander map](../bystander-overview/). It maps research on:

- **peers and relationships** (social and developmental psychology): peer selection and influence, conformity and social norms, adolescent risk-taking with peers, deviant peer affiliation, friendships and romantic partners;
- **cheating together** (behavioural ethics, experimental economics): collaborative and group dishonesty, social influence on dishonesty, academic cheating and peers, and the standard dishonesty paradigms;
- **co-offending and delinquent peers** (criminology): differential association and social learning, delinquent peers, network studies of selection versus influence, unstructured socializing, co-offending, gangs.

Three bridge themes connect them: experiments and VR on situational peer influence (MAXLab's Peer Dynamics / Partners in Crime project), self-control and personality as sources of susceptibility, and online peers.

The page is built from one file, `papers.json`. To update the page, update that file and push it to `main`.

| File | What it is |
|---|---|
| `index.html`, `style.css`, `app.js` | The page. Loads D3 v7 from jsDelivr; there is no build step. |
| `papers.json` | Every piece of data the page shows. |
| `extract.py` | Relevance rules, theme rules and field extraction (type, method, sample, findings, authors, citation year). Adapted from `bystander-overview/extract.py`. |
| `collect.py` | First-build OpenAlex searches (`QUERIES`) and fetches of named works and most-cited references. Caches raw records in `/tmp/pic-cache`, outside the repo. |
| `named.txt` | Works added by name (OpenAlex IDs or DOIs): MAXLab/MPI-CSL peer research and classics the searches missed. |
| `make_papers.py` | Builds `papers.json` from the cached records: inclusion rules, Crossref completion, hand theme fixes (`THEME_FIX`) and key papers (`KEY`). |
| `update.py` | Weekly OpenAlex search. Writes `candidates.json` and `candidates.md` for review and never touches `papers.json`. |
| `build.py` | Merges reviewed candidates into `papers.json`. |
| `excluded.txt` | OpenAlex IDs reviewed and rejected. All scripts skip them. |
| `update_state.json` | Date of the last `update.py` run. Created by the first weekly run. |

All scripts use only the Python standard library and send no e-mail address with any request. Run them from the repository root, for example `python3 partnersincrime-overview/update.py`.

**Page rules (Ranran, 18 Dec 2026).** The page has no "About this map" section, and nothing on it (page text, Bridges note, nav links, text rendered by `app.js`, `papers.json` meta) may link to, cite or mention the bystander map. Nothing on it may link to Generative Immersion either: not to generative-immersion.com, not to its research landscape, not to the Generative Immersion Journal Atlas (Ranran, 18 Dec 2026). Weekly updates must keep it that way; papers that study bystanders are fine.

## Weekly procedure

The procedure is the one in `bystander-overview/README.md` ("Weekly procedure"), with these differences:

- Paths: use `partnersincrime-overview/` everywhere; touch nothing outside it.
- Searches: `update.py` reruns the 17 searches in `collect.py`. The start date is the last run minus 30 days (first run: 18 Dec 2026 minus 30 days).
- Review: accept papers about peers, friends, romantic partners, groups or co-offenders in relation to crime, delinquency, antisocial behaviour, risk-taking or dishonesty; and experiments on lying or cheating in pairs or groups. Reject other senses of the words ("peer review", "Lie groups", biomedical "partners in crime"), health-only peer research (smoking, drinking, diet) and bullying papers that do not study peer influence or selection. Check each theme against the table in `extract.THEMES`.
- Key papers: set `key: true` only for a founding work of a theme, a meta-analysis or major review, a field-defining study in a core journal, or new MAXLab/NSCR work on peers. When in doubt, leave it false and name the paper in the report.
- Zotero: there is no Zotero step for this page.
- "New this week": `build.py` sets `added` and `meta.updated` to the day of the merge. The page lists the papers whose `added` equals `meta.updated`; while `meta.updated` equals `meta.baseline` (18 Dec 2026, the first build) it shows the 12 most recently published papers.
- Commit message: `Partners-in-crime overview: weekly update <YYYY-MM-DD> (<n> new papers)`.

The weekly run is started by a scheduled agent outside this repository (as for the bystander map). Until a schedule exists for this page, "New this week" keeps showing the most recent papers of the first build.

## How the first build was made (18 Dec 2026)

- **Sources.** The 17 OpenAlex searches in `collect.py` (the 200 most cited hits of each, plus the 200 most cited since 2018 when a search had more hits). Two of them (online peers; self-control and peers) could not run because the free OpenAlex quota for the day was used up. Then the 250 works most often cited by the relevant hits, the works in `named.txt`, and Crossref for authors, citation years and DOIs.
- **Filtering.** `extract.relevant()` and about 260 hand exclusions (`excluded.txt`). Citation floor: 30 before 2018, 8 for 2018–2023, none from 2024 or for named works.
- **Checks.** Key papers were checked against Crossref (DOI, authors, year, title, venue); themes of key papers and classics were corrected by hand (`THEME_FIX` in `make_papers.py`).
