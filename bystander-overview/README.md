# Bystander & guardianship literature map

Live at <https://ranranli.net/bystander-overview/>. This standalone page uses the same look as the journal atlases. It maps research on:

- **bystander intervention** (social psychology),
- **guardianship** (criminology),
- **the future of crime** (AI-enabled crime, and blame for harm done by AI and robots).

Three bridge themes connect these strands: personality, immersive/VR methods, and bystander responses to embodied AI agents.

The page is built from one file, `papers.json`. To update the page, update that file and push it to `main`. GitHub Pages publishes it within a few minutes.

| File | What it is |
|---|---|
| `index.html`, `style.css`, `app.js` | The page. Loads D3 v7 from jsDelivr; there is no build step. |
| `papers.json` | Every piece of data the page shows. |
| `extract.py` | Relevance rules, theme rules, author names, citation year, and field extraction (type, method, sample, findings). |
| `update.py` | Weekly OpenAlex search. Writes `candidates.json` and `candidates.md` for review and never touches `papers.json`. |
| `build.py` | Merges reviewed candidates into `papers.json`. |
| `zotero_add.py` | Adds key papers to the two Zotero collections. Dry run unless `--yes`. |
| `excluded.txt` | OpenAlex IDs that were reviewed and rejected (off-topic, or duplicates of a listed paper). Both scripts skip them. |
| `update_state.json` | Date of the last `update.py` run. Created by the first weekly run. |

All scripts use only the Python standard library. Run them from the repository root, for example `python3 bystander-overview/update.py`.

---

## Weekly procedure

This section is written for the weekly automated worker. It starts on a fresh checkout of `main` and has only this file to go on. Do the steps in order. Touch nothing outside `bystander-overview/`.

### 0. Start

```sh
git checkout main && git pull --rebase
```

### 1. Search: `update.py`

```sh
python3 bystander-overview/update.py
```

- **What "since the last run" means.** The script keeps works whose OpenAlex `publication_date` is on or after the start date, which is the `last_run` date in `update_state.json` minus 30 days. The overlap is there because OpenAlex indexes papers late, and sometimes back-dates them. Before the first weekly run there is no state file, so the start is 15 Nov 2026 (the first build, 15 Dec 2026, minus 30 days). After the run, `last_run` is set to today. Use `--since YYYY-MM-DD` to set the start date by hand, for example after a missed week.
- **Queries.** The script reruns the 9 OpenAlex searches that built the map: bystander/upstander in titles, guardianship plus crime terms, place managers, informal social control and collective efficacy, moral and civil courage, defenders in bullying, robots and AI agents with abuse/blame/bystander terms, AI and crime, and the future of crime. The query strings are in `QUERIES` in `update.py`.
- **Budget.** Without a key, OpenAlex allows a small free budget per day ($0.10, enough for several runs). If it answers "rate limited" for minutes, stop and report that the search could not run today. Do not loop. `OPENALEX_API_KEY=... python3 update.py` raises the budget. Never add a personal e-mail address to any request.
- **Already handled.** A work is dropped if its OpenAlex ID, DOI or normalised title is already in `papers.json`, in `excluded.txt` or in `candidates.json`. There is one exception: when a journal article has the same title as a preprint or proceedings record already in the map, it comes through with `replaces: <old id>` (see step 3).
- **Output.** `candidates.md` is for reading and `candidates.json` is for your decisions. Each candidate has `status: "pending"`.

### 2. Review the candidates: relevance, fields, theme, key

Open `candidates.json` and decide on each pending candidate.

**Relevance.** `extract.raw_class` has already removed the usual false hits:
- medical and biological uses of "bystander" (the radiation bystander effect, bystander CPR, cells, drugs);
- legal guardianship of adults or children;
- AI used as a tool for policing, detection or courts (the map covers AI used to commit or cause harm);
- non-English works.

Still, read each title and abstract. **Accept** papers that study one of these:
- people who witness harm, bullying, harassment or crime and whether they intervene (any setting, including online, workplace and VR);
- guardianship, place managers, handlers, collective efficacy or informal social control in relation to crime;
- moral courage in confronting norm violations;
- robots or AI agents as targets of abuse, or people's reactions to such abuse;
- crime committed with AI (deepfakes, AI-enabled fraud and scams, the future of crime);
- blame and responsibility when an AI system or robot causes harm.

**Reject** (`status: "reject"`):
- medical metaphors ("bystander" organ damage, "guardian" cells);
- generic AI-ethics, governance and law-enforcement-tool papers;
- book front matter, errata and conference programmes;
- duplicates of a listed paper (another version, a translation, a thesis chapter of the same study).

Rejected IDs go to `excluded.txt` and never come back.

**Fields.** `extract.py` fills these from the OpenAlex abstract by rule:
- `type`: empirical, theoretical, review or meta-analysis;
- `method`;
- `sample`;
- `findings`: verbatim result sentences from the abstract;
- `summary`.

Any field the abstract does not state is the string `"n/a"`. Check `findings`, `method` and `sample` against the abstract. If one is wrong, replace it with `"n/a"`. Never write a finding the abstract does not contain, and never guess a sample size.

Authors, year and date are filled for you. Do not retype them:
- **Authors.** Family names come from Crossref and keep their particles ("van Gelder", "de Gelder", "van der Ploeg"). Names printed in all capitals are put in normal case.
- **Year.** The citation year: the journal issue year from Crossref `published-print`, otherwise Crossref `issued`, otherwise OpenAlex.
- **Date.** When the published version first appeared. It is used to order "New this week".
- **Preprint DOIs.** If OpenAlex filed a journal article under its preprint DOI (CrimRxiv, PsyArXiv, SSRN), `extract.py` swaps in the journal DOI and keeps the old one as `preprint_doi`.

**Strand and theme.** `extract.theme_for` assigns one theme by keyword rule, and the strand follows from the theme (`THEMES` in `extract.py`). The rule is keyword-driven and can misfile papers, so check every candidate's theme against what the paper actually does:

| Strand | Theme id | Use it for |
|---|---|---|
| psy | `effect` | the bystander effect itself, decision models (Latané & Darley), lab experiments on group size and diffusion of responsibility, broad reviews |
| psy | `boundary` | when the effect weakens or reverses: danger, social identity and group membership, friends vs strangers, group processes |
| psy | `realworld` | CCTV footage, police records, naturally occurring emergencies (not lab experiments) |
| psy | `sexviol` | sexual violence, harassment, dating violence; bystander programmes such as Bringing in the Bystander and Green Dot |
| psy | `bully` | school bullying: defenders, participant roles, school programmes |
| psy | `online` | cyberbullying, online hate, social-media bystanders |
| psy | `courage` | moral and civil courage, confronting prejudice |
| psy | `contexts` | other settings: workplace, family violence, health care, racism, public transport |
| bridge | `person` | personality and individual differences in intervening |
| bridge | `immersive` | VR and immersive methods for bystander or offender behaviour |
| bridge | `embodiedai` | bystanders and robots or AI agents: abuse of robots, helping robots, robots as co-bystanders |
| crim | `gtheory` | routine activity theory and the concept of the capable guardian |
| crim | `gvict` | guardianship as a predictor of victimization risk (e.g. lifestyle–routine activity studies) |
| crim | `gaction` | what guardians actually do: guardianship in action, willingness to intervene, reactive guardianship, guardian presence and deterrence |
| crim | `place` | place managers and handlers |
| crim | `ce` | collective efficacy, neighbourhood informal social control |
| foc | `aicrime` | AI-enabled crime, criminology of AI, future of crime |
| foc | `deepfake` | deepfakes, voice clones, AI-written phishing and fraud |
| foc | `blame` | blame, punishment and responsibility for harm done by AI systems and robots |

**Key literature.** Set `key: true` only for a paper that meets one of the criteria used for the first build:
- a founding or agenda-setting work of a theme (e.g. Latané & Darley, Cohen & Felson, Reynald, Caldwell et al. 2020);
- a meta-analysis or major systematic review of bystander intervention, guardianship or AI-enabled crime;
- a highly cited or field-defining empirical paper in a core journal (*Psychological Bulletin*, *JPSP*, *American Psychologist*, *Criminology*, *JRCD*, *J Quant Criminol*, *J Exp Criminol*, *Crime Science*, HRI);
- a paper in the line of work Ranran builds on: real-world CCTV evidence (Levine, Liebst, Lindegaard, Philpot), VR bystander and guardian experiments (van Gelder and the MAXLab), reactive guardianship and bystander decision-making (Barnum, Nagin), moral courage and personality (Baumert), and studies that test human intervention when robots or AI agents are abused.

The first build has 78 bystander and guardianship key papers and 23 future-of-crime key papers. A weekly run should add a key paper rarely. When in doubt, leave `key: false` and name the paper in your report so Ranran can decide.

### 3. Merge: `build.py`

```sh
python3 bystander-overview/build.py
```

What it does:
- **Accepted candidates** are added to `papers.json` with `added` set to today. If any were accepted, `meta.updated` is set to today.
- **Rejected candidates** are appended to `excluded.txt`.
- **Pending candidates** stay in `candidates.json` for next week.
- **`replaces`.** An accepted candidate with `replaces` takes the place of the listed preprint. It keeps the preprint's key flag, Zotero key and theme. Citation links are redirected, and the preprint ID goes to `excluded.txt`.

**How "New this week" is filled.** The page compares `meta.updated` with `meta.baseline` (15 Dec 2026, the first build):
- If they differ, the section lists the papers whose `added` equals `meta.updated`, newest publication date first.
- If they are equal (nothing was added since the first build), it shows the 12 most recent publication dates in the map.

If a week brings no accepted papers, `meta.updated` stays as it was. The section then keeps showing the previous batch.

### 4. Zotero: new key papers only

Only key papers go into Zotero. All other papers are on the website only.

| Papers | Collection | Collection key |
|---|---|---|
| key, strand psy, crim or bridge | My Library / PostDoc: Psych x Crim / Criminology and beyond / § Bystandership / **Key literature** | `JKNRNWBN` |
| key, strand foc | My Library / PostDoc: Psych x Crim / Criminology and beyond / **§ future of crime** | `YR78WAF4` |

**Rules.**
- Never put anything into § Bystandership itself or into its other subcollections.
- Never edit, move or re-import an item that is already in the library.
- Never import into whatever collection happens to be selected in Zotero.
- Don't change Zotero settings and don't restart Zotero.

```sh
python3 bystander-overview/zotero_add.py         # dry run: lists what it would add or import
python3 bystander-overview/zotero_add.py --yes   # do it
```

The script works in this order:
1. **Zotero not running.** It stops with exit code 2 and changes nothing. Then skip this step, still publish the page, and say in the report that the Zotero import is pending.
2. **Already in the library.** It looks each key paper up in the local library by DOI and title. A paper that is already there is never imported again. If it is not yet in its collection, it is added with Better BibTeX `collection.scanAUX("//PostDoc: Psych x Crim/Criminology and beyond/§ Bystandership/Key literature", file.aux)`, or the § future of crime path. The `.aux` file holds one `\citation{citekey}` line per item, and the citation keys come from `item.citationkey`. This only adds a collection link to the existing item.
3. **New papers.** It imports them as RIS through the connector (`POST /connector/import?session=<id>`). It then moves the session into the target collection (`POST /connector/updateSession {"sessionID": ..., "target": "C<id>"}`). The connector id is looked up by the full path in the `targets` list of `python3 ~/.claude/skills/zotero/scripts/zotero.py selected-target --json`. On 15 Dec 2026 it was C585 for Key literature and C586 for § future of crime. If the path is not found, nothing is imported. If `updateSession` fails, the script stops and says so; report it, because the items are then in the selected collection.
4. **Keys and tags.** It writes the Zotero keys back to `papers.json`, and new items get `imported: <date>`. Imported items carry the tags `bystander-overview`, `bo: <theme>` and `key-lit`.

Check the script's `ok` / `CHECK` lines and report any `CHECK`.

### 5. Check the page locally

```sh
python3 -m http.server 8765    # from the repository root
```

Open <http://127.0.0.1:8765/bystander-overview/> and check:
- the console shows no errors;
- "New this week" lists this week's papers;
- the key and all-papers toggle, the map, the timeline and the table work;
- one new paper's side panel shows its DOI, and its Zotero link if it is key.

### 6. Commit and push to `main`

```sh
git add bystander-overview/
git status --short          # only bystander-overview/ files may appear
git commit -m "Bystander overview: weekly update <YYYY-MM-DD> (<n> new papers)"
git pull --rebase && git push origin main
```

- Commit only files under `bystander-overview/`: `papers.json`, `excluded.txt`, `candidates.json`, `candidates.md`, `update_state.json` and any script fix.
- Never commit `__pycache__/`.
- If nothing was accepted, still commit `update_state.json` and the candidate files, so next week starts from the right date.

### 7. Check the live page

Wait a few minutes for GitHub Pages to deploy (`gh run list --limit 3` shows the "pages build and deployment" run). Then open <https://ranranli.net/bystander-overview/> and confirm that "New this week" shows the new papers. Take a screenshot.

### Report

Include:
- works returned and candidates found;
- papers accepted and rejected;
- new key papers, if any, with a reason for each;
- Zotero: added, imported, or skipped and why;
- the commit hash;
- the live check;
- any paper you were unsure about.

---

## What a paper record holds

| Field | Contents |
|---|---|
| `id` | OpenAlex work ID, or `Z<zotero key>` for items that exist only in Zotero |
| `doi`, `url` | The published version's DOI and link. `preprint_doi` holds the old DOI when a preprint DOI was replaced. |
| `title` | Title |
| `year` | Citation (issue) year |
| `date` | When the published version first appeared |
| `authors` | Short form for display: "van Gelder et al." |
| `authors_full` | Full author list |
| `author_sort` | Family names without particles, used to sort the author column (Dutch/German convention: van Gelder sorts under G) |
| `journal`, `discipline` | Venue and its discipline |
| `type`, `method`, `sample`, `findings`, `summary` | Extracted from the abstract by rule; `"n/a"` when the abstract does not state it |
| `findings_source` | `abstract`, or `curated` for the one book without an abstract (Latané & Darley 1970) |
| `theme`, `strand` | Theme id and its strand: `psy`, `crim`, `foc` or `bridge` |
| `era` | `classic` (before 2018) or `recent` (2018 and later) |
| `cites` | Citation count from OpenAlex |
| `key` | Whether the paper is key literature |
| `zotero`, `in_zotero_before`, `imported` | Zotero item key; whether the item was in Ranran's library before 15 Dec 2026; import date for new items |
| `refs` | IDs of cited papers that are also in the map |
| `merged` | IDs of duplicate records folded into this one |
| `added` | Date the paper was added by a weekly run |

Theme descriptions (`meta.themes[].desc`) appear under the filters when that theme is selected.

## How the first build was made (15 Dec 2026)

**Sources.**
- OpenAlex title and abstract searches on:
  - bystander intervention, and upstanders and defenders in bullying;
  - moral and civil courage;
  - guardianship and routine activities, place managers, and collective efficacy and informal social control;
  - robots and AI agents as targets or sources of harm, and blame of robots and AI;
  - AI-enabled crime and deepfakes.
- The works most often cited by those papers.
- Named classics, fetched by DOI.
- The papers in Ranran's Zotero collections § Bystandership, its subcollections, and AI crime.

**Filtering.**
- The relevance rules in `extract.py` removed off-topic hits, and further off-topic papers were removed by hand (`excluded.txt`).
- Classics before 2018 needed at least 25 citations (10 for AI and robot papers).

**Corrections, 15 Dec 2026.**
- Author particles were restored from Crossref (van Gelder, de Gelder, van der Ploeg).
- Years were set to the Crossref issue year.
- Eleven journal articles that OpenAlex had filed under CrimRxiv DOIs got their journal DOIs.
- Seven preprint, proceedings or repository copies were merged into their published versions.
- Themes of the key papers were checked by hand.

**Result.** 2,495 papers, 101 of them key.
