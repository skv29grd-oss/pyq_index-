# ca-pyq-daily-match — changelog

Archived copies of every earlier version are in `skill/versions/v<N>_<YYYY-MM-DD>/` (date = day archived).

## v41 — 2026-12-14
- Drop criteria rewritten (P-0a). Syllabus gate (D1); 0-5 score (syllabus line, genuine PYQ hit on the exact fact or parent theme, static anchor, Mains angle, Prelims hook), keep at 3 or more; the only valid codes are D1 no syllabus line, D2 same-day duplicate, D3 no policy angle, D4 cap (only when the cap is reached), D5 event unverifiable, D6 score 2 or less. Always-keep categories exempt from D3 only; single-entity regulator penalties and probes are not systemic. Why: on the 8-14 Dec run, 7 of 20 drops were invalid (cap used with 4-7 rows per day, items with a PYQ hit or syllabus hook dropped as low value) and the q.py result was claimed but not run for every drop.
- Every drop is logged in `dropped_YYYY-MM-DD.json` with the pasted q.py result; verify requires and checks it from 15 Dec 2026. Fewer than 8 newspaper rows on a date must list the Tier A headlines not made rows. Second pass before the build rescues wrongly dropped items.
- P-4 classification: hand-check q.py hits (keyword hits are often spurious), include a parent-theme pattern; Emerging must pass four tests (syllabus line, static anchor, policy weight, question-able) with coverage in several sources as tie-break.
- P-0b sourcing ladder: primary publishers, then recall-bank parent-theme facts, then at most 3 secondary bullets. A row that still falls short and scores 3 or more may be kept with `thin_source` (2-3 verified bullets per column, at most 2 rows a day, never filled from memory). A missing static source is never a drop reason.
- `verify.py`: accepts `thin_source`, checks the drop log, warns on a thin day, and its tab-name and tab-colour check now expects the Subtopic Cards tab (it failed on every v38+ workbook).
- P-2 (a continuation of an earlier day is a new row) is unchanged, but D2 now says it must add a new figure, ruling, decision or text.

## v40 — 2026-12-07
- Verifier Tier 1 list adds sebi.gov.in, irdai.gov.in, pfrda.org.in, ibbi.gov.in and mohua.gov.in. VERIFY_STATIC.md adds the measured cost from the December 2026 run (about 9k tokens per card in grouped batches of 18 to 26), the rule to check the latest releases for 2025+ cards, and the rules for corrected cards (second fresh verifier with source hints; unverifiable sentences deleted; a subset of SUPPORTED claims keeps verified). Data: 208 December cards rewritten and checked (data/static_db/verification/dec2026/). User request, 7 Dec 2026.

## v39 — 2026-12-07
- Static DB verification uses a source allowlist (`verify_static.py`, `VERIFY_STATIC.md`): verifier searches only Tier 1 (official and primary: India Code, legislative.gov.in, sansad.in, PIB, ministries, RBI, MoSPI, ECI, CAG, sci.gov.in, UPSC, PRS, UN bodies) and Tier 2 (Drishti, Next IAS, Vajiram and Ravi, The Hindu, Indian Express). A fact card is marked verified only on a Tier 1 source; Tier 2 can pass analysis cards and helps find the primary page. `batch --group` puts cards that share a source next to each other so the source is opened once; `domains` prints the lists for WebSearch `allowed_domains`. User request, 7 Dec 2026, to cut verification tokens.

## v38 — 2026-12-07
- New workbook tab "Subtopic Cards" (`ca_pyq_build.py`, after Topic Register): one card per logged subtopic with the Static DB cards in slot order (Core, Lens, Judgment, Committee/report, Data, Example, Prelims trap; GS2/GS3 also Significance, Issues, Counterpoint, Way forward, Quote, Cross-link) and the Syllabus base block. New `skill/subtopic_map.py` + `data/subtopic_map.json` (346 subtopics reviewed: 292 mapped to micro-topics, 54 no match). Cards are read from the Static DB at build time (no copy); verification marks ✓ / ? / ⚠; micro-topic ids replaced by readable names. How to Use lists the tab. §10 step 5 added. User request, 7 Dec 2026.

## v37 — 2026-12-07
- Static DB frozen as a reference (no bulk build, no verification sweep, no daily/weekly static maintenance). Daily run writes the Syllabus base only for subtopics that appear in the day's rows (§9), reusing verified Static DB cards when a matching micro-topic exists. §10 rewritten; STATIC_DB.md bannered. Reason: token cost of building and verifying the whole bank. User request, 7 Dec 2026.

## v36 — 2026-12-07
- Static DB verification: new `skill/verify_static.py` (precheck, batch with planted-error canaries, score, apply, vreport) and `skill/VERIFY_STATIC.md` (pre-check, fresh verifier agents that never see the builder's reasoning, second vote on contradictions, 95% canary catch rate before real use, separate fixer). Cards gain `verified` (official | analysis | unverified | contradicted | outdated | disputed), `verified_on`, `vsource`; card text is never changed by `apply`. User request, 7 Dec 2026 (GS2 first, pilot on POL-116, IR-064, SJ-026).

## v35 — 2026-12-07
- Static DB: removed the 35-word cap on card text. `static_db.py check` now only requires non-empty text; STATIC_DB.md card format says length follows the content (complete sentences, one idea per card, no trimming of meaning or context). Own words, a source on every card and the official-link rule are unchanged. Existing cards are not rewritten. User request, 7 Dec 2026.

## v34 — 2026-12-04
- New P-0a: every shortlisted candidate gets a q.py PYQ screen before selection. Drop reasons are only the cap or low exam value (no PYQ hit and no core syllabus hook); a missing source link is never a reason, the item is sourced under §8 and added to the recall bank. O-5 reply lists each dropped item with its reason and q.py result. §8 cross-references P-0a. User request, 4 Dec 2026, after the v33 December rerun dropped seven PYQ-linked items for want of links.

## v33 — 2026-12-04
- Newspaper reading is tiered (new P-1a): Tier A (editorial/op-ed, Text & Context and explainers, national news, World, Science, business "In brief") read in full; Tier B (front page, State pages, rest of business, supplements) by headline + first paragraph; Tier C (sports except Prelims-able, city crime, entertainment, obituaries, classifieds, puzzles, ads) skipped. Unclear pages default to Tier A. I-1, P-1, run checklist and O-5 reply updated (reply names the Tier A sections read). User request, 4 Dec 2026.

## v32 — 2026-12-03
- Static DB: GS2 and GS3 micro-topics now need Prelims + Mains cards (Mains slots allowed for GS2/GS3 only); other papers keep Phase 1. New Drive material for Environment, S&T, IR, Internal Security and DM added to the file ledger. User request, 3 Dec 2026.

## v31 — 2026-12-03
- Static DB split into Phase 1 (Prelims slots, now) and Phase 2 (Mains slots, after Prelims 2027). Mains material is recorded only as `mains_marks` pointers (slot + note page, no text); check rejects Mains cards in Phase 1; report counts pointers; `gaps --mains-marks` lists them. User request, 3 Dec 2026.

## v30 — 2026-12-03
- Static DB: `skill/STATIC_DB.md` (definition of 100%, card format, pipeline, 18-day build schedule, daily/weekly/monthly maintenance), `skill/static_db.py` (check, report, gaps), empty `data/static_db/` (topic map, cards, file ledger, conflicts log). Daily run gains §10. User request, 3 Dec 2026.

## v29 — 2026-12-03
- Syllabus base sources: the user's Drive subject notes come first (drive.google.com links accepted by syllabus_base.py, each with a "note" field: file title and page, rendered as [Notes: …]); official links fill gaps. User request, 3 Dec 2026.

## v28 — 2026-12-02
- New `skill/syllabus_base.py` + `data/syllabus_base.json`: static, exam-ready block per subtopic (static core, exact terms, exam ammunition, cross-links, Prelims trap). Builder fills the Topic Register's last column from it (header renamed); verify validates every entry. New §9. User request, 2 Dec 2026.

## v27 — 2026-12-02
- verify.py ALLOW adds primary international publishers (weforum.org, nasa.gov, unoosa.org, ilo.org, iea.org, irena.org, wipo.int, iaea.org, europa.eu, gov.uk and others).
- Secondary fallback: up to 3 bullets per row may link to drishtiias.com, nextias.com, thehindu.com, indianexpress.com or visionias.in, so important news-only items are kept (new §8). User request, 2 Dec 2026.

## v26 — 2026-12-02
- Sept–Oct 2026 rework: 1 Sep–31 Oct 2026 rows rebuilt in the v24 format, 10 items/day incl. Drishti/Next IAS monthly current affairs (new §7 in SKILL.md, with the selection score).
- verify.py: `REWORK` window (2026-09-01 to 2026-10-31) — those dates get the v8/v10/v19 checks and the v24 recall check; builder leaves column 13 blank for them.

## v25 — 2026-11-24
- verify.py ALLOW adds `rbi.org.in`, `sansad.in`, `imo.org`. SKILL.md already listed rbi.org.in as a source, but verify rejected it, forcing dropped or re-sourced items (17–24 Nov 2026).

## v24 — 2026-11-11
- Topic column = news hook + "Why it matters:" (≤60 words). Prelims Recall = 4-6 static facts; Mains Recall = 4-6 reusable points; both from authentic web sources with a primary-source link in every bullet (domain allowlist in verify.py).
- New `skill/recall_bank.py` + `data/recall_bank.json`: verified facts reused per Subtopic.
- V&R pool, `vr_facts` and column 13 retired for rows from 11 Nov 2026 (column kept blank; CSV stays 13 columns). V&R daily news still merged as a news source.
- verify.py: v24 branch for dates ≥ 2026-11-11; builder returns blank column 13. Earlier rows untouched.

## v23 — 2026-11-06
- V&R block (column 13) now always carries a link: the pool page URL(s) after the facts, or, when the pool has nothing on the subtopic, a web search link restricted to vajiramandravi.com for the subtopic words. The link is a clickable hyperlink in Revision Cards and Master Log column M; verify.py requires a V&R link on every newspaper row from 4 Nov 2026.
- Rows of 4-6 Nov 2026 re-rendered with links (only column 13 changed).

## v22 — 2026-11-06
- New Topic Register tab: one row per Syllabus Tag across all months (rows from 31 Oct 2026), with every CA date and headline, all PYQ years and papers, latest Prelims/Mains recall and V&R syllabus base; the builder reads all `data/CA-PYQ Data *.csv`. Repeat coverage (e.g. GRAP 31 Oct, 1 Nov, 3 Nov) now sits in one row.
- Priority score = (distinct PYQ years + 1) x distinct CA dates (+1 so never-asked Emerging themes are not zero); new High-Probability (7 days) tab: top 15 subtopics with CA in the last 7 days. Workbook now has seven tabs.
- Emerging reserve in P-0: 3-4 of the 20 daily slots go to genuine Emerging candidates first; verify requires at least 3 Emerging rows from 4 Nov 2026, or an `emerging_short` reason.

## v21 — 2026-11-06
- V&R block (column 13) is fixed syllabus theory of the row's topic and subtopic only, never news details; P-7 step 2 and §6 rewritten, SIR example changed to Article 324(1), voter qualification and CEO/DEO/ERO roles.
- `vr_pool.py add` rejects dated daily pages and news wording in facts, flags years from 2025; new `remove` retires a page (IDs never reused, URL not re-added).
- Pool: 3 news pages retired (V0002 SIR phases, V0003 SC SIR ruling, V0004 SSR vs SIR); theory pages on Article 324 (V0006) and ECI structure (V0007) added.

## v20 — 2026-11-06
- V&R content pool `data/vr_pool.json`: V&R syllabus/explainer pages filed under each `syllabus.md` line, each as 4-12 facts in Claude's own words with title and URL (V&R text itself is not stored). New `skill/vr_pool.py` (`status`, `add`, `find`, `show`). One-time, resumable build in new §6 (target 8 pages per line); seeded with 5 pages on the RPA line.
- Rows from 4 Nov 2026: newspaper rows pick 2-4 enriching facts by ID (`vr_facts`, e.g. `V0002.5`) instead of `vr_topic`; builder renders column 13 from the pool. A V&R page is searched during a daily run only when the pool has nothing relevant, and is then added to the pool.
- `verify.py`: `vr_facts` exist in the pool, 2-4 (or `[]`), from a page on the row's syllabus line or sharing a subtopic keyword, not repeating the row's recall, identical for the same tag on one date.
- v19 cache (`vr_cache.py`, `data/vr_topics.json`) kept only for reruns of 31 Oct-3 Nov 2026.

## v19 — 2026-11-06
- PYQ IDs instead of question text (rows from 4 Nov 2026): rows carry `pyq_ids`; the builder sorts them, derives PYQ Years and Paper(s), stores the IDs in the CSV and shows the full corpus text in Revision Cards and Master Log (v10 full-text rule kept in the workbook). Cuts the largest CSV column and the text Claude writes per row; corpus corrections now reach logged rows automatically.
- New PYQ Bank tab (4th; tab `8497B0`): every matched PYQ once with ID, paper, year, full text, number of CA items and dates, most-matched first. Workbook now has five tabs.
- `q.py` searches `pyq_bank.json` and prints the PYQ ID first. IDs are the corpus `id` column; old-index Prelims 2011-2012 records get `P<year>-<section>-Q<n>`.
- Permanent V&R syllabus-base cache `data/vr_topics.json` keyed by Subtopic (seeded with the 50 Subtopics logged 31 Oct-3 Nov 2026), with `skill/vr_cache.py fill` / `add` (`--replace` only when the user asks or a fact is superseded). Not-found Subtopics are cached too. Replaces the within-month reuse rule.
- `verify.py`: v19 checks on `pyq_ids`, IDs in the CSV, Master Log text = bank text, PYQ Bank tab, five tabs; every syllabus block (from 31 Oct 2026) must equal its cache entry.
- Rows before 4 Nov 2026 unchanged: their day CSVs rebuild byte-identical.

## v18 — 2026-11-06
- PYQ coverage fixed: Mains 2013-2014 moved to `pyq_db/` on 6 Nov 2026, but SKILL.md still listed them as old-index years with an expected old-index count of 179 (loader now prints 0). Year ranges and expected `load_pyq.py` output now live only in the repo `README.md`; SKILL.md points there and stops the run if counts differ.
- Corpus changes are no longer skill versions: they update `README.md` and the new `CORPUS_CHANGELOG.md` (history v11-v17 reconstructed there) without archiving the skill or bumping `VERSION`.
- I-6 corrected: the data CSV has 13 columns (was "12").
- New P-8a: GS Area = the Syllabus Tag's Paper + Subject (`Essay` for Essay), no free text or abbreviations; `verify.py` enforces it from 31 Oct 2026. Tagged rows of 31 Oct-2 Nov 2026 relabelled in the data CSVs (8 rows: `GS2 IR` and `GS3 S&T` to full names). Rows before 31 Oct 2026 keep their free-text GS Area.

## v17 — 2026-11-03
- PYQ corpus: Mains GS4 2015 added from the official paper (2015 now complete); GS4 2015 removed from old index; coverage lines and expected counts updated (old index Mains 2013-2014: 179).

## v16 — 2026-11-03
- PYQ corpus: Prelims 2013, 2014, 2015 and Mains 2015 GS1-GS3 + Essay added to `pyq_db/` from official papers; removed from old indexes. Mains GS4 2015 stays in the old index (not supplied). Coverage lines and expected counts updated (old index 193).

## v15 — 2026-11-03
- PYQ corpus: 2016 (Prelims, Mains GS1-GS4, Essay) added to `pyq_db/` from official scans; 2016 removed from old indexes; coverage lines and expected counts updated (old index 2013-2015: 253; GS4 2016 has 18 rows).

## v14 — 2026-11-03
- PYQ corpus: 2017 (Prelims, Mains GS1-GS4, Essay) added to `pyq_db/` from official scans; 2017 removed from old indexes; coverage lines and expected counts updated (old index 2013-2016: 326).

## v13 — 2026-11-03
- PYQ corpus: Mains GS1 2018 added from the official scan, so 2018 is complete in `pyq_db/`; coverage lines and expected count updated (old index 2013-2017: 405).

## v12 — 2026-11-03
- PYQ corpus: 2018 Prelims, Mains GS2-GS4 and Essay added to `pyq_db/` from official scans; Mains GS1 2018 not yet supplied (stays in old index). `load_pyq.py` moves years per paper; coverage lines and expected counts updated (old index 425).

## v11 — 2026-11-03
- PYQ corpus: 2019 added to `pyq_db/` from official scans (Prelims + Mains GS1-GS4 + Essay); 2019 removed from old indexes. Coverage lines and `load_pyq.py` expected counts updated (full papers 2019-2026; old index 2013-2018: 477).

## v10 — 2026-11-02
- PYQ excerpts are quoted in full (no 210-character truncation, no eight-question `+N more` cap), as the user found incomplete question texts.
- Master Log: one sheet sub-row per matched PYQ (year, paper, full question) under each item; long item cells merged across sub-rows; Date, GS Area, Syllabus Tag, Match repeated (greyed) for filtering. Revision Cards: one line per PYQ.
- GitHub CSV schema unchanged (one row per item). verify.py checks PYQ line format, no truncation/cap and sub-row count from 1 Nov 2026.
- 1-2 Nov 2026 rows rerun under v10.

## v9 — 2026-10-30
- V&R daily news facts are now merged into each row's topic and Prelims/Mains recall, like Next IAS and Drishti (V&R named in Source); the `vr` field is dropped from 31 Oct 2026.
- Column 13 `V&R Recall` holds only the [Syllabus base] block (newspaper rows; blank for web-only rows).
- verify.py rejects a `vr` field on rows from 31 Oct 2026. Rows of 29-30 Oct keep their old V&R text.

## v8 — 2026-10-30
- Selection cap: at most 15 newspaper items + 5 web-only items (Drishti, Next IAS, V&R combined) per date, ranked by match class, PYQ years, Prelims+Mains value and syllabus spread.
- New column 3 `Syllabus Tag` (Paper › Subject › Topic › Subtopic), topics fixed by new `skill/syllabus.md`; Master Log now 13 columns, freeze E2, autofilter A:M.
- V&R column now has two blocks: [CA] (daily V&R facts) and, for newspaper items only, [Syllabus base] from V&R's page on the exact syllabus subtopic; identical for items sharing a tag.
- Builder reads CSVs by header name (11/12/13 columns); verify.py enforces the v8 rules from 31 Oct 2026.
- Data CSV migrated to 13 columns (Syllabus Tag blank for rows before 31 Oct 2026).

## v7 — 2026-10-30
- Skill moved to GitHub (`skill/`); the Claude-settings skill is now a short pointer to this folder.
- Versioning rule: before any change, archive all current skill files to `skill/versions/v<N>_<date>/`, then bump `VERSION` and log here.
- Vajiram & Ravi added as a daily source (Prelims + Mains pages); V&R-only items can become rows.
- New 12th column `V&R Recall (Vajiram & Ravi)` and a V&R recall card line; widths/autofilter extended to L.
- Data store is the GitHub monthly CSV `data/CA-PYQ Data YYYY-MM.csv` (Drive CSV store retired); rows pushed with git.
- Mandatory gap check: all missing dates up to today run oldest first; web items go under their own date.
- Build, verify and search scripts are files in the repo instead of text to copy.

## v6 — archived 2026-10-30
- Drive-era skill: 11-column schema, Drive CSV store, Hindu + Next IAS + Drishti. See `versions/v6_2026-10-30/`.
