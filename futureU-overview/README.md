# FutureU literature map: future self, self-regulation, outcomes

Live at <https://ranranli.net/futureU-overview/> (the path has a capital U; GitHub Pages paths are case-sensitive). The page is built like [/bystander-overview/](../bystander-overview/) and uses the same design and data pipeline. It maps research on:

- **the future self**: future self-continuity, future-self interventions (including FutureU), possible selves, future orientation and time perspective;
- **self-regulation and goal pursuit**: self-control, goal setting and implementation intentions, episodic future thinking, delay discounting;
- **outcomes**: hopelessness, depression and anxiety; wellbeing, health, saving and academic outcomes; delinquency and offending; time horizons in criminal decision making.

Three bridge themes connect the strands: personality and individual differences, virtual reality and avatars, and smartphone interventions and experience sampling.

The page is built from one file, `papers.json`. To update the page, update that file and push it to `main`. GitHub Pages publishes it within a few minutes.

| File | What it is |
|---|---|
| `index.html`, `style.css`, `app.js` | The page (adapted from bystander-overview). Loads D3 v7 from jsDelivr; there is no build step. |
| `papers.json` | Every piece of data the page shows. |
| `extract.py` | Relevance rules, theme rules and theme descriptions for this topic; author names, citation year and field extraction (type, method, sample, findings) copied from bystander-overview. |
| `gather.py` | First build, step 1: the OpenAlex searches and the most-cited references, cached in a scratch directory. |
| `build_initial.py` | First build, step 2: rules, citation thresholds, hand-checked themes and key papers, Crossref checks; writes `papers.json`. |
| `update.py` | Weekly OpenAlex search. Writes `candidates.json` and `candidates.md` for review and never touches `papers.json`. |
| `build.py` | Merges reviewed candidates into `papers.json`. |
| `excluded.txt` | OpenAlex IDs that were reviewed and rejected. All scripts skip them. |
| `update_state.json` | Date of the last `update.py` run. Created by the first weekly run. |

All scripts use only the Python standard library. Run them from the repository root, for example `python3 futureU-overview/update.py`. No script sends a name or e-mail address to any API.

There is no Zotero collection for this map yet, so papers carry no Zotero keys and the page shows no "Open in Zotero" links. `build.py --zotero` and `--ris` work as in bystander-overview if a collection is set up later.

---

**Page rules (Ranran, 18 Dec 2026).** The page has no "About this map" section, and nothing on it (page text, Bridges note, nav links, text rendered by `app.js`, `papers.json` meta) may link to, cite or mention the bystander map. Nothing on it may link to Generative Immersion either: not to generative-immersion.com, not to its research landscape, not to the Generative Immersion Journal Atlas (Ranran, 18 Dec 2026). Weekly updates must keep it that way; papers that study bystanders are fine.

## Weekly procedure

Written for the weekly automated worker. Start on a fresh checkout of `main`. Touch nothing outside `futureU-overview/`.

```sh
git checkout main && git pull --rebase
python3 futureU-overview/update.py
```

1. **Search.** `update.py` reruns the 12 searches of the first build (`QUERIES` in `update.py`) and keeps works whose OpenAlex `publication_date` is on or after the last run minus 30 days (OpenAlex indexes late). Before the first weekly run the start is 18 Nov 2026 (the first build, 18 Dec 2026, minus 30 days). `--since YYYY-MM-DD` sets the start by hand. Without an API key OpenAlex allows $0.10 a day per IP address, shared with everything else on the network; one run costs about $0.015. If OpenAlex answers "Insufficient budget", stop and report it; do not loop. Never add a personal e-mail address to a request.
2. **Review** each pending candidate in `candidates.json` (read `candidates.md`).
   - **Accept** papers on: the future self, future self-continuity or future-self interventions; possible selves; future orientation, time perspective or consideration of future consequences; self-control, goal setting, implementation intentions, episodic future thinking or delay discounting *as psychological processes*; and these constructs in relation to mental health, wellbeing, health behaviour, saving, delinquency or offending.
   - **Reject** organisational, marketing and management uses (firm "future orientation", goal setting for sales teams), medical and engineering uses of "self-control" or "prospective", animal studies, book front matter, and duplicates (another version or translation of a listed paper).
   - **Fields.** Check `findings`, `method` and `sample` against the abstract. If one is wrong, replace it with `"n/a"`. Never write a finding the abstract does not contain.
   - **Theme.** The keyword rule (`extract.raw_class`) can misfile papers; check it. Theme ids and strands are in `THEMES` in `extract.py`; descriptions are in `THEME_DESC`.
   - **Key.** Set `key: true` rarely: a meta-analysis or major review, a field-defining paper, or a new FutureU or MAXLab study of the future self. When in doubt, leave `false` and name the paper in the report.
3. **Merge.** `python3 futureU-overview/build.py`. Accepted papers get `added` = today and `meta.updated` = today; rejected IDs go to `excluded.txt`; pending ones stay.
4. **Check locally**: `python3 -m http.server 8765` from the repository root, open <http://127.0.0.1:8765/futureU-overview/>, check the console, "New this week", the map, timeline, table and one detail panel.
5. **Commit and push** only `futureU-overview/` files: `git add futureU-overview/ && git commit -m "FutureU overview: weekly update <YYYY-MM-DD> (<n> new papers)" && git pull --rebase && git push origin main`. Never commit `__pycache__/`. If nothing was accepted, still commit `update_state.json` and the candidate files.
6. **Check the live page** after the deploy.

**How "New this week" is filled.** The page compares `meta.updated` with `meta.baseline` (18 Dec 2026, the first build). If they differ, it lists the papers whose `added` equals `meta.updated`, newest publication date first. If they are equal, it shows the 12 most recently published papers in the map. A week without accepted papers leaves `meta.updated` unchanged, so the section keeps showing the previous batch.

---

## What a paper record holds

The same fields as in bystander-overview (see its README): `id` (OpenAlex work ID), `doi`, `url`, `preprint_doi` (when OpenAlex filed a journal article under a CrimRxiv, PsyArXiv or OSF DOI), `title`, `year` (Crossref issue year), `date`, `authors`, `authors_full`, `author_sort`, `journal`, `discipline`, `type`, `method`, `sample`, `findings` (verbatim from the abstract or `"n/a"`), `findings_source`, `summary`, `theme`, `strand` (`self`, `reg`, `out` or `bridge`), `era`, `cites`, `key`, `zotero`, `in_zotero_before`, `refs`, `merged`, `added`.

## How the first build was made (18 Dec 2026)

```sh
python3 futureU-overview/gather.py --cache /tmp/futureU-cache
python3 futureU-overview/build_initial.py --cache /tmp/futureU-cache
```

- **Searches.** The 12 OpenAlex searches in `gather.py`, sorted by citations, plus a pass restricted to 2018 and later for the broad topics. The OpenAlex daily budget ran out before the last searches (recent episodic future thinking, delay discounting, future thinking and mental health, future orientation and crime). These were run as Crossref searches (1,000 results each, title-filtered, at least 15 Crossref citations), and the matching OpenAlex records were fetched one by one by DOI, which costs nothing.
- **References.** The works cited at least six times by the search hits (600 works), fetched by ID.
- **Named works.** Classics and FutureU papers missing from the searches were fetched by DOI (Parfit 1971; Zimbardo & Boyd 1999; Gottfredson & Hirschi 1990; Pratt & Cullen 2000; Hershfield 2011, 2019; Bartels & Rips 2010; Bartels & Urminsky 2011; Nagin & Pogarsky 2004; Loughran et al. 2012; Oettingen 2012; Schacter et al. 2017; Seligman et al. 2013; Mertens et al. 2024; van Gelder et al. 2025; the DID-guide).
- **Filtering.** The rules in `extract.py`, per-theme citation thresholds (`MIN_CITES` in `build_initial.py`) and the hand exclusions in `excluded.txt`.
- **Crossref.** Every DOI was looked up for author particles, the issue year and journal versions of preprints (relation links, then an exact title match). Hal Hershfield published as Ersner-Hershfield until 2010; the name printed on each paper is used.
- **Key papers.** 77, listed in `KEY` in `build_initial.py`, each checked against Crossref for title, first author, year and venue.

**Result.** 2,170 papers, 77 of them key.
