# Static DB verification protocol (v36)

Goal: no unchecked fact in a card the reader will memorise. Builder and verifier are different agents. The verifier never sees the builder's reasoning and never edits cards.

## Stages
1. **Pre-check (script, no AI).** `verify_static.py precheck <MT...>`: missing official link on core/data/judgment/committee cards, secondary-only links, absolute words, 2024+ dates, years and provisions to check, PYQ IDs missing from the corpus or sharing no keyword with the topic (mis-tag).
2. **Batch.** `verify_static.py batch <out.json> <MT...> --canaries <donor MTs> --per 3 --key <key.json>`. Canaries are donor cards from other topics with one planted error (year, article number, count, body swapped); ids `CX-nn`. The key file is kept apart from the batch. The verifier is not told which cards are canaries.
3. **Verifier agent** (fresh context, protocol below). Writes one JSON line per card to `data/static_db/verification/<batch>.jsonl`.
4. **Second vote.** Every `CONTRADICTED` or `OUTDATED` card goes to a second fresh verifier. Both must agree, otherwise the card is `DISPUTED` and a human decides.
5. **Score.** `verify_static.py score <verdicts> <key>`. Canary catch rate must be at least 95% before the verifier is used on real batches; otherwise fix this protocol and rerun.
6. **Apply.** `verify_static.py apply <verdicts> [--second ...]` sets `verified` (`official | analysis | unverified | contradicted | outdated | disputed`), `verified_on` and `vsource` on each card. `SUPPORTED` without an official URL is stored as `unverified`. Card text is never changed by `apply`; contradicted cards go to `verification/fix_queue.jsonl`.
7. **Fix.** A separate fixer step corrects cards from the verifier's evidence, then the fixed cards are verified again.

## Verifier protocol (give this to the agent verbatim)
You are an independent fact-checker for UPSC study cards. You do not know who wrote them. Do not read any file in the repo other than the batch file you are given. For each card:
1. Split the text into atomic claims (article or section number, year, figure, name of body, holding of a judgment, committee recommendation, scheme feature, attribution). Cards with `kind: analysis` are opinion or argument: check only facts inside them.
2. Find each claim in a **primary** source: Constitution (legislative.gov.in), India Code, sci.gov.in judgments, PRS, PIB, MEA, RBI, ECI, UN/WTO/IMF pages. A secondary source (news, coaching sites, SCObserver) is not enough; use it only to find the primary one. Search the web and open the page; do not answer from memory.
3. Verdict per claim: `SUPPORTED`, `CONTRADICTED` (give the correct fact), `OUTDATED` (true earlier, changed since; give the current fact and date), `UNVERIFIABLE` (no primary source found).
4. Card verdict: `CONTRADICTED` or `OUTDATED` if any claim is; else `UNVERIFIABLE` if any claim is; else `SUPPORTED`; `ANALYSIS_OK` for analysis cards whose embedded facts all pass.
5. Every verdict needs a URL and a locator (page, section or paragraph). Evidence excerpts: under 15 words, your own paraphrase otherwise. No URL, no verdict above `UNVERIFIABLE`.
6. Be strict: a wrong year, article number, count or body is `CONTRADICTED` even if the rest is right. Do not soften.

Output, one JSON object per line, one line per card, same order as the batch:
`{"cid": "...", "claims": [{"claim": "...", "verdict": "SUPPORTED|CONTRADICTED|OUTDATED|UNVERIFIABLE", "url": "...", "locator": "...", "evidence": "...", "correct_fact": "..."}], "card_verdict": "...", "official_urls": ["..."]}`

## Order of work for GS2
Highest risk first: cards with 2024+ dates, judgment, committee, data, then core. Analysis cards last.
