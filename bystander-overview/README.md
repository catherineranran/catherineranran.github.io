# Bystander & guardianship literature map

Served at <https://ranranli.net/bystander-overview/>. A standalone page (same look as the journal atlases) that maps research on

- **bystander intervention** (social psychology),
- **guardianship** (criminology), and
- **the future of crime** (AI-enabled crime, blame for harm by AI and robots),

with bridge themes (personality, immersive/VR methods, bystander responses to embodied AI agents).

| File | What it is |
|---|---|
| `index.html`, `style.css`, `app.js` | The page. D3 v7 from jsDelivr; no build step. |
| `papers.json` | All data the page shows. Updating the page = updating this file. |
| `extract.py` | Relevance rules, theme rules and the field extraction (type, method, sample, findings) from OpenAlex records. |
| `update.py` | Weekly OpenAlex search; writes `candidates.json` / `candidates.md` for review. |
| `build.py` | Merges reviewed candidates into `papers.json`; optional Zotero key lookup and RIS export. |
| `excluded.txt` | OpenAlex IDs reviewed and judged off-topic; both scripts skip them. |

All scripts use the Python standard library only.

## What a paper record holds

`id` (OpenAlex work ID, or `Z<zotero key>` for items that exist only in Zotero), `doi`, `url`, `title`, `year`, `date`, `authors` / `authors_full`, `journal`, `discipline`, `type` (empirical, theoretical, review, meta-analysis), `method`, `sample`, `findings`, `summary`, `theme`, `strand` (psy, crim, foc, bridge), `era` (classic before 2018, recent 2018–2026), `cites` (OpenAlex), `key`, `zotero` (item key), `refs` (OpenAlex IDs of cited papers that are also in the map), `added`.

`method`, `sample` and `findings` are extracted by rule from the abstract; `findings` are verbatim abstract sentences. A field the abstract does not state is `"n/a"`; nothing is guessed. One book without an abstract (Latané & Darley 1970) has a hand-written finding, marked `findings_source: "curated"`.

**Key literature** (`key: true`, about 100 papers) is the curated core: 78 bystander and guardianship papers and 23 future-of-crime papers. The page opens on this set. In Zotero these papers are in `§ Bystandership / Key literature` and `Criminology and beyond / § future of crime`. The other papers are on the website only.

## Weekly update

1. **Search.** `python3 bystander-overview/update.py`. It reruns the original OpenAlex queries for works published since the last run (minus 30 days), removes everything already in `papers.json`, `excluded.txt` or `candidates.json`, applies the relevance rules, and writes `candidates.md` (for reading) and `candidates.json` (for decisions). Without an API key OpenAlex gives a small daily budget; a run needs about 15 requests. A free key (`OPENALEX_API_KEY=... python3 update.py`) avoids waiting.
2. **Review.** In `candidates.json`, set each candidate's `status` to `accept` or `reject`. Fix `theme` if the rule chose badly (theme IDs are in `extract.py`, `THEMES`). Set `key: true` only for papers that belong in the key literature. Check `findings`, `method` and `sample` against the abstract; replace with `"n/a"` anything that is wrong rather than guessing.
3. **Merge.** `python3 bystander-overview/build.py --zotero --ris /tmp/new-key.ris`. Accepted papers are added with today's date (they appear under "New this week"), rejected IDs go to `excluded.txt`, Zotero keys are filled in for papers already in the library, and the new key papers are written as RIS.
4. **Zotero (key papers only).** Use the Zotero skill. Run `selected-target --json` first. Import `/tmp/new-key.ris` with the connector (`POST /connector/import?session=<id>`), then move the session into the right collection with `POST /connector/updateSession` `{"sessionID": "<id>", "target": "C<collection id>"}` (collection ids are in the `targets` list of `selected-target --json`; Key literature and § future of crime were created on 2026-12-15). Check where the items landed. For key papers that were already in the library, add them with Better BibTeX: get citation keys with `item.citationkey`, write an `.aux` file with one `\citation{key}` line each, and call `collection.scanAUX("//PostDoc: Psych x Crim/Criminology and beyond/§ Bystandership/Key literature", "/path/file.aux")`. Then run `build.py --zotero` again so the new items get their Zotero keys.
5. **Check and publish.** Serve the repo (`python3 -m http.server`), open `/bystander-overview/`, check the new papers, then commit on a branch and open a pull request.

## How the first build was made (15 Dec 2026)

OpenAlex searches (titles and abstracts) on bystander intervention, upstanders and defenders in bullying, moral and civil courage, guardianship and routine activities, place managers, collective efficacy and informal social control, robots and AI agents as targets or sources of harm, blame of robots and AI, and AI-enabled crime and deepfakes; plus the works most often cited by those papers; plus named classics fetched by DOI; plus the papers in Ranran's Zotero collections § Bystandership, its subcollections, and AI crime. Relevance rules in `extract.py` removed medical and biological uses of "bystander", legal guardianship of adults, and AI-as-a-policing-tool papers; then 238 further off-topic papers were removed by hand (`excluded.txt`). Classics before 2018 needed at least 25 citations (10 for AI and robot papers). Result: 2,502 papers.
