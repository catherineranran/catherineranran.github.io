# Future of Crime literature map: AI as instrument and as agent

Live at <https://ranranli.net/FutureCrime-overview/> (the path has a capital F and C; GitHub Pages paths are case-sensitive). The page uses the same design and data pipeline as the [futureU map](../futureU-overview/) and the other literature maps on this site. It maps research on how crime changes as AI moves from an instrument that human offenders use to an agent that may cause harm itself:

- **AI-enabled and emerging crime**: AI-enabled crime and foreseeable threats, misuse of large language models (phishing, fraud, jailbreaks, malware), deepfakes and synthetic media, and cybercrime and technology-driven crime opportunities;
- **machines as agents of harm, in law and philosophy**: criminal liability and legal personhood of AI and robots, responsibility gaps and machine ethics, self-driving cars, and AI agents, machine behaviour and AI risk ("hard AI crime");
- **how people judge harm done by machines**: blame, punishment and intent attributed to robots and AI agents, moral norms and dilemmas (trolley problems, the Moral Machine), and mind perception and anthropomorphism.

Three bridge themes, the methods for studying crime before it arises, connect the strands: futures and foresight methods (horizon scanning, Delphi studies, the science fiction science method), simulation (agent-based models of crime and large language model agents), and virtual reality and scenario methods in criminology, including the MAXLab VR work.

The page is built from one file, `papers.json`. To update the page, update that file and push it to `main`. GitHub Pages publishes it within a few minutes.

| File | What it is |
|---|---|
| `index.html`, `style.css`, `app.js` | The page. Loads D3 v7 from jsDelivr; there is no build step. |
| `papers.json` | Every piece of data the page shows. |
| `extract.py` | Relevance rules, theme rules and theme descriptions for this topic; author names, citation year and field extraction (type, method, sample, findings) copied from the futureU map. |
| `gather.py` | First build, step 1: the seed DOIs, the named works, the OpenAlex searches and the most-cited references, cached in a scratch directory. `update.py` reuses its `QUERIES`. |
| `build_initial.py` | First build, step 2: rules, citation thresholds, hand-checked themes and key papers, Crossref checks and corrections; writes `papers.json`. |
| `update.py` | Weekly OpenAlex search. Writes `candidates.json` and `candidates.md` for review and never touches `papers.json`. |
| `build.py` | Merges reviewed candidates into `papers.json`. |
| `excluded.txt` | OpenAlex IDs that were reviewed and rejected. All scripts skip them. |
| `update_state.json` | Date of the last `update.py` run. Created by the first weekly run. |

All scripts use only the Python standard library. Run them from the repository root, for example `python3 FutureCrime-overview/update.py`. No script sends a name or e-mail address to any API.

The seed is Ranran's Zotero collections "§ future of crime" and "AI crime" (25 distinct papers), read once through the local Zotero API and listed by DOI in `SEED_DOIS` in `gather.py`. Nothing was written to Zotero. Papers carry no Zotero keys, so the page shows no "Open in Zotero" links; `build.py --zotero` (a read-only lookup) works as in the futureU map.

---

**Page rules (Ranran, 18 Dec 2026).** The page has no section describing the map itself and no line giving the date the data was last refreshed. Nothing on it (page text, Bridges note, nav links, text rendered by `app.js`, `papers.json` meta) may link to, cite or mention the bystander literature map. Nothing on it may mention or link to Ranran's generative-AI immersion project either: not to its website, not to the research landscape pages there, not to its journal atlas. Weekly updates must keep it that way; papers that study bystanders are fine.

Ranran has not asked for weekly updates of this map, so it is not part of any automation or workflow. The procedure below is for when she does.

## Weekly procedure

Start on a fresh checkout of `main`. Touch nothing outside `FutureCrime-overview/`.

```sh
git checkout main && git pull --rebase
python3 FutureCrime-overview/update.py
```

1. **Search.** `update.py` reruns the 19 searches of the first build (`QUERIES` in `gather.py`) and keeps works whose OpenAlex `publication_date` is on or after the last run minus 30 days (OpenAlex indexes late). Before the first weekly run the start is 19 Nov 2026 (the first build, 19 Dec 2026, minus 30 days). `--since YYYY-MM-DD` sets the start by hand. Without an API key OpenAlex allows $0.10 a day per IP address, shared with everything else on the network; one run costs about $0.02. If OpenAlex answers "Insufficient budget", stop and report it; do not loop. Never add a personal e-mail address to a request.
2. **Review** each pending candidate in `candidates.json` (read `candidates.md`).
   - **Accept** papers on: offenders' use of AI and other new technology (AI-enabled crime, deepfakes used for fraud, abuse or disinformation, LLM-generated phishing, scams and malware, automated cybercrime); horizon scanning of future crime; criminal liability, legal personhood and responsibility for harm caused by AI systems, robots and self-driving cars; responsibility gaps, machine ethics, AI deception, collusion and other harmful machine behaviour; how people blame, punish or attribute intent and mind to machines; moral dilemmas for machines; and foresight, simulation, LLM-agent and VR methods for studying crime.
   - **Reject** AI used *against* crime (predictive policing, fraud or malware detection, risk assessment, crime-scene reconstruction, police training), purely technical deepfake detection, face-swapping and jailbreak-defence papers unless they are very highly cited, AV engineering and traffic safety, medical and civil liability without a criminal-law angle, trust and acceptance of technology, marketing and service robots, and duplicates (another version of a listed paper).
   - **Fields.** Check `findings`, `method` and `sample` against the abstract. If one is wrong, replace it with `"n/a"`. Never write a finding the abstract does not contain.
   - **Theme.** The keyword rule (`extract.raw_class`) can misfile papers; check it. Theme ids and strands are in `THEMES` in `extract.py`; descriptions are in `THEME_DESC`.
   - **Key.** Set `key: true` rarely: a major review, a field-defining paper, or a new MAXLab study that fits the map. When in doubt, leave `false` and name the paper in the report.
3. **Merge.** `python3 FutureCrime-overview/build.py`. Accepted papers get `added` = today and `meta.updated` = today; rejected IDs go to `excluded.txt`; pending ones stay.
4. **Check locally**: `python3 -m http.server 8765` from the repository root, open <http://127.0.0.1:8765/FutureCrime-overview/>, check the console, "New this week", the map, timeline, table and one detail panel.
5. **Commit and push** only `FutureCrime-overview/` files: `git add FutureCrime-overview/ && git commit -m "Future of Crime overview: weekly update <YYYY-MM-DD> (<n> new papers)" && git pull --rebase && git push origin main`. Never commit `__pycache__/`. If nothing was accepted, still commit `update_state.json` and the candidate files.
6. **Check the live page** after the deploy.

**How "New this week" is filled.** The page compares `meta.updated` with `meta.baseline` (19 Dec 2026, the first build). If they differ, it lists the papers whose `added` equals `meta.updated`, newest publication date first. If they are equal, it shows the 12 most recently published papers in the map. A week without accepted papers leaves `meta.updated` unchanged, so the section keeps showing the previous batch.

---

## What a paper record holds

The same fields as in the futureU map: `id` (OpenAlex work ID), `doi`, `url`, `preprint_doi` (when OpenAlex filed a journal article under a CrimRxiv or other preprint DOI), `title`, `year` (Crossref issue year), `date`, `authors`, `authors_full`, `author_sort`, `journal` (preprints are labelled, for example "arXiv (preprint)"), `discipline`, `type`, `method`, `sample`, `findings` (verbatim from the abstract or `"n/a"`), `findings_source`, `summary`, `theme`, `strand` (`tool`, `agent`, `judge` or `bridge`), `era`, `cites`, `key`, `zotero`, `in_zotero_before`, `refs`, `merged`, `added`.

## How the first build was made (19 Dec 2026)

```sh
python3 FutureCrime-overview/gather.py --cache /tmp/futurecrime-cache
python3 FutureCrime-overview/build_initial.py --cache /tmp/futurecrime-cache
```

- **Seed.** The 25 papers in Ranran's two Zotero collections, fetched from OpenAlex by DOI (all 25 found).
- **Searches.** The 19 OpenAlex searches in `gather.py`, sorted by citations, plus a pass restricted to 2018 and later for the broad topics. They cover criminology and crime science, law, the ethics and philosophy of AI, psychology and human–robot interaction, and computer security. All searches ran; the OpenAlex daily budget was not exhausted (about $0.05 of $0.10 used).
- **References.** The works cited at least four times by the seed and the search hits (references of the seed count three times), up to 500 works, fetched by ID.
- **Named works.** Classics and MAXLab papers missing from the searches, fetched by DOI after a Crossref check (`NAMED_DOIS` in `gather.py`): Gray, Gray & Wegner 2007; Grabosky 2001; Shank & DeSanti 2018; Malle et al. 2016; Stuart & Kneer 2021; Köbis, Bonnefon & Rahwan 2021; Köbis et al. 2025; and the MAXLab VR papers (van Gelder et al. 2014, 2017, 2019, 2026; van Gelder 2023; van Sintemaartensdijk et al. 2021, 2024; Sergiou et al. 2024; Cornet & van Gelder 2020; McClanahan, Wozniak & van Gelder 2025).
- **Filtering.** The rules in `extract.py`, per-theme citation thresholds (`MIN_CITES`, `DF_TECH`, `LLM_TECH` and `CIVIL` in `build_initial.py`) and the hand exclusions in `excluded.txt` (every record was read once by hand).
- **Crossref.** Every DOI was looked up for author particles, the issue year and journal versions of preprints (relation links, then an exact title match). `DOI_FIX` and `OVERRIDE` in `build_initial.py` hold the hand corrections (journal DOIs for four records filed under preprint or reprint DOIs; Gless spelled as printed; venues of two Hallevy works and one book chapter).
- **Key papers.** 76, listed in `KEY` in `build_initial.py`, each checked against Crossref (or, for preprints and works without a Crossref DOI, OpenAlex and the publisher page) for title, first author, year and venue.

**Result.** 676 papers, 76 of them key.
