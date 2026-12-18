# Short-term mindsets literature map

Live at <https://ranranli.net/STM-overview/>. This standalone page uses the same design and data pipeline as the [bystander map](../bystander-overview/). It maps research on short-term mindsets and related constructs, and on their antecedents and consequences, in four strands:

- **psy**: psychology (time perspective, future orientation, self-control, delay of gratification);
- **econ**: economics and decision science (delay discounting, present bias, scarcity);
- **crim**: criminology (short-term mindsets, self-control theory, criminal decision-making);
- **bridge**: life history and evolutionary approaches, harsh and unpredictable environments, and future-self interventions.

The page is built from one file, `papers.json`. To update the page, update that file and push it to `main`. GitHub Pages publishes it within a few minutes.

| File | What it is |
|---|---|
| `index.html`, `style.css`, `app.js` | The page. Loads D3 v7 from jsDelivr; there is no build step. |
| `papers.json` | Every piece of data the page shows. |
| `extract.py` | Relevance rules, theme rules, author names, citation year, and field extraction (type, method, sample, findings). |
| `harvest.py` | The first build (18 Dec 2026): searches, classics, most-cited references, filtering, key flags. |
| `classics.json` | Named classics (DOIs checked in Crossref), the key-literature list, and hand-checked themes. |
| `update.py` | Weekly OpenAlex search. Writes `candidates.json` and `candidates.md` for review and never touches `papers.json`. |
| `build.py` | Merges reviewed candidates into `papers.json`. |
| `excluded.txt` | OpenAlex IDs that were reviewed and rejected. All scripts skip them. |
| `update_state.json` | Date of the last `update.py` run. Created by the first weekly run. |

All scripts use only the Python standard library. Run them from the repository root, for example `python3 STM-overview/update.py`. No script sends an e-mail address or personal name to any API.

To rebuild from scratch: `python3 STM-overview/harvest.py --cache /tmp/stm-overview-cache`. Every request is cached, so a rerun is free. A full run needs about 30 OpenAlex search requests (about $0.03 of OpenAlex's free $0.10 daily budget per IP address), about 1,400 free single-work lookups, 24 Semantic Scholar searches and about 200 Crossref lookups.

---

**Page rules (Ranran, 18 Dec 2026).** The page has no "About this map" section, and nothing on it (page text, Bridges note, nav links, text rendered by `app.js`, `papers.json` meta) may link to, cite or mention the bystander map. Nothing on it may link to Generative Immersion either: not to generative-immersion.com, not to its research landscape, not to the Generative Immersion Journal Atlas (Ranran, 18 Dec 2026). Weekly updates must keep it that way; papers that study bystanders are fine.

## Weekly procedure

This section is written for a weekly automated worker. It starts on a fresh checkout of `main` and has only this file to go on. Do the steps in order. Touch nothing outside `STM-overview/`.

### 0. Start

```sh
git checkout main && git pull --rebase
```

### 1. Search: `update.py`

```sh
python3 STM-overview/update.py
```

- **Since when.** The script keeps works whose OpenAlex `publication_date` is on or after the `last_run` date in `update_state.json` minus 30 days (OpenAlex indexes late). Before the first weekly run there is no state file, so the start is 18 Nov 2026. Use `--since YYYY-MM-DD` to set the start by hand.
- **Queries.** The 15 OpenAlex searches of the first build (`QUERIES` in `harvest.py`).
- **Budget.** Without a key, OpenAlex allows $0.10 per day per IP address, shared with every other script on the same network. One run uses about 15 search requests. If it answers "rate limited" for minutes, stop and report that the search could not run today. Do not loop. `OPENALEX_API_KEY=... python3 STM-overview/update.py` raises the budget.
- **Already handled.** A work is dropped if its OpenAlex ID, DOI or normalised title is already in `papers.json`, `excluded.txt` or `candidates.json`. A journal article with the same title as a preprint already in the map comes through with `replaces: <old id>`.
- **Output.** `candidates.md` is for reading and `candidates.json` is for your decisions. Each candidate has `status: "pending"`.

### 2. Review the candidates

`extract.raw_class` has already removed the usual false hits: "STM" as short-term memory, working memory, animal, plant and fisheries life-history research, corporate short-termism, clinical drug trials, machine-learning uses of "discounting", and non-English works. Still, read each title and abstract.

**Accept** papers that study a present- versus future-focused orientation (short-term mindsets, time perspective, future orientation, consideration of future consequences, delay discounting, present bias, delay of gratification, impulsivity or self-control as a time-horizon construct, future-self continuity), or its antecedents (harsh or unpredictable environments, scarcity and poverty, parenting, stress, life-history strategies, subjective life expectancy) or consequences (offending, risk taking, health behaviour, substance use, finances, education).

**Reject** (`status: "reject"`) papers outside the behavioural sciences, generic poverty or development economics without a link to cognition, choice or time horizons, book front matter and errata, and duplicates of a listed paper.

**Fields.** `type`, `method`, `sample`, `findings` and `summary` come from the abstract by rule. A field the abstract does not state is `"n/a"`. Check `findings`, `method` and `sample` against the abstract; if one is wrong, replace it with `"n/a"`. Never write a finding the abstract does not contain, and never guess a sample size. Authors, year and date are filled for you.

**Theme.** `extract.theme_for` assigns one theme by keyword rule; the strand follows from the theme. Check it:

| Strand | Theme id | Use it for |
|---|---|---|
| psy | `tp` | time perspective, future orientation, consideration of future consequences, measures |
| psy | `selfctrl` | self-control, impulsivity, delay of gratification and the marshmallow test |
| psy | `health` | time orientation and health, risk taking, eating, exercise, sexual risk |
| psy | `achieve` | education, development, ageing, well-being |
| econ | `discount` | delay discounting tasks, measurement, neural and genetic correlates |
| econ | `presbias` | present bias, hyperbolic and quasi-hyperbolic models, time preference elicitation |
| econ | `addict` | discounting and addiction, smoking, alcohol, gambling |
| econ | `scarcity` | scarcity, poverty and socioeconomic status as causes of present-focused choice |
| econ | `finance` | saving, borrowing, credit, commitment devices, retirement |
| crim | `stm` | short-term mindsets (van Gelder, Frankenhuis and colleagues) |
| crim | `gtc` | the general theory of crime and low self-control and offending or victimization |
| crim | `crimtime` | time discounting, deterrence, anticipated early death and criminal decisions |
| bridge | `lht` | life-history theory and evolutionary models |
| bridge | `harsh` | harsh and unpredictable environments, childhood adversity, mortality cues |
| bridge | `futself` | future self, episodic future thinking, interventions (VR, apps, age-progressed images) |

**Key literature.** Set `key: true` only for a founding work of a theme, a major meta-analysis or review, a highly cited study in a core journal, or a new paper on short-term mindsets by van Gelder, Frankenhuis and colleagues. The first build has 77 key papers; a weekly run should add one rarely. When in doubt, leave `key: false` and name the paper in your report.

### 3. Merge: `build.py`

```sh
python3 STM-overview/build.py
```

Accepted candidates are added to `papers.json` with `added` set to today, and `meta.updated` is set to today. Rejected IDs go to `excluded.txt`. Pending candidates stay in `candidates.json`.

**How "New this week" is filled.** The page compares `meta.updated` with `meta.baseline` (18 Dec 2026, the first build). If they differ, the section lists the papers whose `added` equals `meta.updated`. If they are equal, it shows the 12 most recently published papers in the map. A week without accepted papers leaves the previous batch on show.

### 4. Check the page locally

```sh
python3 -m http.server 8765    # from the repository root
```

Open <http://127.0.0.1:8765/STM-overview/> and check that the console shows no errors, that "New this week" lists this week's papers, and that the key/all toggle, map, timeline, table and side panel work.

### 5. Commit and push to `main`

```sh
git add STM-overview/
git status --short          # only STM-overview/ files may appear
git commit -m "STM overview: weekly update <YYYY-MM-DD> (<n> new papers)"
git pull --rebase && git push origin main
```

Commit `papers.json`, `excluded.txt`, `candidates.json`, `candidates.md` and `update_state.json` even when nothing was accepted. Never commit `__pycache__/`.

### Report

Works returned and candidates found; papers accepted and rejected; new key papers with a reason; the commit hash; the live check; any paper you were unsure about.

---

## What a paper record holds

The same fields as the bystander map: `id` (OpenAlex), `doi`, `preprint_doi`, `url`, `title`, `year` (citation year), `date`, `authors`, `authors_full`, `author_sort`, `journal`, `discipline`, `type`, `method`, `sample`, `findings` (verbatim from the abstract, or `"n/a"`), `findings_source`, `summary`, `theme`, `strand`, `era` (`classic` before 2018, `recent` from 2018), `cites` (OpenAlex), `key`, `refs` (cited papers that are also in the map), `merged`, `source` (which search found it) and `added`.

## How the first build was made (18 Dec 2026)

- **Sources.** 15 OpenAlex searches (all years and 2018 onwards, most-cited first, 200 per search); 12 Semantic Scholar searches, whose hits were fetched as OpenAlex records; named classics fetched by DOI (`classics.json`); nine highly cited works without construct words in the title (`WHITELIST_IDS`); and the 700 works most often cited by the relevant papers.
- **Filtering.** The rules in `extract.py`, then citation thresholds: at least 50 citations before 2018, 8 for 2018–2024, 2 for 2025–2026. Named classics and all short-term-mindset papers are kept regardless. Records with the same title are merged, and journal versions replace CrimRxiv/SSRN preprints (`DOI_FIX` in `harvest.py` for those Crossref does not link).
- **Checks.** Title, first author, year and venue of all key papers were compared with Crossref, and a sample of 20 DOIs was resolved at doi.org.
- **Result.** 2,280 papers, 77 of them key.
- **Not used.** Zotero: no Zotero collection was used for this page, and `papers.json` carries no Zotero keys.
