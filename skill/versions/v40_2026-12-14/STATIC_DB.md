> **FROZEN (v37, 7 Dec 2026).** The Static DB is kept as a reference only. The build schedule (section 4), daily and weekly maintenance (section 5) and the verification sweep are not run. Static content is written per subtopic as it appears in the daily CA run (SKILL.md section 10); its cards are shown in the workbook tab "Subtopic Cards" through `data/subtopic_map.json`. State at freeze: 344 of 944 micro-topics complete (GS2 Polity, IR, Social Justice, Governance 100%; Economy 30/88, Environment 15/85; the rest not started); 3 topics verified (POL-116, IR-064, SJ-026).

# Static DB — methodology to close every gap in the static portion (v30)

Goal: 100% of the static syllabus held as complete, sourced, exam-ready cards on GitHub (`data/static_db/`), so revision and the daily CA run both draw on one complete bank. **Phase 1 (now → Prelims, 23 May 2027): Prelims slots only.** **Phase 2 (after Prelims): Mains slots.** Phase 1 must not become Mains-heavy.

### v32: GS2 + GS3 now Prelims + Mains
- Micro-topics with paper GS2 or GS3 are complete only with every Prelims slot **and** every Mains slot (significance 1, issues 2, counterpoint 1, way forward 2, quote 1, cross-link 1). Mains cards use the same card format (own words, no word cap, source). `static_db.py check` allows Mains slots on GS2/GS3 only.
- GS1, Prelims-only subjects (Science, History, Current Events) and GS4/Essay keep the Phase 1 rule below.
- Gap material added by the user on 3 Dec 2026: PMF IAS Environment, PT365 Environment, PCN 1-5, Shivin Environment (handwritten), Vision PT365 IR 2026, Vision S&T (Apr–Nov 2025), S&T CA-6, GS-3 Internal Security merge, NDMA AiDRR guidelines. Environment and S&T topic maps are expanded from PMF IAS and PT365 chapter lists before cards are built.

### Mains marks (Phase 1 rule)
- Do not write Mains cards in Phase 1. When a note passage holds Mains material (significance, issues/challenges, counterpoint, way forward, quote, cross-paper link), record only a **pointer** on the micro-topic: `"mains_marks": [{"slot": "issues", "note": "<file title>, p.N", "url": "<drive link>"}]` — no text.
- `static_db.py check` rejects Mains-slot cards in Phase 1; `report` counts the pointers; `gaps <Subject> --mains-marks` lists them for Phase 2.
- Phase 2 slots (minimums): significance 1, issues 2, counterpoint 1, way forward 2, quote/thinker 1, cross-link 1; GS4 adds thinker, value and case-study angle. Phase 2 reads the pointers first, so no note is re-searched.

## 1. What "100%" means (measurable)
The denominator is a fixed **Topic Map**, not the 64 broad syllabus lines.
- `data/static_db/topic_map.json`: every syllabus line (`skill/syllabus.md`) split into **micro-topics** (e.g. Polity › "Speaker — election, powers, removal"). Built from the union of: (a) table of contents of every note file in Drive (Extra X › Mains prep notes 26), (b) standard book chapters (Laxmikanth, Mrunal pillars, Goh Cheng Leong / NCERT, Spectrum-style A&C list), (c) every PYQ topic 2013–2026 in the PYQ index, (d) every subtopic already in the CA log. Target size ≈ 900–1,200 micro-topics.
- A micro-topic is **complete** when its card set has all mandatory slots:

| Slot | Min | Notes |
|---|---|---|
| Core (definition / provision / concept) | 3 | Article, Act section, scheme design, process |
| Lens — who owns it | 1 | ministry/body, who frames rules, legislature-executive-judiciary angle |
| Judgment or Committee/Report | 1 | or `N/A` with reason (e.g. physical geography) |
| Data | 1 | stable figure with year |
| Example / case | 1 | |
| Prelims trap | 1 | the confusion examiners use |
| PYQ link | 1 | PYQ IDs from the index, or `none-asked` |

- **Coverage % = complete micro-topics ÷ all micro-topics**, reported per paper and subject by `skill/static_db.py report`. 100% = every micro-topic complete **and** every readable note file marked processed in the file ledger **and** every PYQ mapped to a micro-topic.

## 2. Card format (one JSON line per card)
`{"mt": "<micro-topic id>", "slot": "core|lens|judgment|committee|data|example|trap|pyq|wayforward|quote", "text": "<own words; as long as the content needs — no word cap; complete sentences, one idea per card, meaning and context never trimmed for length>", "src": [{"note": "<file title>, p.N", "url": "https://drive.google.com/file/d/<id>/view"}, {"url": "<official link>"}], "checked": "YYYY-MM-DD"}`
- Own words only: no copying paragraphs of paid notes; the repo holds facts + pointers, not the notes.
- Every Core/Data/Judgment card needs one official link (Constitution, Act, PIB, PRS, ministry, RBI, NCERT, UN) **in addition to** the note pointer, unless the fact is purely conceptual.

## 3. Pipeline per subject (repeatable)
1. **Ledger** (`data/static_db/file_ledger.json`): every Drive note file → subject, size, status `todo | text | scanned-needs-OCR | duplicate | over-size | done`.
2. **Extract**: read each `text` file once (Drive read), cache text in the workspace (never pushed), pull cards into micro-topics.
3. **OCR track**: scanned/handwritten and >60 MB files are split or OCR'd (download → `pdftoppm` + `tesseract`), then treated as text.
4. **Gap fill**: `static_db.py gaps <subject>` lists missing slots; fill from official sources first, then other notes. Never invent; if no source, mark slot `N/A` with reason.
5. **Verify**: independent verifier agents per `skill/VERIFY_STATIC.md` (v36); schema + link allowlist + slot completeness (`static_db.py check`); fact-check every Core/Data/Judgment card against its official link; cross-note contradictions go to `data/static_db/conflicts.md` (e.g. MCF Bodies on ECI search committee) with the resolved version.
6. **Publish**: commit cards, ledger, report; rebuild the per-paper revision workbook; the Topic Register's Syllabus base column is filled from the micro-topics a CA subtopic maps to.

## 4. Build schedule (one subject block per working session, Prelims-first)
| Day | Block | Main sources |
|---|---|---|
| D1 | Topic Map v1 for all papers; file ledger for all 171 files; OCR queue | note TOCs, book chapters, PYQ index |
| D2 | GS2 Polity I — Constitution framework, FRs, DPSP, FDs, amendments | Laxmikanth, MCF themes, Polity Mains 1–3, ECN |
| D3 | GS2 Polity II — Union & State executive/legislature, judiciary | same |
| D4 | GS2 Polity III — federalism, local govt, constitutional & statutory bodies, elections | MCF Themes 8–10, Final Lap |
| D5 | GS3 Economy I — money, banking, RBI, markets, inflation, GDP | Mrunal Pillar 1, 4D, Shivin |
| D6 | GS3 Economy II — budget, taxes, subsidies, BoP, external sector, international orgs | Mrunal Pillars 2–3 |
| D7 | GS3 Economy III — agriculture, industry, infrastructure, social sector | Mrunal Pillars 4–6, Agri notes |
| D8 | GS3 Environment & Ecology — concepts, biodiversity, PAs, species, conventions, pollution, climate | Env Mains 2026, Agri+DM+EVS |
| D9 | GS1 Geography I — physical (geomorphology, climatology, oceanography) | RG GeoGS 1–4, Goh Cheng Leong (OCR) |
| D10 | GS1 Geography II — Indian & economic geography, places, mapping | Geography revision notes, handouts |
| D11 | GS1 Modern History & Post-Independence | Modern History notes, Madhav AIR16 |
| D12 | GS1 Ancient–Medieval, Art & Culture | AMAC, A&C series (paintings, music, dance, religion, literature) |
| D13 | Science & Tech, Internal Security, DM | S&T notes, Internal Security 2026, DM notes (OCR) |
| D14 | GS2 Governance, Social Justice, IR, Society, World History | Governance notes, Society notes, IR Mains 2026, World History |
| D15 | Prelims-only sweep — species, places, schemes, indices, reports, bodies | PIB, PYQ index, CA log |
| D16 | GS4 Ethics + Essay quotes (Mains phase; can move after Prelims) | Ethics notes, Example Bank |
| D17 | OCR backlog + gap-fill round on every subject below 100% | `static_db.py gaps` |
| D18 | Verification sweep, conflicts log, 100% report | `static_db.py report` |

Each day: build cards → `check` → commit → coverage report. A day that ends below its block's 100% carries the remainder into D17.

## 5. Daily maintenance after the build (keeps it at 100%)
- **Every daily CA run** (existing skill): each CA item maps to a micro-topic. If the news changes a static fact (new Act, amendment, judgment, new data release, scheme redesign), update that card and stamp `checked`; if the item reveals a micro-topic not in the map, add it with all slots the same day.
- **Weekly (Sunday)**: `static_db.py report` → coverage by paper; re-check cards whose `checked` date is older than 6 months for data/scheme slots.
- **Monthly**: re-scan the Drive folder for new note files → ledger → extract.
