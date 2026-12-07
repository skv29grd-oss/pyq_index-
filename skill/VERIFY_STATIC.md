# Static DB verification protocol (v36, source allowlist v39)

Goal: no unchecked fact in a card the reader will memorise. Builder and verifier are different agents. The verifier never sees the builder's reasoning and never edits cards.

## Stages
1. **Pre-check (script, no AI).** `verify_static.py precheck <MT...>`: missing official link on core/data/judgment/committee cards, secondary-only links, absolute words, 2024+ dates, years and provisions to check, PYQ IDs missing from the corpus or sharing no keyword with the topic (mis-tag).
2. **Batch.** `verify_static.py batch <out.json> <MT...> --canaries <donor MTs> --per 3 --key <key.json>`. Canaries are donor cards from other topics with one planted error (year, article number, count, body swapped); ids `CX-nn`. The key file is kept apart from the batch. The verifier is not told which cards are canaries.
3. **Verifier agent** (fresh context, protocol below). Writes one JSON line per card to `data/static_db/verification/<batch>.jsonl`.
4. **Second vote.** Every `CONTRADICTED` or `OUTDATED` card goes to a second fresh verifier. Both must agree, otherwise the card is `DISPUTED` and a human decides.
5. **Score.** `verify_static.py score <verdicts> <key>`. Canary catch rate must be at least 95% before the verifier is used on real batches; otherwise fix this protocol and rerun.
6. **Apply.** `verify_static.py apply <verdicts> [--second ...]` sets `verified` (`official | analysis | unverified | contradicted | outdated | disputed`), `verified_on` and `vsource` on each card. `SUPPORTED` without an official URL is stored as `unverified`. Card text is never changed by `apply`; contradicted cards go to `verification/fix_queue.jsonl`.
7. **Fix.** A separate fixer step corrects cards from the verifier's evidence, then the fixed cards are verified again.

## Source allowlist (v39)
`verify_static.py domains` prints two lists; the batch file carries them as `allowed_domains`.
- **Tier 1, official or primary:** India Code, legislative.gov.in, egazette, sansad.in, PIB, ministries, RBI, MoSPI, ECI, CAG, sci.gov.in, UPSC, PRS (bill and committee texts), UN, IMF, World Bank, WTO, WHO and similar. Only Tier 1 can make a fact card (core, data, judgment, committee) verified.
- **Tier 2, coaching and analysis:** Drishti, Next IAS, Vajiram and Ravi, The Hindu, Indian Express. Use to find the primary page and to pass analysis cards. Coaching sites copy each other, so agreement between them is not verification. A fact card supported only by Tier 2 is stored `unverified`.
- The verifier calls WebSearch with `allowed_domains` set to Tier 1 first; Tier 2 only if Tier 1 has no hit. If Tier 1 has nothing after two searches, the claim is `UNVERIFIABLE`; do not widen to other sites.
- Batch with `--group` so cards that share a source sit together: open each source once and answer all its cards from it. Fetch with a narrow prompt (the section or paragraph needed), not the whole document.
- Measured in the December 2026 run (208 cards): about 9k tokens per card in batches of 18 to 26 grouped cards; a 7-card pilot cost 16k per card. Tier 2 search failed (proxy HTTP 400), so only Tier 1 is usable. Plan batches of 20 to 25 cards grouped by topic and source.
- Many 2025-26 cards were outdated or wrong when checked (rates, tariffs, bill status, index ranks). Ask the verifier to check the latest PRS, PIB, RBI and MoSPI releases for any card with a 2025+ date.
- Corrected cards go to a second fresh verifier with the earlier source URLs as hints. If a corrected card keeps a sentence that stays unverifiable, delete that sentence; a card whose text is a strict subset of its SUPPORTED claims keeps its verified status.
- Second vote only for `CONTRADICTED` and `OUTDATED` fact cards; analysis cards skip it.

## Verifier protocol (give this to the agent verbatim)
You are an independent fact-checker for UPSC study cards. You do not know who wrote them. Do not read any file in the repo other than the batch file you are given. For each card:
1. Split the text into atomic claims (article or section number, year, figure, name of body, holding of a judgment, committee recommendation, scheme feature, attribution). Cards with `kind: analysis` are opinion or argument: check only facts inside them.
2. Find each claim in a **primary** source (search only the allowlist, Tier 1 first): Constitution (legislative.gov.in), India Code, sci.gov.in judgments, PRS, PIB, MEA, RBI, ECI, UN/WTO/IMF pages. A secondary source (news, coaching sites, SCObserver) is not enough; use it only to find the primary one. Search the web and open the page; do not answer from memory.
3. Verdict per claim: `SUPPORTED`, `CONTRADICTED` (give the correct fact), `OUTDATED` (true earlier, changed since; give the current fact and date), `UNVERIFIABLE` (no primary source found).
4. Card verdict: `CONTRADICTED` or `OUTDATED` if any claim is; else `UNVERIFIABLE` if any claim is; else `SUPPORTED`; `ANALYSIS_OK` for analysis cards whose embedded facts all pass.
5. Every verdict needs a URL and a locator (page, section or paragraph). Evidence excerpts: under 15 words, your own paraphrase otherwise. No URL, no verdict above `UNVERIFIABLE`.
6. Be strict: a wrong year, article number, count or body is `CONTRADICTED` even if the rest is right. Do not soften.

Output, one JSON object per line, one line per card, same order as the batch:
`{"cid": "...", "claims": [{"claim": "...", "verdict": "SUPPORTED|CONTRADICTED|OUTDATED|UNVERIFIABLE", "url": "...", "locator": "...", "evidence": "...", "correct_fact": "..."}], "card_verdict": "...", "official_urls": ["..."]}`

## Order of work for GS2
Highest risk first: cards with 2024+ dates, judgment, committee, data, then core. Analysis cards last.
